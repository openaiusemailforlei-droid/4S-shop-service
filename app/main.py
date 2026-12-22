from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.errors import register_exception_handlers
from app.api.middleware import RequestContextMiddleware
from app.api.routes.agent import router as agent_router
from app.api.routes.conversations import router as conversations_router
from app.api.routes.health import router as health_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.registry import router as registry_router
from app.api.routes.skills import router as skills_router
from app.api.routes.workflows import router as workflows_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.infrastructure.db import close_database

@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    yield
    await close_database()

settings=get_settings()
app=FastAPI(title=settings.app_name,version="1.0.0",lifespan=lifespan)
app.add_middleware(RequestContextMiddleware)
register_exception_handlers(app)
for router in (health_router,skills_router,registry_router,agent_router,
               conversations_router,knowledge_router,workflows_router):
    app.include_router(router)
