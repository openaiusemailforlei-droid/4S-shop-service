# Phase 1B — Runtime Foundation

## Request lifecycle

1. Middleware accepts a caller request ID only if it matches a safe 1–64 character allowlist; otherwise it generates a UUID.
2. The ID is stored in request state and a ContextVar for the lifetime of the request.
3. The endpoint executes and the middleware adds the ID to the response header.
4. A completion log records method, path, status, elapsed milliseconds, and request ID.
5. Exception handlers serialize validation, HTTP, and unexpected errors into one response envelope.

## Error contract

Handled errors use error.code, error.message, error.details, and request_id. Validation details omit raw submitted values. Unexpected exceptions are logged server-side and return a generic 500 response. Stack traces and internal exception text are never returned to clients.

## Logging and privacy

JSON logs include timestamp, level, logger, message, and request ID. Request bodies, authorization headers, cookies, credentials, and customer data must not be logged. Production deployments should use centralized log collection, retention limits, and role-based access.

## Lifecycle

The FastAPI lifespan configures application logging at startup and disposes the SQLAlchemy engine at shutdown. The database engine is not opened merely by importing the application module.

## Health checks

/health/live checks process responsiveness. /health/ready checks database connectivity and returns 503 when unavailable. Liveness must not depend on downstream services, or dependency outages can cause unnecessary container restarts.
