import logging
import re
import time
from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import get_settings
from app.core.request_context import request_id_var

logger = logging.getLogger(__name__)
_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        header_name = get_settings().request_id_header
        supplied_id = request.headers.get(header_name, "")
        request_id = supplied_id if _REQUEST_ID_PATTERN.fullmatch(supplied_id) else str(uuid4())
        request.state.request_id = request_id
        token = request_id_var.set(request_id)
        started_at = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers[header_name] = request_id
            return response
        except Exception:
            logger.exception("Unhandled exception while processing request")
            raise
        finally:
            elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
            logger.info(
                "HTTP request completed method=%s path=%s status=%s duration_ms=%s",
                request.method, request.url.path, status_code, elapsed_ms,
            )
            request_id_var.reset(token)
