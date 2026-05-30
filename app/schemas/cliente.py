"""Schemas Pydantic para o recurso Cliente (entrada/saída da API)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ClienteCreate(BaseModel):
    """Payload de entrada do POST /clientes."""

    cliente_nome: str = Field(..., min_length=1, max_length=255)
    cliente_email: EmailStr
    tipo_solicitacao: str = Field(..., min_length=1, max_length=100)
    valor_patrimonio: float = Field(..., ge=0)


class ClienteResponse(BaseModel):
    """Representação do cliente devolvida pela API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: EmailStr
    tipo_solicitacao: str
    valor_patrimonio: float
    status: str
    prioridade: str | None
    pipefy_card_id: str | None
    created_at: datetime
    updated_at: datetime
