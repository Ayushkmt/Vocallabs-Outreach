import json
from pathlib import Path


SEEN_FILE = Path("output/seen_emails.json")


def load_seen_emails() -> set[str]:
    if not SEEN_FILE.exists():
        return set()

    with open(SEEN_FILE, "r") as f:
        return set(json.load(f))


def save_seen_emails(emails: set[str]):
    SEEN_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(SEEN_FILE, "w") as f:
        json.dump(list(emails), f, indent=2)


def filter_emails(emails: list[str]) -> list[str]:
    seen = load_seen_emails()
    return [email for email in emails if email not in seen]

def mark_sent(email: str):
    seen = load_seen_emails()
    seen.add(email)
    save_seen_emails(seen)
    