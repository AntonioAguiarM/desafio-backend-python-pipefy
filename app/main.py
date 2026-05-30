"""
Ponto de entrada da aplicação FastAPI.

Uso:
    uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.logging_config import configure_logging
from app.routers import clientes, webhooks


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    init_db()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Mundo Invest - Client Management & Pipefy Integration",
        version="1.0.0",
        description=(
            "API que gerencia clientes e simula integração com o Pipefy via "
            "mutations GraphQL (createCard e updateCardField)."
        ),
        lifespan=lifespan,
    )
    app.include_router(clientes.router)
    app.include_router(webhooks.router)

    @app.get("/health", tags=["infra"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
