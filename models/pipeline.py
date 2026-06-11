from pydantic import BaseModel
from typing import Optional, Literal

class Company(BaseModel):
    domain: str
    name: str

class Contact(BaseModel):
    domain: str
    company_name: str

    first_name: str
    last_name: str

    title: str

    email: str
    linkedin_url: Optional[str] = None

    email_status: str = "verified"

class EmailRecord(BaseModel):
    email: str

    first_name: str
    last_name: str

    company_name: str
    title: str

    status: Literal[
        "sent",
        "failed",
        "skipped"
    ]

    message_id: Optional[str] = None
    error: Optional[str] = None