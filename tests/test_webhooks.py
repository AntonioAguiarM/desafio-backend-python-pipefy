"""Testes do POST /webhooks/pipefy/card-updated."""
from unittest.mock import patch

from app.models.cliente import Cliente
from app.services.pipefy_client import UPDATE_CARD_FIELD_MUTATION, PipefyClient


def _criar_cliente_no_banco(client, valor_patrimonio: float, email: str = "joao@example.com"):
    payload = {
        "cliente_nome": "João Silva",
        "cliente_email": email,
        "tipo_solicitacao": "Atualização cadastral",
        "valor_patrimonio": valor_patrimonio,
    }
    resp = client.post("/clientes", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_webhook_patrimonio_alto_define_prioridade_alta(client, db_session):
    _criar_cliente_no_banco(client, valor_patrimonio=250000)

    resp = client.post(
        "/webhooks/pipefy/card-updated",
        json={
            "event_id": "evt_001",
            "card_id": "card_456",
            "cliente_email": "joao@example.com",
            "timestamp": "2026-05-18T12:00:00Z",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["processed"] is True
    assert body["prioridade"] == "prioridade_alta"

    cliente = db_session.query(Cliente).filter_by(email="joao@example.com").one()
    assert cliente.status == "Processado"
    assert cliente.prioridade == "prioridade_alta"


def test_webhook_patrimonio_baixo_define_prioridade_normal(client, db_session):
    _criar_cliente_no_banco(client, valor_patrimonio=100000)

    resp = client.post(
        "/webhooks/pipefy/card-updated",
        json={
            "event_id": "evt_002",
            "card_id": "card_456",
            "cliente_email": "joao@example.com",
            "timestamp": "2026-05-18T12:00:00Z",
        },
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["prioridade"] == "prioridade_normal"


def test_webhook_event_id_duplicado_bloqueia_processamento(client):
    _criar_cliente_no_banco(client, valor_patrimonio=250000)

    body = {
        "event_id": "evt_dup_999",
        "card_id": "card_456",
        "cliente_email": "joao@example.com",
        "timestamp": "2026-05-18T12:00:00Z",
    }

    first = client.post("/webhooks/pipefy/card-updated", json=body)
    second = client.post("/webhooks/pipefy/card-updated", json=body)

    assert first.status_code == 200
    assert first.json()["status"] == "processed"

    assert second.status_code == 200
    assert second.json()["status"] == "already_processed"
    assert second.json()["processed"] is False


def test_webhook_dispara_duas_mutations_updateCardField(client):
    """
    A mutation updateCardField (doc oficial) atualiza UM campo por vez.
    Portanto, o webhook deve disparar 2 chamadas: status e prioridade.
    """
    _criar_cliente_no_banco(client, valor_patrimonio=250000)

    with patch.object(PipefyClient, "send", autospec=True) as mock_send:
        # Retorna um stub equivalente ao PipefyResponse para qualquer chamada.
        from app.services.pipefy_client import PipefyResponse

        mock_send.return_value = PipefyResponse(card_id="simulated", raw={})

        client.post(
            "/webhooks/pipefy/card-updated",
            json={
                "event_id": "evt_mutations",
                "card_id": "card_456",
                "cliente_email": "joao@example.com",
                "timestamp": "2026-05-18T12:00:00Z",
            },
        )

    # Pega só as chamadas que são updateCardField (excluindo a possível createCard).
    update_calls = [
        call
        for call in mock_send.call_args_list
        if call.args[1]["query"] == UPDATE_CARD_FIELD_MUTATION
    ]
    assert len(update_calls) == 2, (
        f"Esperava 2 chamadas updateCardField (status+prioridade), "
        f"obteve {len(update_calls)}"
    )

    # Verifica que uma alterou status="Processado" e a outra a prioridade.
    new_values = [c.args[1]["variables"]["input"]["new_value"] for c in update_calls]
    assert "Processado" in new_values
    assert "prioridade_alta" in new_values
