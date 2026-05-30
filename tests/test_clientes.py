"""Testes do POST /clientes."""
from app.models.cliente import Cliente
from app.services.pipefy_client import (
    CREATE_CARD_MUTATION,
    PipefyClient,
)


def test_criar_cliente_payload_valido_salva_no_banco(client, db_session):
    payload = {
        "cliente_nome": "João Silva",
        "cliente_email": "joao.silva@example.com",
        "tipo_solicitacao": "Atualização cadastral",
        "valor_patrimonio": 250000,
    }
    resp = client.post("/clientes", json=payload)

    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["nome"] == "João Silva"
    assert body["status"] == "Aguardando Análise"
    assert body["pipefy_card_id"] is not None  # createCard simulado retornou um id

    # Confere persistência direta no banco.
    cliente = db_session.query(Cliente).filter_by(email="joao.silva@example.com").one()
    assert cliente.valor_patrimonio == 250000
    assert cliente.status == "Aguardando Análise"


def test_criar_cliente_email_invalido_retorna_422(client):
    payload = {
        "cliente_nome": "Maria",
        "cliente_email": "email-invalido",
        "tipo_solicitacao": "Atualização cadastral",
        "valor_patrimonio": 1000,
    }
    resp = client.post("/clientes", json=payload)
    assert resp.status_code == 422


def test_create_card_mutation_estruturada_conforme_doc_pipefy():
    """
    Garante que a mutation createCard segue rigorosamente a sintaxe da
    documentação oficial do Pipefy:
        https://developers.pipefy.com/reference/cards
    """
    pipefy = PipefyClient()
    payload = pipefy.build_create_card_payload(
        nome="João Silva",
        email="joao@example.com",
        valor_patrimonio=250000,
    )

    # Query é exatamente a constante exposta.
    assert payload["query"] == CREATE_CARD_MUTATION

    # Palavras-chave obrigatórias da doc oficial.
    q = payload["query"]
    assert "createCard" in q
    assert "CreateCardInput!" in q
    assert "card {" in q

    # Variáveis seguem o shape do input definido pela doc.
    inp = payload["variables"]["input"]
    assert "pipe_id" in inp
    assert "title" in inp
    assert isinstance(inp["fields_attributes"], list)
    for field in inp["fields_attributes"]:
        assert set(field.keys()) == {"field_id", "field_value"}
