from typing import Optional, List
from pydantic import BaseModel, Field

# Prospeo Models

class ProspeoContactResult(BaseModel):
    """
    Single contact returned by Prospeo.
    """

    first_name: Optional[str] = None
    last_name: Optional[str] = None

    email: Optional[str] = None
    email_status: Optional[str] = None

    linkedin_url: Optional[str] = None

    job_title: Optional[str] = None
    company_name: Optional[str] = None
    company_domain: Optional[str] = None


class ProspeoContactsResponse(BaseModel):
    """
    Wrapper around Prospeo contact search results.
    """

    data: List[ProspeoContactResult] = Field(default_factory=list)

# Brevo Models

class BrevoSendResponse(BaseModel):
    """
    Response from Brevo after sending an email.
    """

    message_id: Optional[str] = None


class BrevoErrorResponse(BaseModel):
    """
    Brevo API error response.
    """

    code: Optional[str] = None
    message: Optional[str] = None

from typing import Optional
from pydantic import BaseModel, Field

# Prospeo — Shared sub-objects

class ProspeoPagination(BaseModel):
    """
    Pagination metadata returned by Search Person and Search Company.

    Use total_page to determine whether additional pages exist before
    making a subsequent paginated request.
    """

    current_page: int
    per_page: int
    total_page: int
    total_count: int


class ProspeoEmailDetail(BaseModel):
    """
    Nested email object inside the Prospeo person object.

    Only present on Enrich Person responses — never on Search Person.
    email is only populated when revealed=True. A VERIFIED status with
    revealed=False means Prospeo knows the address but you haven't paid
    to see it yet.
    """

    status: str                          # "VERIFIED" | "UNAVAILABLE"
    revealed: Optional[bool] = None
    email: Optional[str] = None          # populated only when revealed=True
    verification_method: Optional[str] = None  # "SMTP" | "BOUNCEBAN"


class ProspeoJobHistoryItem(BaseModel):
    """
    One entry from a person's job_history array.

    We model only the fields needed to identify seniority and current role.
    The full schema includes logo_url, company_id, job_key — all irrelevant
    to this pipeline.
    """

    title: Optional[str] = None
    company_name: Optional[str] = None
    current: bool = False
    seniority: Optional[str] = None
    departments: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Prospeo — Person object
# ---------------------------------------------------------------------------


class ProspeoPersonObject(BaseModel):
    """
    The Prospeo person object returned by both Search Person and Enrich Person.

    Critical behavioural difference between the two endpoints:
    - Search Person:  email field is absent entirely. Pydantic default of
                      None handles this without error.
    - Enrich Person:  email is present and populated based on reveal status.

    person_id is the key used to call enrich_person() after a search.
    """

    person_id: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    linkedin_url: Optional[str] = None
    current_job_title: Optional[str] = None
    job_history: list[ProspeoJobHistoryItem] = Field(default_factory=list)
    email: Optional[ProspeoEmailDetail] = None  # absent on search, present on enrich


# ---------------------------------------------------------------------------
# Prospeo — Search Person endpoint
# POST https://api.prospeo.io/search-person
# ---------------------------------------------------------------------------


class ProspeoSearchPersonItem(BaseModel):
    """
    One result item from the Search Person endpoint.

    Each item contains a person and optionally their current company object.
    company is None when the person has no active role in Prospeo's database.

    person.email is NOT present here. Use person.person_id with the
    Enrich Person endpoint to retrieve a verified email address.
    """

    person: ProspeoPersonObject
    company: Optional["ProspeoCompanyObject"] = None


class ProspeoSearchPersonResponse(BaseModel):
    """
    Top-level response from POST /search-person.

    error=False + results populated → success.
    error=True + error_code set     → failure, results will be empty.

    free=True means this exact result set was already paid for within
    Prospeo's 30-day deduplication window — no credit was charged.
    """

    error: bool
    free: Optional[bool] = None
    results: list[ProspeoSearchPersonItem] = Field(default_factory=list)
    pagination: Optional[ProspeoPagination] = None
    error_code: Optional[str] = None
    filter_error: Optional[str] = None


# ---------------------------------------------------------------------------
# Prospeo — Enrich Person endpoint
# POST https://api.prospeo.io/enrich-person
# ---------------------------------------------------------------------------


class ProspeoEnrichPersonResponse(BaseModel):
    """
    Top-level response from POST /enrich-person.

    On success:  error=False, person populated, email revealed if available.
    On failure:  error=True, error_code set (NO_MATCH, INSUFFICIENT_CREDITS,
                 INVALID_DATAPOINTS, etc.), person and company are None.

    free_enrichment=True means this record was previously enriched and
    you were not charged for this request.
    """

    error: bool
    free_enrichment: Optional[bool] = None
    person: Optional[ProspeoPersonObject] = None
    company: Optional["ProspeoCompanyObject"] = None
    error_code: Optional[str] = None


# ---------------------------------------------------------------------------
# Prospeo — Company object (referenced by Search and Enrich responses)
# ---------------------------------------------------------------------------


class ProspeoCompanyObject(BaseModel):
    """
    The Prospeo company object nested inside Search Person and Enrich Person
    responses alongside the person result.

    domain is the root domain (e.g. "intercom.io") — the primary key used
    in all downstream pipeline calls. website is the full URL and may differ.

    Only fields relevant to this pipeline are modelled. The full schema
    includes funding events, technology stack, job postings, and revenue
    ranges which are intentionally omitted.
    """

    company_id: str
    name: Optional[str] = None
    website: Optional[str] = None
    domain: Optional[str] = None
    industry: Optional[str] = None
    employee_range: Optional[str] = None
    employee_count: Optional[int] = None
    linkedin_url: Optional[str] = None
    description_ai: Optional[str] = None


# Resolve forward references introduced by the mutual dependency between
# ProspeoSearchPersonItem / ProspeoEnrichPersonResponse and ProspeoCompanyObject.
ProspeoSearchPersonItem.model_rebuild()
ProspeoEnrichPersonResponse.model_rebuild()