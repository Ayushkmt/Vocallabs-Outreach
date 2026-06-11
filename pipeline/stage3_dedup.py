"""
pipeline/stage3_dedup.py
Stage 3: filter out contacts who have already been sent outreach.

Input:  list[Contact]
Output: tuple[list[Contact], list[Contact]]
        (new_contacts, skipped_contacts)

filter_emails() returns only the new email addresses — addresses not yet
in the seen store. Skipped contacts are derived by set difference:
any contact whose email is NOT in the returned new set was already seen.

mark_sent() is NOT called here. That belongs in Stage 4 after a confirmed
Brevo send. Marking before delivery would permanently suppress a contact
if sending fails.
"""

import logging
from models.pipeline import Contact
from utils.dedup import filter_emails

logger = logging.getLogger(__name__)

def run(
    contacts: list[Contact],
) -> tuple[list[Contact], list[Contact]]:
    """
    Split contacts into new (unseen) and skipped (already contacted).

    Args:
        contacts: list[Contact] from Stage 2. May be empty.

    Returns:
        (new_contacts, skipped_contacts)
        new_contacts:     Contacts whose email has not been seen before.
                          Safe to pass to Stage 4.
        skipped_contacts: Contacts already present in the seen emails store.
                          Returned for logging — not forwarded to Stage 4.
    """
    if not contacts:
        logger.warning("Stage 3 — received empty contact list, nothing to deduplicate.")
        return [], []

    emails = [contact.email for contact in contacts]
    new_emails = filter_emails(emails)

    # filter_emails() returns only new addresses. Build a set for O(1) lookup.
    new_email_set = {e.strip().lower() for e in new_emails}

    new_contacts: list[Contact] = []
    skipped_contacts: list[Contact] = []

    for contact in contacts:
        if contact.email.strip().lower() in new_email_set:
            new_contacts.append(contact)
        else:
            skipped_contacts.append(contact)

    logger.info(
        "Stage 3 complete — %d new, %d already contacted.",
        len(new_contacts),
        len(skipped_contacts),
    )

    return new_contacts, skipped_contacts
