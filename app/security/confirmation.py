from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any

from app.core.config import get_settings


class ConfirmationService:
    @staticmethod
    def _payload_digest(payload: dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def issue(
        self,
        actor_id: str,
        operation: str,
        payload: dict[str, Any],
        ttl_seconds: int = 300,
    ) -> dict[str, Any]:
        if not 30 <= ttl_seconds <= 900:
            raise ValueError("Confirmation TTL must be between 30 and 900 seconds")
        secret = get_settings().confirmation_secret
        if secret == "replace-this-secret-before-deployment" or len(secret) < 32:
            raise RuntimeError("A strong CONFIRMATION_SECRET must be configured")
        expires_at = int(time.time()) + ttl_seconds
        digest = self._payload_digest(payload)
        body = f"{actor_id}:{operation}:{digest}:{expires_at}"
        signature = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
        return {"token": f"{body}:{signature}", "expires_at": expires_at}

    def verify(
        self,
        token: str,
        actor_id: str,
        operation: str,
        payload: dict[str, Any],
    ) -> bool:
        try:
            uid, op, digest, expiry, signature = token.split(":", 4)
            body = ":".join((uid, op, digest, expiry))
            secret = get_settings().confirmation_secret
            expected = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
            actual = self._payload_digest(payload)
            return (
                uid == actor_id
                and op == operation
                and hmac.compare_digest(digest, actual)
                and int(expiry) >= int(time.time())
                and hmac.compare_digest(signature, expected)
            )
        except (ValueError, TypeError):
            return False
