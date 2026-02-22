from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.services.persistence import init_db
from app.api.v1.routes import adr as adr_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    logger = get_logger(__name__)
    init_db()
    logger.info("startup_complete", env=settings.app_env)
    yield
    logger.info("shutdown")


app = FastAPI(
    title="Architecture Decision Agent",
    description="A multi-agent pipeline that generates and evaluates Architecture Decision Records.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(
    adr_router.router,
    prefix="/api/v1/adr",
    tags=["ADR"],
)
