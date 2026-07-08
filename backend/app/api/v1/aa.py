import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.services.aa_client import aa_client
from app.workers.tasks import ingest_aa_transactions

router = APIRouter(prefix="/aa", tags=["Account Aggregator"])


class ConsentInitiateRequest(BaseModel):
    mobile_number: str


class ConsentInitiateResponse(BaseModel):
    consent_id: str
    redirect_url: str


@router.post("/consent", response_model=ConsentInitiateResponse)
def initiate_consent(
    payload: ConsentInitiateRequest,
    current_user: User = Depends(get_current_user),
):
    """Kicks off the AA consent flow — the frontend should redirect the
    user to `redirect_url` to approve data sharing on Setu's screens."""
    try:
        consent = aa_client.create_consent(customer_mobile=payload.mobile_number)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Setu rejected the consent request: {e.response.text}")
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Could not reach Setu AA sandbox: {e}")
    # In production: persist consent.consent_id against current_user.id here,
    # so the webhook/poll below can look up which user a consent belongs to.
    return ConsentInitiateResponse(consent_id=consent.consent_id, redirect_url=consent.redirect_url)


@router.get("/consent/{consent_id}/status")
def consent_status(consent_id: str, current_user: User = Depends(get_current_user)):
    try:
        status_value = aa_client.get_consent_status(consent_id)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Setu error: {e.response.text}")
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Could not reach Setu AA sandbox: {e}")
    return {"consent_id": consent_id, "status": status_value}


@router.post("/consent/{consent_id}/sync")
def trigger_sync(
    consent_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Once consent status is ACTIVE, call this to kick off an async
    ingestion job that opens a data session, fetches, decrypts, and
    categorizes the resulting transactions."""
    try:
        status_value = aa_client.get_consent_status(consent_id)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Setu error: {e.response.text}")
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Could not reach Setu AA sandbox: {e}")

    if status_value != "ACTIVE":
        raise HTTPException(status_code=409, detail=f"Consent is not active yet (status: {status_value})")

    task = ingest_aa_transactions.delay(
        user_id=str(current_user.id),
        tenant_id=str(current_user.tenant_id),
        consent_id=consent_id,
    )
    return {"task_id": task.id, "status": "queued"}


@router.post("/webhook/consent-notification")
def consent_webhook(payload: dict):
    """Setu calls this when a user acts on a consent request (approve/reject).
    Wire your AA_NOTIFICATION_SHARED_SECRET verification here before trusting
    the payload in production."""
    # TODO: verify webhook signature/shared-secret per Setu's notification docs
    return {"received": True}


@router.post("/webhook/fi-notification")
def fi_data_webhook(payload: dict):
    """Setu calls this when a data session's FI data is ready to fetch.
    In production, this should enqueue the same ingest_aa_transactions
    task rather than requiring the user-triggered /sync above."""
    # TODO: verify webhook signature, extract sessionId, enqueue Celery task
    return {"received": True}
