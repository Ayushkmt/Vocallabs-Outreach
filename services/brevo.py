"""
services/brevo.py

Service layer for the Brevo transactional email API.

Responsibility: send one email. Nothing else.
- No email template generation (caller provides subject + body)
- No contact filtering or deduplication
- No storage or logging of results
- No retry policy defined here (use api_retry decorator at call site)

The dry_run flag lets the full pipeline execute end-to-end during
development without burning Brevo quota or hitting real inboxes.
"""

import json
import logging
from dataclasses import dataclass

import requests

from models.api import BrevoSendResponse
from models.pipeline import Contact

logger = logging.getLogger(__name__)

_BREVO_BASE_URL = "https://api.brevo.com/v3"

# Brevo returns 201 Created on a successful send, not 200.
# We check this explicitly instead of using raise_for_status()
# so the error path can distinguish 201 from actual errors.
_SUCCESS_STATUS = 201


@dataclass
class BrevoSendResult:
    """
    The result of a single send attempt.

    message_id: The SMTP message-id returned by Brevo on success.
                Set to "DRY_RUN" when dry_run=True.
                Format: "<timestamp.hash@relay.domain.com>"
    """
    message_id: str


class BrevoService:
    """
    Thin wrapper around the Brevo transactional email API.

    Accepts a pre-built requests.Session so the caller controls
    connection pooling, retry adapters, and timeouts. This makes
    the service testable in isolation without patching globals.

    Args:
        api_key:      Brevo API key (from BREVO_API_KEY env var).
        sender_email: Verified sender address in Brevo account.
        sender_name:  Display name shown in the From field.
        session:      Shared requests.Session from utils/http.py.
        dry_run:      When True, log the payload and skip the actual POST.
    """

    def __init__(
        self,
        api_key: str,
        sender_email: str,
        sender_name: str,
        session: requests.Session,
        dry_run: bool = False,
    ) -> None:
        self._api_key = api_key
        self._sender_email = sender_email
        self._sender_name = sender_name
        self._session = session
        self._dry_run = dry_run

        # Set auth header once on the session so every request carries it.
        # Brevo uses "api-key" header, not "Authorization: Bearer".
        self._session.headers.update({
            "api-key": self._api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        })

    def send_email(
        self,
        contact: Contact,
        subject: str,
        body: str,
    ) -> BrevoSendResult:
        """
        Send a single transactional email to one contact.

        The caller is responsible for building the subject and body.
        This method only handles the HTTP mechanics of delivery.

        Args:
            contact: A ResolvedContact with a verified email address.
            subject: The email subject line.
            body:    Plain-text email body. HTML is not used here —
                     plain text has better deliverability for cold outreach.

        Returns:
            BrevoSendResult with the Brevo message_id on success.

        Raises:
            RateLimitError: If Brevo returns 429. Caller should retry.
            APIError:       If Brevo returns a non-retryable error (4xx).
            requests.exceptions.ConnectionError: On network failure.
        """
        payload = self._build_payload(contact, subject, body)

        if self._dry_run:
            return self._handle_dry_run(payload, contact)

        return self._post_email(payload, contact)

    def _build_payload(
        self,
        contact: Contact,
        subject: str,
        body: str,
    ) -> dict:
        """
        Construct the JSON payload for POST /smtp/email.

        Brevo requires: sender (name + email), to (list), subject,
        and one of htmlContent / textContent / templateId.

        We use textContent — plain text has better deliverability for
        cold outreach than HTML. The caller controls the body content.
        """
        return {
            "sender": {
                "name": self._sender_name,
                "email": self._sender_email,
            },
            "to": [
                {
                    "email": contact.email,
                    "name": f"{contact.first_name} {contact.last_name}".strip(),
                }
            ],
            "subject": subject,
            "textContent": body,
        }

    def _handle_dry_run(
        self,
        payload: dict,
        contact: Contact,
    ) -> BrevoSendResult:
        """
        Log the would-be payload without making an API call.

        Prints to stdout so the output is visible during pipeline demos
        and CI runs without needing to configure log levels.
        """
        logger.info(
            "DRY RUN — skipping Brevo send to %s (%s %s)",
            contact.email,
            contact.first_name,
            contact.last_name,
        )
        print(
            f"\n[DRY RUN] Would send email:\n"
            f"{json.dumps(payload, indent=2)}\n"
        )
        return BrevoSendResult(message_id="DRY_RUN")

    def _post_email(
        self,
        payload: dict,
        contact: Contact,
    ) -> BrevoSendResult:
        """
        Execute the POST to Brevo and parse the response.

        Args:
            payload: Pre-built request body from _build_payload().
            contact: Used only for log context on success/failure.

        Returns:
            BrevoSendResult with the SMTP message_id from Brevo.

        Raises:
            RateLimitError: On HTTP 429.
            APIError:       On any other non-201 status.
        """
        url = f"{_BREVO_BASE_URL}/smtp/email"

        logger.debug(
            "Sending email to %s via Brevo",
            contact.email,
        )

        response = self._session.post(url, json=payload, timeout=30)

        # Brevo returns 201 on success — anything else is an error.
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 60))
            raise Exception(f"Rate limited. Retry after {retry_after} seconds.")

        if response.status_code != _SUCCESS_STATUS:
            raise Exception(
                f"Brevo API error {response.status_code}: {response.text}"
                )

        parsed = BrevoSendResponse.model_validate(response.json())

        logger.info(
            "Email sent to %s — message_id: %s",
            contact.email,
            parsed.message_Id,
        )

        return BrevoSendResult(message_id=parsed.messageId)

