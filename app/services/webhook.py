import hashlib
import hmac
import json

import httpx

from app.core import config
from app.core.logger import get_logger

logger = get_logger(__name__)


def send_hot_lead_alert(payload: dict) -> None:
    if not config.WEBHOOK_URL:
        return
    body = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json"}
    if config.WEBHOOK_SECRET:
        signature = hmac.new(config.WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
        headers["X-Signature-SHA256"] = signature
    try:
        httpx.post(config.WEBHOOK_URL, content=body, headers=headers, timeout=10).raise_for_status()
    except httpx.HTTPError:
        logger.exception("Webhook delivery failed")