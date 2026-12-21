from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.middleware import RequestContextMiddleware
from app.api.routes.health import router as health_router
from app.api.routes.skills import router as skills_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.infrastructure.db import close_database


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    yield
    await close_database()


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.2.0", lifespan=lifespan)
app.add_middleware(RequestContextMiddleware)
register_exception_handlers(app)
app.include_router(health_router)
app.include_router(skills_router)
