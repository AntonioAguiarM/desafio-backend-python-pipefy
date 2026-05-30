"""
Camada de acesso ao banco: cria o engine SQLAlchemy, a SessionLocal e a
dependência `get_db` injetada nos endpoints FastAPI.

- Em produção/local com Docker, usamos PostgreSQL via DATABASE_URL.
- Para SQLite (testes), aplicamos o parâmetro `check_same_thread=False`.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base declarativa para todos os modelos ORM."""


settings = get_settings()

connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)


def get_db():
    """Dependência FastAPI: abre uma sessão por request e fecha ao final."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Cria todas as tabelas. Chamada no startup da aplicação."""
    # Importa os modelos para que o metadata os conheça antes do create_all.
    from app.models import cliente, webhook_event  # noqa: F401

    Base.metadata.create_all(bind=engine)
