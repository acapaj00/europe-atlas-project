"""FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.config import get_settings
from app.errors import register_exception_handlers
from app.logging_config import configure_logging
from app.middleware.timing import ResponseTimeMiddleware
from app.routers import cities, countries, health, layers


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(debug=settings.debug)

    app = FastAPI(
        title="European Geo-Ecological Atlas API",
        version=__version__,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["*"],
    )
    app.add_middleware(ResponseTimeMiddleware)

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(countries.router)
    app.include_router(layers.router)
    app.include_router(cities.router)

    return app


app = create_app()
