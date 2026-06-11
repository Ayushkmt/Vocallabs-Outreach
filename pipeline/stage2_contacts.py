"""
pipeline/stage2_contacts.py

Stage 2: find decision-makers at each target company and retrieve
their verified work emails.

Input:  list[Company]   — from Stage 1
Output: list[Contact]   — decision-makers with verified emails

Prospeo requires two API calls per person:
  1. search_persons()  — find people at a domain, filtered by seniority.
                         Returns person_id values. No email yet.
  2. enrich_person()   — exchange a person_id for a verified email address.
                         Costs 1 credit per verified email found.

This stage owns both calls. The Contact model that exits this stage
already carries a verified email — Stage 3 (dedup) consumes it directly.

Decision-maker filter is applied at the Prospeo query level where possible
(seniority filter) and defensively re-applied locally on job title to catch
anything that slips through.
"""

import logging
from typing import Protocol, runtime_checkable

from models.pipeline import Company, Contact

logger = logging.getLogger(__name__)

# Titles that qualify someone as a decision-maker for outreach.
# Checked case-insensitively against current_job_title.
# Configured here rather than in config.py because this is stage logic,
# not operator-tunable behaviour. Change here if targeting changes.
_DECISION_MAKER_KEYWORDS: tuple[str, ...] = (
    "ceo",
    "cto",
    "coo",
    "cfo",
    "founder",
    "co-founder",
    "cofounder",
    "vp",
    "vice president",
    "director",
    "head",
)

@runtime_checkable
class SupportsPersonSearch(Protocol):
    """
    Structural protocol for the subset of ProspeoService used by this stage.

    Decouples the stage from the concrete service class. ProspeoService
    satisfies this automatically when it implements both methods.
    """

    def search_persons(
        self,
        domain: str,
        seniority_filter: list[str],
        page: int,
    ) -> list:
        ...

    def enrich_person(self, person_id: str) -> Contact | None:
        ...


def run(
    companies: list[Company],
    prospeo_service: object,
) -> list[Contact]:
    """
    Retrieve verified decision-maker contacts for every target company.

    Args:
        companies:        list[Company] from Stage 1. At least one entry.
        prospeo_service:  ProspeoService instance. Must satisfy
                          SupportsPersonSearch protocol.

    Returns:
        list[Contact] with verified emails. May be empty if no decision-makers
        are found or no emails can be verified across all companies. The caller
        (pipeline runner) is responsible for handling the empty case.

    Raises:
        TypeError: If prospeo_service does not implement the required methods.
    """
    if not isinstance(prospeo_service, SupportsPersonSearch):
        raise TypeError(
            "prospeo_service must implement search_persons() and enrich_person(). "
            "Ensure ProspeoService is fully implemented before running Stage 2."
        )

    if not companies:
        logger.warning("Stage 2 — received empty company list, returning no contacts.")
        return []

    logger.info("Stage 2 — searching contacts across %d company(s).", len(companies))

    all_contacts: list[Contact] = []

    for company in companies:
        contacts = _process_company(company, prospeo_service)
        all_contacts.extend(contacts)

    logger.info(
        "Stage 2 complete — %d verified contact(s) found across %d company(s).",
        len(all_contacts),
        len(companies),
    )
    return all_contacts


def _process_company(
    company: Company,
    service: SupportsPersonSearch,
) -> list[Contact]:
    """
    Search for decision-makers at one company and enrich each with an email.

    Handles per-company failures in isolation — if Prospeo returns an error
    for one domain, the rest of the pipeline still processes the others.
    """
    logger.info("Stage 2 — processing company: %s (%s)", company.name, company.domain)

    try:
        raw_persons = service.search_persons(
            domain=company.domain,
            seniority_filter=["C-Suite", "Founder/Owner","Director"],
            page=1,
        )
    except Exception as exc:
        logger.error(
            "search_persons failed for %s: %s — skipping company.",
            company.domain,
            exc,
        )
        return []

    if not raw_persons:
        logger.info("No persons found at %s.", company.domain)
        return []

    logger.info(
        "Found %d candidate(s) at %s — filtering for decision-makers.",
        len(raw_persons),
        company.domain,
    )

    contacts: list[Contact] = []

    for person in raw_persons:
        if not _is_decision_maker(person.current_job_title):
            logger.debug(
                "Skipping %s — title '%s' is not a decision-maker role.",
                person.person_id,
                person.current_job_title,
            )
            continue

        contact = _enrich_person(person, company, service)
        if contact is not None:
            contacts.append(contact)

    logger.info(
        "Stage 2 — %d contact(s) resolved at %s.",
        len(contacts),
        company.domain,
    )
    return contacts


def _is_decision_maker(title: str | None) -> bool:
    """
    Return True if the job title contains a decision-maker keyword.

    Matching is case-insensitive and substring-based so partial titles
    like "VP of Engineering" or "Head of Product" are captured.
    Returns False for None or empty titles — better to skip than guess.
    """
    if not title:
        return False

    normalised = title.lower()
    return any(keyword in normalised for keyword in _DECISION_MAKER_KEYWORDS)

def _enrich_person(
    person,
    company: Company,
    service: SupportsPersonSearch,
) -> Contact | None:
    """
    Call enrich_person() for a single candidate and return a Contact.

    Returns None if:
    - The service cannot match the person_id
    - The email is not verified or not revealed
    - Any exception occurs during enrichment

    Logs each skip reason so credit spend is fully auditable.
    """
    try:
        contact = service.enrich_person(person_id=person.person_id)
    except Exception as exc:
        logger.error(
            "enrich_person failed for person_id=%s at %s: %s — skipping.",
            person.person_id,
            company.domain,
            exc,
        )
        return None

    if contact is None:
        logger.debug(
            "No match returned for person_id=%s at %s — skipping.",
            person.person_id,
            company.domain,
        )
        return None
    
    resolved_contact = Contact(
        domain=company.domain,
        company_name=company.name,
        
        first_name=contact.first_name or "",
        last_name=contact.last_name or "",
        title=contact.current_job_title or "",
        email=contact.email.email,
        linkedin_url=contact.linkedin_url,
        email_status=contact.email.status.lower(),
        )
    logger.debug(
        "Enriched: %s %s (%s) at %s",
        resolved_contact.first_name,
        resolved_contact.last_name,
        resolved_contact.email,
        company.domain,
        )
    return resolved_contact
