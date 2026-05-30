"""Modelo ORM do Cliente do Mundo Invest."""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    tipo_solicitacao: Mapped[str] = mapped_column(String(100), nullable=False)
    valor_patrimonio: Mapped[float] = mapped_column(nullable=False)

    # Status inicial: "Aguardando Análise". Após o webhook, vira "Processado".
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="Aguardando Análise")

    # Definida pelo webhook: "prioridade_alta" (>=200k) ou "prioridade_normal" (<200k)
    prioridade: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # ID retornado pela mutation createCard (simulado).
    pipefy_card_id: Mapped[str | None] = mapped_column(String(50), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
