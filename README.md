# VocalLabs Outreach Automation

# Overview

This project automates outbound outreach by:

1. Discovering target companies
2. Finding decision-makers using Prospeo
3. Enriching verified email addresses
4. Deduplicating previously contacted leads
5. Generating and sending outreach emails through Brevo

The system is implemented as a multi-stage pipeline.

# Project Structure

text models/ pipeline/ services/ utils/  main.py config.py requirements.txt 

# Pipeline Stages

Stage 1 – Lookalike Discovery
- Accepts a seed domain
- Retrieves lookalike companies when available
- Falls back to the seed company

Stage 2 – Contact Discovery
- Searches decision-makers using Prospeo
- Enriches contacts with verified emails

Stage 3 – Deduplication
- Filters previously contacted emails

Stage 4 – Outreach
- Generates outreach emails
- Sends emails through Brevo
- Supports dry-run mode

---

# Setup

Install dependencies:

bash pip install -r requirements.txt 

Create a .env file:

env PROSPEO_API_KEY=your_key BREVO_API_KEY=your_key  SENDER_EMAIL=your_verified_sender SENDER_NAME=Your Name  DRY_RUN=True 

---

# Run

Example:

bash python main.py stripe.com 

---

# Features

- Prospeo integration
- Brevo integration
- Verified email enrichment
- Deduplication layer
- Dry-run mode for safe testing
- Modular pipeline architecture
:::  After creating the README, tell me: text id="njv54s"
README done
```

and we'll move to Phase 3: cleaning the ZIP contents