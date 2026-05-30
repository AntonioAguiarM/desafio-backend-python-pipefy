"""Router de Webhook: POST /webhooks/pipefy/card-updated."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.webhook import WebhookPayload, WebhookResponse
from app.services.webhook_service import WebhookService

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post(
    "/pipefy/card-updated",
    response_model=WebhookResponse,
    summary="Recebe webhook do Pipefy e atualiza prioridade/status do cliente",
)
def receber_webhook(payload: WebhookPayload, db: Session = Depends(get_db)) -> WebhookResponse:
    service = WebhookService(db)
    return service.processar(payload)
