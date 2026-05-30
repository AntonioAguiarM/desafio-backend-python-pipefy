"""Schema Pydantic do payload de webhook (POST /webhooks/pipefy/card-updated)."""
from pydantic import BaseModel, EmailStr, Field


class WebhookPayload(BaseModel):
    event_id: str = Field(..., min_length=1)
    card_id: str = Field(..., min_length=1)
    cliente_email: EmailStr
    timestamp: str = Field(..., min_length=1)


class WebhookResponse(BaseModel):
    processed: bool
    status: str  # "processed" | "already_processed"
    cliente_id: int | None = None
    prioridade: str | None = None
