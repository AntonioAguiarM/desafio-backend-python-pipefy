"""Router do recurso Cliente: POST /clientes."""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.cliente import ClienteCreate, ClienteResponse
from app.services.cliente_service import ClienteService

router = APIRouter(prefix="/clientes", tags=["clientes"])


@router.post(
    "",
    response_model=ClienteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cria um cliente e dispara a mutation createCard ao Pipefy",
)
def criar_cliente(payload: ClienteCreate, db: Session = Depends(get_db)) -> ClienteResponse:
    service = ClienteService(db)
    cliente = service.criar(payload)
    return ClienteResponse.model_validate(
        {
            "id": cliente.id,
            "nome": cliente.nome,
            "email": cliente.email,
            "tipo_solicitacao": cliente.tipo_solicitacao,
            "valor_patrimonio": cliente.valor_patrimonio,
            "status": cliente.status,
            "prioridade": cliente.prioridade,
            "pipefy_card_id": cliente.pipefy_card_id,
            "created_at": cliente.created_at,
            "updated_at": cliente.updated_at,
        }
    )
