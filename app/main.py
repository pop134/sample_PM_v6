"""Application factory.

``create_app`` wires configuration, error handling, the JSON API, the
server-rendered UI and static assets into a single FastAPI application. Keeping
this in a factory makes it trivial to build isolated instances in tests.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.database import init_db
from app.core.errors import register_error_handlers
from app.web.routes.router import web_router
from app.web.templating import STATIC_DIR


@asynccontextmanager
async def _lifespan(app: FastAPI):
    # Ensure the schema exists before the app starts serving requests.
    init_db()
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=_lifespan,
    )

    register_error_handlers(app)

    app.include_router(api_router)
    app.include_router(web_router)

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    return app


app = create_app()
