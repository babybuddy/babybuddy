"""Recover due countdowns and dispatch their durable notification outbox."""

import logging
import time
from django.core.management.base import BaseCommand
from django.db import close_old_connections
from countdowns.services import finish_due
from notifications.services import dispatch
from notifications.diaper_alerts import enqueue_diaper_alerts

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Finalize countdowns and dispatch Web Push."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        while True:
            try:
                close_old_connections()
                completed = finish_due()
                enqueue_diaper_alerts()
                delivered = dispatch()
                logger.info(
                    "countdown_cycle",
                    extra={"completed": completed, "deliveries_processed": delivered},
                )
            except Exception as error:
                logger.error(
                    "countdown_cycle_failed", extra={"error_type": type(error).__name__}
                )
                if options["once"]:
                    raise
            if options["once"]:
                return
            time.sleep(5)
