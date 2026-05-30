"""
PipefyClient — responsável por construir e simular o envio das mutations
GraphQL ao Pipefy. A sintaxe segue a documentação oficial:

    https://developers.pipefy.com/reference/cards

Mutations utilizadas:

1) createCard — cria um card no pipe.
   Utiliza variáveis GraphQL (CreateCardInput!) para separar dados da query.

2) updateCardField — atualiza um campo específico de um card.
   Como a mutation atualiza apenas um campo por vez, o webhook a chama
   duas vezes: uma para status e outra para prioridade.
"""
from dataclasses import dataclass
from typing import Any

from app.config import Settings, get_settings
from app.logging_config import get_logger

logger = get_logger("pipefy")


# ---------------------------------------------------------------------------
# Strings das mutations GraphQL (idênticas à documentação oficial do Pipefy).
# ---------------------------------------------------------------------------

CREATE_CARD_MUTATION = """
mutation CreateCard($input: CreateCardInput!) {
  createCard(input: $input) {
    card {
      id
      title
    }
  }
}
""".strip()

UPDATE_CARD_FIELD_MUTATION = """
mutation UpdateCardField($input: UpdateCardFieldInput!) {
  updateCardField(input: $input) {
    card {
      id
      title
    }
  }
}
""".strip()


@dataclass
class PipefyResponse:
    """Resposta simulada da API do Pipefy."""

    card_id: str
    raw: dict[str, Any]


class PipefyClient:
    """Cliente que constrói e (simula) envia mutations GraphQL ao Pipefy."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    # ----------------------------- BUILDERS -----------------------------

    def build_create_card_payload(
        self, *, nome: str, email: str, valor_patrimonio: float
    ) -> dict[str, Any]:
        """
        Monta o payload da mutation createCard com as variáveis corretas.

        Os IDs dos campos (field_id) vêm da configuração — no Pipefy real,
        eles seriam obtidos do pipe via query de fields.
        """
        s = self.settings
        variables = {
            "input": {
                "pipe_id": s.pipefy_pipe_id,
                "title": f"Solicitação - {nome}",
                "fields_attributes": [
                    {"field_id": s.pipefy_field_id_nome, "field_value": nome},
                    {"field_id": s.pipefy_field_id_email, "field_value": email},
                    {
                        "field_id": s.pipefy_field_id_valor_patrimonio,
                        "field_value": valor_patrimonio,
                    },
                ],
            }
        }
        return {"query": CREATE_CARD_MUTATION, "variables": variables}

    def build_update_card_field_payload(
        self, *, card_id: str, field_id: str, new_value: Any
    ) -> dict[str, Any]:
        """Monta o payload da mutation updateCardField (um campo por chamada)."""
        variables = {
            "input": {
                "card_id": card_id,
                "field_id": field_id,
                "new_value": new_value,
            }
        }
        return {"query": UPDATE_CARD_FIELD_MUTATION, "variables": variables}

    # ----------------------------- SEND ---------------------------------

    def send(self, payload: dict[str, Any]) -> PipefyResponse:
        """
        Envia (ou simula o envio de) uma mutation ao endpoint GraphQL do Pipefy.

        Se PIPEFY_DRY_RUN=true, apenas loga o payload em JSON estruturado
        sem fazer chamada HTTP real. Para integrar de verdade, substitua
        este bloco por um httpx.post(url, json=payload, headers=...).
        """
        if self.settings.pipefy_dry_run:
            logger.info(
                "pipefy.mutation.simulated",
                url=self.settings.pipefy_api_url,
                query=payload["query"],
                variables=payload["variables"],
            )
            return PipefyResponse(
                card_id=f"simulated-card-{abs(hash(str(payload['variables']))) % 10_000_000}",
                raw={"data": {"simulated": True}},
            )

        raise NotImplementedError(
            "Envio real ao Pipefy não está habilitado. Configure PIPEFY_DRY_RUN=false e defina o token."
        )

    # ----------------------- ALTO NÍVEL (fachada) -----------------------

    def create_card(
        self, *, nome: str, email: str, valor_patrimonio: float
    ) -> PipefyResponse:
        payload = self.build_create_card_payload(
            nome=nome, email=email, valor_patrimonio=valor_patrimonio
        )
        return self.send(payload)

    def update_card_field(
        self, *, card_id: str, field_id: str, new_value: Any
    ) -> PipefyResponse:
        payload = self.build_update_card_field_payload(
            card_id=card_id, field_id=field_id, new_value=new_value
        )
        return self.send(payload)
