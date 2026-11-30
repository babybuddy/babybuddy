"""Trigger the configured deployment only through verified HTTPS."""

import logging
import os
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

logger = logging.getLogger(__name__)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    logging.basicConfig(level=logging.INFO)
    url = os.environ.get("EASYPANEL_DEPLOY_WEBHOOK", "")
    try:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username:
            raise ValueError
    except ValueError:
        logger.error("deploy_webhook_invalid_https_url")
        return 1
    try:
        with build_opener(NoRedirect()).open(Request(url), timeout=30) as response:
            if not 200 <= response.status < 300:
                logger.error(
                    "deploy_webhook_rejected", extra={"status": response.status}
                )
                return 1
    except (URLError, OSError):
        logger.error("deploy_webhook_request_failed")
        return 1
    logger.info("deploy_webhook_accepted")
    return 0
