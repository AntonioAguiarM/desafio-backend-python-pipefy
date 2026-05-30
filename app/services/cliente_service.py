"""Serviço de Cliente: orquestra persistência local + mutation createCard."""
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.cliente import Cliente
from app.repositories.cliente_repo import ClienteRepository
from app.schemas.cliente import ClienteCreate
from app.services.pipefy_client import PipefyClient


class ClienteService:
    def __init__(self, db: Session, pipefy_client: PipefyClient | None = None):
        self.repo = ClienteRepository(db)
        self.pipefy = pipefy_client or PipefyClient()

    def criar(self, payload: ClienteCreate) -> Cliente:
        # 1) Persistência local com status inicial "Aguardando Análise".
        try:
            cliente = self.repo.create(
                nome=payload.cliente_nome,
                email=payload.cliente_email,
                tipo_solicitacao=payload.tipo_solicitacao,
                valor_patrimonio=payload.valor_patrimonio,
            )
        except IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cliente com este e-mail já existe.",
            )

        # 2) Mapeamento Pipefy: monta e "envia" a mutation createCard.
        resp = self.pipefy.create_card(
            nome=cliente.nome,
            email=cliente.email,
            valor_patrimonio=cliente.valor_patrimonio,
        )

        # 3) Guarda o card_id retornado pelo Pipefy (simulado).
        self.repo.set_pipefy_card_id(cliente, resp.card_id)
        return cliente
