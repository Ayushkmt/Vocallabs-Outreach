import logging
from pipeline import (
    stage1_lookalikes,
    stage2_contacts,
    stage3_dedup,
    stage4_send,
)

logger = logging.getLogger(__name__)

class PipelineRunner:
    """
    Orchestrates the full outreach pipeline.
    """
    def __init__(
        self,
        prospeo_service,
        brevo_service,
    ):
        self.prospeo_service = prospeo_service
        self.brevo_service = brevo_service

    def run(
        self,
        seed_domain: str,
    ):
        logger.info("Pipeline started for %s", seed_domain)

        companies = stage1_lookalikes.run(
            seed_domain=seed_domain,
            prospeo_service=self.prospeo_service,
        )

        if not companies:
            logger.warning("No companies returned from Stage 1.")
            return []

        contacts = stage2_contacts.run(
            companies=companies,
            prospeo_service=self.prospeo_service,
        )

        if not contacts:
            logger.warning("No contacts returned from Stage 2.")
            return []

        new_contacts, skipped_contacts = stage3_dedup.run(
            contacts=contacts,
        )

        logger.info(
            "Dedup results: %d new, %d skipped",
            len(new_contacts),
            len(skipped_contacts),
        )

        if not new_contacts:
            logger.warning("No new contacts available for outreach.")
            return []

        results = stage4_send.run(
            contacts=new_contacts,
            brevo_service=self.brevo_service,
        )

        logger.info(
            "Pipeline completed. %d email record(s) generated.",
            len(results),
        )

        return results
    