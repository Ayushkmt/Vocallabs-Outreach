import logging
from typing import Any
import requests

from models.api import (
    ProspeoContactsResponse,
    ProspeoSearchPersonResponse,
    ProspeoEnrichPersonResponse,
    ProspeoPersonObject,
)
logger = logging.getLogger(__name__)
class ProspeoService:
    """
    Handles all Prospeo API communication.
    """

    BASE_URL = "https://api.prospeo.io"

    def __init__(
        self,
        api_key: str,
        session: requests.Session,
    ):
        self.api_key = api_key
        self.session = session

    @property
    def headers(self) -> dict[str, str]:
        return {
            "X-KEY": self.api_key,
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: str,
        endpoint: str,
        payload: dict[str, Any] | None = None,
    ) -> dict:
        url = f"{self.BASE_URL}{endpoint}"

        response = self.session.request(
            method=method,
            url=url,
            headers=self.headers,
            json=payload,
            timeout=30,
        )

        #response.raise_for_status()
    
        response.raise_for_status()
        return response.json()

    def find_contacts(
        self,
        domain: str,
    ) -> ProspeoContactsResponse:
        """
        Find contacts for a company domain.

        NOTE:
        Verify endpoint against Prospeo docs.
        """

        payload = {
            "domain": domain
        }

        data = self._request(
            "POST",
            "/domain-search",
            payload,
        )

        return ProspeoContactsResponse.model_validate(data)

    def find_lookalikes(
        self,
        domain: str,
        limit: int = 10,
        ):
        """
        Placeholder.
        Verify if Prospeo actually supports
        lookalike company search.
        """
        logger.warning(
            "Lookalike search not implemented yet."
        )
        return []
    
    def search_persons(
        self,
        domain: str,
        seniority_filter: list[str],
        page: int = 1,
    ) -> list[ProspeoPersonObject]:
        """
      Search for people at a given company domain, filtered by seniority.

        Uses Prospeo's /search-person endpoint. Email and mobile are NOT
        returned here — only person metadata including person_id.
        Call enrich_person() with the person_id to retrieve a verified email.

        Args:
        domain:           Root domain to search within (e.g. "stripe.com").
        seniority_filter: Prospeo seniority values to include, e.g.
                          ["C-Suite", "Founder/Owner", "VP", "Director"].
                          Must match Prospeo's enum exactly.
        page:             Page number for pagination. Defaults to 1.

        Returns:
        List of ProspeoPersonObject. Empty list if no results or on error.
        """
        payload: dict = {
        "page": page,
        "filters": {
            "company": {
                "websites": {
                    "include": [domain],
                }
            },
            "person_seniority": {
                "include": seniority_filter,
                },
            },
        }

        data = self._request("POST", "/search-person", payload)
        response = ProspeoSearchPersonResponse.model_validate(data)
        
        if response.error:
            logger.warning(
            "search_persons returned error for %s: %s",
            domain,
            response.error_code,
            )
            return []
        persons = [item.person for item in response.results]

        logger.info(
        "search_persons found %d person(s) at %s (page %d).",
        len(persons),
        domain,
        page,
        )
        return persons

    def enrich_person(
        self,
        person_id: str,
        ) -> ProspeoPersonObject | None:
        """
        Enrich a person record by person_id to retrieve their verified email.

        Uses Prospeo's /enrich-person endpoint with only_verified_email=True
        so credits are only spent when a verified email exists. Unverified
        records are skipped rather than paid for.
        Args:
        person_id: The person_id value from a prior search_persons() call.

        Returns:
        ProspeoPersonObject with email populated if verified and revealed.
        None if no match, insufficient credits, or email unavailable.
        """
        payload: dict = {
        "only_verified_email": True,
        "data": {
            "person_id": person_id,
            },
        }

        data = self._request("POST", "/enrich-person", payload)
        response = ProspeoEnrichPersonResponse.model_validate(data)

        if response.error:
            logger.warning(
            "enrich_person returned error for person_id=%s: %s",
            person_id,
            response.error_code,
            )
            return None

        if response.person is None:
            logger.warning(
            "enrich_person returned no person for person_id=%s.",
            person_id,
            )
            return None
        email_detail = response.person.email

        if not email_detail or not email_detail.revealed or not email_detail.email:
            logger.debug(
            "No revealed email for person_id=%s — skipping.",
            person_id,
        )
            return None
        return response.person
    
    