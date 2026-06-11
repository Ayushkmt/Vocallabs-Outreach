from utils.dedup import filter_emails, mark_sent

emails = [
    "ceo@test.com",
    "cto@test.com",
    "vp@test.com"
]

print("First Run")
print(filter_emails(emails))

mark_sent("ceo@test.com")

print("\nAfter Marking CEO Sent")
print(filter_emails(emails))