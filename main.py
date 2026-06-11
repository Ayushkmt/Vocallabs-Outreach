import argparse
import logging
from config import get_settings
from services.prospeo import ProspeoService
from services.brevo import BrevoService
from pipeline.runner import PipelineRunner
from utils.http import build_session

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Outreach Automation CLI"
    )

    parser.add_argument(
        "domain",
        help="Seed company domain (e.g. stripe.com)",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    settings = get_settings()

    session = build_session()

    prospeo_service = ProspeoService(
        api_key=settings.prospeo_api_key,
        session=session,
    )

    brevo_service = BrevoService(
        api_key=settings.brevo_api_key,
        sender_email=settings.sender_email,
        sender_name=settings.sender_name,
        session=session,
        dry_run=settings.dry_run,
    )

    runner = PipelineRunner(
        prospeo_service=prospeo_service,
        brevo_service=brevo_service,
    )

    results = runner.run(
        seed_domain=args.domain,
    )

    print(f"\nCompleted. Generated {len(results)} email record(s).")

if __name__ == "__main__":
    main()
    