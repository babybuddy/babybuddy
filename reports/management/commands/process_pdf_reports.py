"""Deliver durable report requests without requiring Celery Beat."""

import logging
import time
from django.core.management.base import BaseCommand
from django.db import close_old_connections
from reports.pdf.service import dispatch_pending
from reports.tasks import generate_pdf

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Dispatch pending PDF reports to Celery."

    def handle(self, *args, **options):
        while True:
            close_old_connections()
            try:
                dispatch_pending(
                    lambda report_id: generate_pdf.apply_async(
                        args=[report_id], retry=False
                    )
                )
            except Exception:
                logger.warning(
                    "PDF dispatch unavailable; pending requests will be retried."
                )
            time.sleep(15)
