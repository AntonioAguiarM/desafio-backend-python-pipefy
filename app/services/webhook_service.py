"""
Serviço de Webhook: idempotência + regra de prioridade + 2x updateCardField.

Regra de negócio:
- valor_patrimonio >= 200000 -> "prioridade_alta"
- valor_patrimonio  < 200000 -> "prioridade_normal"
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.repositories.cliente_repo import ClienteRepository
from app.repositories.webhook_repo import WebhookEventRepository
from app.schemas.webhook import WebhookPayload, WebhookResponse
from app.services.pipefy_client import PipefyClient

LIMITE_PRIORIDADE_ALTA = 200_000
STATUS_PROCESSADO = "Processado"


def calcular_prioridade(valor_patrimonio: float) -> str:
    if valor_patrimonio >= LIMITE_PRIORIDADE_ALTA:
        return "prioridade_alta"
    return "prioridade_normal"


class WebhookService:
    def __init__(self, db: Session, pipefy_client: PipefyClient | None = None):
        self.db = db
        self.cliente_repo = ClienteRepository(db)
        self.event_repo = WebhookEventRepository(db)
        self.pipefy = pipefy_client or PipefyClient()
        self.settings = get_settings()

    def processar(self, payload: WebhookPayload) -> WebhookResponse:
        # 1) IDEMPOTÊNCIA: já processado? devolve resposta sem efeito.
        if self.event_repo.exists(payload.event_id):
            return WebhookResponse(
                processed=False, status="already_processed"
            )

        # 2) Buscar cliente pelo e-mail.
        cliente = self.cliente_repo.get_by_email(payload.cliente_email)
        if cliente is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cliente não encontrado para o e-mail informado.",
            )

        # 3) Calcular prioridade conforme regra de negócio.
        prioridade = calcular_prioridade(cliente.valor_patrimonio)

        # 4) Mapeamento de update (GraphQL): duas chamadas updateCardField,
        #    pois a mutation oficial do Pipefy atualiza UM campo por vez.
        card_id = cliente.pipefy_card_id or payload.card_id

        self.pipefy.update_card_field(
            card_id=card_id,
            field_id=self.settings.pipefy_field_id_status,
            new_value=STATUS_PROCESSADO,
        )
        self.pipefy.update_card_field(
            card_id=card_id,
            field_id=self.settings.pipefy_field_id_prioridade,
            new_value=prioridade,
        )

        # 5) Atualizar banco local e registrar evento (idempotência futura).
        self.cliente_repo.update_status_e_prioridade(
            cliente, status=STATUS_PROCESSADO, prioridade=prioridade
        )
        self.event_repo.create(
            event_id=payload.event_id,
            card_id=payload.card_id,
            cliente_email=payload.cliente_email,
            timestamp=payload.timestamp,
        )

        return WebhookResponse(
            processed=True,
            status="processed",
            cliente_id=cliente.id,
            prioridade=prioridade,
        )
