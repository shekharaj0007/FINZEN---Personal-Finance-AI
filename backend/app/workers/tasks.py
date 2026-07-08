"""
Async tasks running on the event bus side of the architecture (Kafka/RabbitMQ
in production; Celery+Redis here for a scaffold that runs anywhere).
"""
import uuid
from datetime import date, datetime, timedelta, timezone

from app.db.session import SessionLocal
from app.models.finance import Transaction
from app.services.aa_client import aa_client
from app.services.categorization import categorizer
from app.services.fi_data_parser import parse_deposit_transactions
from app.workers.celery_app import celery_app


@celery_app.task(name="ingest_aa_transactions")
def ingest_aa_transactions(user_id: str, tenant_id: str, consent_id: str):
    """Opens a data session against an ACTIVE consent, fetches + decrypts
    the FI data, parses it, and writes transactions through the same
    categorization path as manual entries.

    Note: in production this session-open -> wait-for-notification ->
    fetch flow should be split across two tasks with the wait driven by
    the fi-notification webhook, rather than fetching immediately — Setu
    needs time to pull data from the FIP after a session is opened. This
    scaffold fetches immediately for simplicity; add a retry/backoff (or
    a webhook-triggered second task) before relying on this in production.
    """
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        session, key_material = aa_client.create_data_session(
            consent_id=consent_id,
            fi_data_range={
                "from": (now - timedelta(days=90)).isoformat(),
                "to": now.isoformat(),
            },
        )

        fi_accounts = aa_client.get_session_data(session.session_id, key_material)

        created = 0
        for account in fi_accounts:
            for raw_txn in parse_deposit_transactions(account.decrypted_payload):
                result = categorizer.categorize(merchant=None, description=raw_txn["narration"])
                try:
                    txn_date = datetime.strptime(raw_txn["date"], "%Y-%m-%d").date() if raw_txn["date"] else date.today()
                except ValueError:
                    txn_date = date.today()

                txn = Transaction(
                    id=uuid.uuid4(),
                    tenant_id=uuid.UUID(tenant_id),
                    user_id=uuid.UUID(user_id),
                    amount=raw_txn["amount"],
                    merchant=raw_txn["narration"],
                    raw_description=raw_txn["narration"],
                    category=result.category,
                    category_confidence=result.confidence,
                    source="aa",
                    txn_date=txn_date,
                )
                db.add(txn)
                created += 1
        db.commit()
        return {"created": created, "session_id": session.session_id}
    finally:
        db.close()


@celery_app.task(name="send_budget_nudge")
def send_budget_nudge(user_id: str, category: str, message: str):
    """Notification Service stub — swap for real push/SMS/email provider."""
    print(f"[NOTIFY] user={user_id} category={category} :: {message}")
    return {"sent": True}
