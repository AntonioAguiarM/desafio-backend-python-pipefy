"""Operações de banco para WebhookEvent. Foco em idempotência."""
from sqlalchemy.orm import Session

from app.models.webhook_event import WebhookEvent


class WebhookEventRepository:
    def __init__(self, db: Session):
        self.db = db

    def exists(self, event_id: str) -> bool:
        return self.db.get(WebhookEvent, event_id) is not None

    def create(
        self, *, event_id: str, card_id: str, cliente_email: str, timestamp: str
    ) -> WebhookEvent:
        evt = WebhookEvent(
            event_id=event_id,
            card_id=card_id,
            cliente_email=cliente_email,
            timestamp=timestamp,
        )
        self.db.add(evt)
        self.db.commit()
        self.db.refresh(evt)
        return evt
