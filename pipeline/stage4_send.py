import logging
from models.pipeline import Contact, EmailRecord
from utils.dedup import mark_sent

logger = logging.getLogger(__name__)

def _build_subject(contact: Contact) -> str:
    return f"Quick question about {contact.company_name}"


def _build_body(contact: Contact) -> str:
    return f"""Hi {contact.first_name},

I came across {contact.company_name} and wanted to reach out.
I believe there may be opportunities to improve workflow automation and operational efficiency.
If this is relevant, I'd be happy to connect.

Best regards
"""

def run(
    contacts: list[Contact],
    brevo_service,
) -> list[EmailRecord]:
    """
    Send outreach emails and record results.
    """

    if not contacts:
        logger.warning("Stage 4 — received empty contact list.")
        return []

    results: list[EmailRecord] = []

    for contact in contacts:
        subject = _build_subject(contact)
        body = _build_body(contact)

        try:
            send_result = brevo_service.send_email(
                contact=contact,
                subject=subject,
                body=body,
            )

            mark_sent(contact.email)

            record = EmailRecord(
                email=contact.email,
                first_name=contact.first_name,
                last_name=contact.last_name,
                company_name=contact.company_name,
                title=contact.title,
                status="sent",
                message_id=send_result.message_id,
                error=None,
            )

            logger.info(
                "Email sent to %s (%s)",
                contact.email,
                contact.company_name,
            )

        except Exception as exc:
            logger.exception(
                "Failed to send email to %s",
                contact.email,
            )

            record = EmailRecord(
                email=contact.email,
                first_name=contact.first_name,
                last_name=contact.last_name,
                company_name=contact.company_name,
                title=contact.title,
                status="failed",
                message_id=None,
                error=str(exc),
            )

        results.append(record)

    logger.info(
        "Stage 4 complete — processed %d contact(s).",
        len(results),
    )

    return results
