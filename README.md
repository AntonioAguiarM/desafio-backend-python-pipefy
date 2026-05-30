# Mundo Invest — Client Management & Pipefy Integration

API em **Python + FastAPI** que gerencia clientes e simula a integração com o **Pipefy** via mutations GraphQL (`createCard` e `updateCardField`). O envio ao Pipefy é simulado (`dry_run=true`) — apenas o **payload exato** é construído e logado, fiel à documentação oficial.

> Stack: FastAPI · SQLAlchemy 2 · PostgreSQL (Docker) / SQLite (testes) · Pydantic v2 · structlog · pytest

---

## 1. Estrutura do projeto

```
app/
  main.py                # Factory FastAPI + lifespan (init_db + logging)
  config.py              # Settings (.env via pydantic-settings)
  database.py            # Engine, SessionLocal, get_db, init_db
  logging_config.py      # structlog (JSON)
  models/
    cliente.py           # ORM Cliente
    webhook_event.py     # ORM WebhookEvent (idempotência via PK)
  schemas/
    cliente.py           # Pydantic in/out
    webhook.py           # Pydantic in/out
  repositories/
    cliente_repo.py
    webhook_repo.py
  services/
    pipefy_client.py     # >>> PONTO ALTO: mutations GraphQL exatas
    cliente_service.py
    webhook_service.py
  routers/
    clientes.py          # POST /clientes
    webhooks.py          # POST /webhooks/pipefy/card-updated
tests/
  conftest.py
  test_clientes.py
  test_webhooks.py
Dockerfile
docker-compose.yml
requirements.txt
postman_collection.json
docs/roteiro-video.md
```

**Por que essas camadas?**

- `routers/` só lida com HTTP (validação Pydantic, status codes).
- `services/` concentra a regra de negócio (idempotência, prioridade, orquestração do Pipefy).
- `repositories/` isola SQLAlchemy — fica fácil trocar o banco.
- `pipefy_client.py` está em `services/` porque é uma dependência externa orquestrada.

---

## 2. Como rodar

### Opção A — Docker

```bash
docker compose up --build
```

Acesse:
- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health

### Opção B — Local (sem Docker, com SQLite)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell
pip install -r requirements.txt
copy .env.example .env
# Edite .env e use:  DATABASE_URL=sqlite:///./local.db
uvicorn app.main:app --reload
```

### Rodando os testes

```bash
pytest -v
```

Os testes usam **SQLite in-memory**, então não dependem do Docker nem de banco externo.

---

## 3. Exemplos de requisição

### 3.1 Criar cliente

```bash
curl -X POST http://localhost:8000/clientes \
  -H "Content-Type: application/json" \
  -d "{\"cliente_nome\":\"João Silva\",\"cliente_email\":\"joao.silva@example.com\",\"tipo_solicitacao\":\"Atualização cadastral\",\"valor_patrimonio\":250000}"
```

Resposta (201):
```json
{
  "id": 1,
  "nome": "João Silva",
  "email": "joao.silva@example.com",
  "status": "Aguardando Análise",
  "prioridade": null,
  "pipefy_card_id": "simulated-card-123456"
}
```

### 3.2 Webhook de atualização

```bash
curl -X POST http://localhost:8000/webhooks/pipefy/card-updated \
  -H "Content-Type: application/json" \
  -d "{\"event_id\":\"evt_123\",\"card_id\":\"card_456\",\"cliente_email\":\"joao.silva@example.com\",\"timestamp\":\"2026-05-18T12:00:00Z\"}"
```

Resposta (200):
```json
{ "processed": true, "status": "processed", "cliente_id": 1, "prioridade": "prioridade_alta" }
```

Reenviando o **mesmo `event_id`**:
```json
{ "processed": false, "status": "already_processed" }
```

---

## 4. Mutations GraphQL

Localizadas em [app/services/pipefy_client.py](app/services/pipefy_client.py), seguem a sintaxe da [documentação oficial do Pipefy](https://developers.pipefy.com/reference/cards):

**createCard**

```graphql
mutation CreateCard($input: CreateCardInput!) {
  createCard(input: $input) {
    card { id title }
  }
}
```
Variáveis: `pipe_id`, `title`, `fields_attributes: [{ field_id, field_value }]`.

**updateCardField** (atualiza **um** campo por chamada — no webhook usamos 2x: status e prioridade)

```graphql
mutation UpdateCardField($input: UpdateCardFieldInput!) {
  updateCardField(input: $input) {
    card { id title }
  }
}
```
Variáveis: `card_id`, `field_id`, `new_value`.

O método `PipefyClient.send()` apenas **loga** o payload em JSON (structlog) quando `PIPEFY_DRY_RUN=true`, atendendo ao enunciado de "simular o envio".

---

## 5. Regras de negócio

- Status inicial do cliente: **"Aguardando Análise"**
- Webhook calcula prioridade:
  - `valor_patrimonio >= 200.000` → **`prioridade_alta`**
  - `valor_patrimonio  < 200.000` → **`prioridade_normal`**
- Após o webhook, status do cliente vira **"Processado"**
- **Idempotência**: `event_id` é PK de `webhook_events`. Reenvios são ignorados.

---

## 6. Visão de Produção (AWS)

Como evoluir essa arquitetura para um ambiente real na AWS:

```
                       ┌──────────────────┐
   Pipefy ──webhook──▶ │   API Gateway    │
                       └────────┬─────────┘
                                ▼
                  ┌──────────────────────────┐
                  │ Lambda: webhook_receiver │  (FastAPI + Mangum)
                  └────────┬─────────────────┘
                           ▼  (enfileira evento)
                       ┌────────┐
                       │  SQS   │  ← buffer + retry + DLQ
                       └───┬────┘
                           ▼
                  ┌────────────────────────┐
                  │ Lambda: event_processor│
                  └───┬──────────────────┬─┘
                      ▼                  ▼
              ┌──────────────┐    ┌──────────────────┐
              │ RDS Postgres │    │ DynamoDB         │
              │ (clientes)   │    │ (event_id + TTL) │
              └──────────────┘    └──────────────────┘
```

**Decisões-chave:**

- **API Gateway + Lambda (FastAPI via [Mangum](https://mangum.io/))**: serverless, escala automaticamente, paga por requisição. Ideal para um endpoint de criação de cliente e um webhook receiver com tráfego irregular.
- **SQS entre receiver e processor**: o receiver só **valida e enfileira** (responde rápido ao Pipefy, evitando timeouts). Um segundo Lambda consome a fila com **retries automáticos** e **DLQ** para eventos problemáticos.
- **RDS PostgreSQL** (multi-AZ): dados transacionais dos clientes, com queries relacionais. O modelo SQLAlchemy migra direto.
- **DynamoDB** para idempotência: tabela `webhook_events` com `event_id` como partition key e **TTL** (ex.: 30 dias). Reads/writes de 1 item são consistentes e baratos; evita pressão no RDS para checagens de duplicidade.
- **Secrets Manager**: token do Pipefy e credenciais do RDS.
- **CloudWatch Logs + Metrics**: como já usamos structlog em JSON, os logs caem prontos no CloudWatch Insights.
- **X-Ray** para tracing distribuído (API Gateway → Lambda → RDS/DynamoDB).

**Vantagens dessa topologia:** escala horizontalmente sem servidor para gerenciar, isola falha de processamento do recebimento e tem custo proporcional ao uso.

---

## 7. Testes implementados

- `test_criar_cliente_payload_valido_salva_no_banco` — criação válida persiste no banco.
- `test_criar_cliente_email_invalido_retorna_422` — validação de e-mail.
- `test_create_card_mutation_estruturada_conforme_doc_pipefy` — confere shape da mutation.
- `test_webhook_patrimonio_alto_define_prioridade_alta` — regra `>= 200k`.
- `test_webhook_patrimonio_baixo_define_prioridade_normal` — regra `< 200k`.
- `test_webhook_event_id_duplicado_bloqueia_processamento` — idempotência.
- `test_webhook_dispara_duas_mutations_updateCardField` — 2 mutations (status + prioridade).
