"""Operações de banco para Cliente. Isola SQL/ORM da camada de serviço."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cliente import Cliente


class ClienteRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        *,
        nome: str,
        email: str,
        tipo_solicitacao: str,
        valor_patrimonio: float,
    ) -> Cliente:
        cliente = Cliente(
            nome=nome,
            email=email,
            tipo_solicitacao=tipo_solicitacao,
            valor_patrimonio=valor_patrimonio,
            status="Aguardando Análise",
        )
        self.db.add(cliente)
        self.db.commit()
        self.db.refresh(cliente)
        return cliente

    def get_by_email(self, email: str) -> Cliente | None:
        stmt = select(Cliente).where(Cliente.email == email)
        return self.db.execute(stmt).scalar_one_or_none()

    def set_pipefy_card_id(self, cliente: Cliente, card_id: str) -> Cliente:
        cliente.pipefy_card_id = card_id
        self.db.commit()
        self.db.refresh(cliente)
        return cliente

    def update_status_e_prioridade(
        self, cliente: Cliente, status: str, prioridade: str
    ) -> Cliente:
        cliente.status = status
        cliente.prioridade = prioridade
        self.db.commit()
        self.db.refresh(cliente)
        return cliente
