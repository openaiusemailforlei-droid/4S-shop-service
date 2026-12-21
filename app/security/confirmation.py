from __future__ import annotations
import hashlib, hmac, json, time
from app.core.config import get_settings

class ConfirmationService:
    def issue(self, actor_id: str, operation: str, payload: dict, ttl_seconds: int=300) -> dict:
        expires=int(time.time())+ttl_seconds
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        body=f"{actor_id}:{operation}:{digest}:{expires}"
        secret=get_settings().confirmation_secret
        signature=hmac.new(secret.encode(),body.encode(),hashlib.sha256).hexdigest()
        return {"token":f"{body}:{signature}","expires_at":expires}
    def verify(self, token: str, actor_id: str, operation: str, payload: dict) -> bool:
        try:
            uid,op,digest,expiry,sig=token.split(":",4)
            body=":".join((uid,op,digest,expiry))
            expected=hmac.new(get_settings().confirmation_secret.encode(),body.encode(),hashlib.sha256).hexdigest()
            actual=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            return uid==actor_id and op==operation and digest==actual and int(expiry)>=int(time.time()) and hmac.compare_digest(sig,expected)
        except (ValueError,TypeError): return False
