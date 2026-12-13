"""Application factory."""
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, build_engine, build_session_factory
from app.errors import register_error_handlers
from app.routers import auth


def create_app(database_url: str | None = None) -> FastAPI:
    """Build a fully wired FastAPI app.

    ``database_url`` overrides the configured database; tests use it to give
    each app instance an isolated database.
    """
    settings = get_settings()
    engine = build_engine(database_url or settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="Ticketbooth API", version="0.1.0", lifespan=lifespan)
    app.state.session_factory = build_session_factory(engine)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(auth.router)

    @app.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
