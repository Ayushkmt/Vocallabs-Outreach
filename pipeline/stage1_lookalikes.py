"""
pipeline/stage1_lookalikes.py

Stage 1: discover lookalike companies from a seed domain.

Input:  seed_domain (str)
Output: list[Company]

Prospeo's lookalike capability is unconfirmed. Two execution paths:

  Path A — service exposes find_lookalikes():
    Call it. Return results if non-empty, otherwise fall back to seed.

  Path B — service does not implement find_lookalikes():
    Log a warning, return seed company immediately.

This stage never returns an empty list. The pipeline always has
at least one company to work with.
"""

import logging
from typing import Protocol, runtime_checkable

from models.pipeline import Company

logger = logging.getLogger(__name__)


@runtime_checkable
class SupportsLookalikes(Protocol):
    """
    Structural protocol for a service that exposes lookalike discovery.

    runtime_checkable allows isinstance() at runtime so the stage can
    branch on capability without try/except AttributeError hacks.

    ProspeoService satisfies this automatically once it implements
    find_lookalikes — no inheritance or registration needed.
    """

    def find_lookalikes(self, domain: str, limit: int) -> list[Company]:
        ...


def run(
    seed_domain: str,
    prospeo_service: object,
    limit: int = 10,
) -> list[Company]:
    """
    Discover companies to target, starting from a seed domain.

    Args:
        seed_domain:      Root domain of the seed company (e.g. "stripe.com").
        prospeo_service:  ProspeoService instance. Checked at runtime for
                          lookalike support via the SupportsLookalikes protocol.
        limit:            Max number of lookalikes to request. Caps credit spend.

    Returns:
        list[Company] with at least one entry. Never empty.

    Raises:
        ValueError: If seed_domain is blank or whitespace.
    """
    if not seed_domain or not seed_domain.strip():
        raise ValueError("seed_domain must be a non-empty string.")

    seed_domain = seed_domain.strip().lower()

    if isinstance(prospeo_service, SupportsLookalikes):
        return _try_lookalikes(seed_domain, prospeo_service, limit)

    logger.warning(
        "ProspeoService does not implement find_lookalikes — "
        "running on seed domain only: %s",
        seed_domain,
    )
    return _seed_fallback(seed_domain)


def _try_lookalikes(
    seed_domain: str,
    service: SupportsLookalikes,
    limit: int,
) -> list[Company]:
    """
    Attempt lookalike discovery via the service.

    Degrades to seed fallback on both empty results and unexpected
    exceptions. A lookalike API gap must not abort the pipeline run.
    """
    logger.info(
        "Stage 1 — requesting lookalikes for %s (limit=%d)",
        seed_domain,
        limit,
    )

    try:
        companies = service.find_lookalikes(domain=seed_domain, limit=limit)
    except Exception as exc:
        logger.error(
            "find_lookalikes failed for %s: %s — falling back to seed only.",
            seed_domain,
            exc,
        )
        return _seed_fallback(seed_domain)

    if not companies:
        logger.warning(
            "find_lookalikes returned 0 results for %s — "
            "falling back to seed only.",
            seed_domain,
        )
        return _seed_fallback(seed_domain)

    logger.info("Stage 1 complete — %d company(s) to process.", len(companies))
    return companies


def _seed_fallback(seed_domain: str) -> list[Company]:
    """
    Build a single Company from the seed domain.

    Name is derived by stripping the TLD and title-casing the label.
    This is a display name only — never used as an API parameter.

      "stripe.com"    → Company(domain="stripe.com",  name="Stripe")
      "intercom.io"   → Company(domain="intercom.io", name="Intercom")
      "my-corp.co.uk" → Company(domain="my-corp.co.uk", name="My-Corp")
    """
    name = seed_domain.split(".")[0].title()
    seed = Company(domain=seed_domain, name=name)

    logger.info(
        "Stage 1 complete — seed fallback: %s (%s)",
        seed.name,
        seed.domain,
    )
    return [seed]
