"""
Ingestion Service — Account Aggregator client, wired to Setu's real FIU API
contract (https://docs.setu.co/data/account-aggregator).

Flow implemented here:
  1. create_consent()        -> POST /consents            (returns id + redirect url)
  2. get_consent_status()    -> GET  /consents/{id}        (poll, or use the webhook)
  3. create_data_session()   -> POST /sessions             (against an ACTIVE consent)
  4. get_session_data()      -> GET  /sessions/{sessionId} (poll until PARTIAL/COMPLETED)
  5. decrypt each FI payload with aa_crypto.decrypt_fi_data()

Auth: Setu expects `x-client-id` / `x-client-secret` headers on every call
(confirmed in their FIU quickstart). Swap for whatever header names your
sandbox credentials page shows if they differ by product version.

None of this has been run against a live sandbox in this environment (no
network egress to Setu from here) — the request/response shapes are built
directly from Setu's published docs and Postman collection, but treat the
field names as "very likely correct, confirm against your own sandbox
response" rather than gospel, particularly for the data-session payload.
"""
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.aa_crypto import FIUKeyMaterial, decrypt_fi_data, generate_fiu_key_material

settings = get_settings()


@dataclass
class ConsentRequest:
    consent_id: str
    status: str
    redirect_url: str


@dataclass
class DataSession:
    session_id: str
    status: str


@dataclass
class FIAccountData:
    fip_id: str
    linked_account_ref: str
    decrypted_payload: bytes  # raw JSON/XML per the consent's requested format


class AccountAggregatorClient:
    def __init__(self):
        self.base_url = settings.SETU_BASE_URL.rstrip("/")
        self._headers = {
            "x-client-id": settings.SETU_CLIENT_ID,
            "x-client-secret": settings.SETU_CLIENT_SECRET,
            "x-product-instance-id": settings.SETU_PRODUCT_INSTANCE_ID,
            "Content-Type": "application/json",
        }

    # ---- 1. Consent ----
    def create_consent(
        self,
        customer_mobile: str,
        fi_types: list[str] | None = None,
        purpose_text: str = "Personal finance management",
        data_range_days: int = 90,
    ) -> ConsentRequest:
        now = datetime.now(timezone.utc)
        body = {
            "ver": "2.1.0",
            "timestamp": now.isoformat(),
            "txnid": str(uuid.uuid4()),
            "ConsentDetail": {
                "consentStart": now.isoformat(),
                "consentExpiry": (now + timedelta(days=365)).isoformat(),
                "consentMode": "STORE",
                "fetchType": "PERIODIC",
                "consentTypes": ["PROFILE", "SUMMARY", "TRANSACTIONS"],
                "fiTypes": fi_types or ["DEPOSIT"],
                "DataConsumer": {"id": settings.FIU_ID, "type": "FIU"},
                "Customer": {
                    "id": f"{customer_mobile}@setu",
                    "Identifiers": [{"type": "MOBILE", "value": customer_mobile}],
                },
                "Purpose": {
                    "code": "101",
                    "refUri": "https://api.rebit.org.in/aa/purpose/101.xml",
                    "text": purpose_text,
                    "Category": {"type": "string"},
                },
                "FIDataRange": {
                    "from": (now - timedelta(days=data_range_days)).isoformat(),
                    "to": now.isoformat(),
                },
                "DataLife": {"unit": "MONTH", "value": 1},
                "Frequency": {"unit": "HOUR", "value": 4},
                "redirectUrl": settings.AA_REDIRECT_URL,
            },
        }

        with httpx.Client(base_url=self.base_url, headers=self._headers, timeout=30) as client:
            resp = client.post("/consents", json=body)
            resp.raise_for_status()
            data = resp.json()

        return ConsentRequest(
            consent_id=data["id"],
            status=data.get("status", "PENDING"),
            redirect_url=data.get("url", f"https://anumati.setu.co/{data['id']}?redirect_url={settings.AA_REDIRECT_URL}"),
        )

    def get_consent_status(self, consent_id: str) -> str:
        with httpx.Client(base_url=self.base_url, headers=self._headers, timeout=30) as client:
            resp = client.get(f"/consents/{consent_id}")
            resp.raise_for_status()
            return resp.json().get("status", "PENDING")

    # ---- 2. Data session ----
    def create_data_session(self, consent_id: str, fi_data_range: dict[str, str], fmt: str = "json") -> tuple[DataSession, FIUKeyMaterial]:
        """Opens a data session against an ACTIVE consent. Generates and
        returns the ephemeral FIU key material used for this session —
        caller must hold onto it to decrypt the eventual response."""
        key_material = generate_fiu_key_material()

        body = {
            "consentId": consent_id,
            "DataRange": fi_data_range,
            "format": fmt,
            "KeyMaterial": key_material.to_consent_payload(),
        }

        with httpx.Client(base_url=self.base_url, headers=self._headers, timeout=30) as client:
            resp = client.post("/sessions", json=body)
            resp.raise_for_status()
            data = resp.json()

        return DataSession(session_id=data["id"], status=data.get("status", "PENDING")), key_material

    def get_session_data(self, session_id: str, key_material: FIUKeyMaterial) -> list[FIAccountData]:
        """Polls/fetches a data session and decrypts every FIP payload in
        the response. Call only once the session status is PARTIAL/COMPLETED
        (via webhook notification, or by polling this same endpoint)."""
        with httpx.Client(base_url=self.base_url, headers=self._headers, timeout=30) as client:
            resp = client.get(f"/sessions/{session_id}")
            resp.raise_for_status()
            data = resp.json()

        results: list[FIAccountData] = []
        for fip_entry in data.get("FI", []):
            decrypted = decrypt_fi_data(
                fiu_private_key=key_material.private_key,
                fiu_nonce_b64=key_material.nonce_b64,
                fip_public_key_b64=fip_entry["KeyMaterial"]["DHPublicKey"]["KeyValue"],
                fip_nonce_b64=fip_entry["KeyMaterial"]["Nonce"],
                encrypted_payload_b64=fip_entry["data"],
                iv_b64=fip_entry["KeyMaterial"].get("iv", fip_entry.get("iv", "")),
            )
            results.append(
                FIAccountData(
                    fip_id=fip_entry.get("fipId", "unknown"),
                    linked_account_ref=fip_entry.get("linkRefNumber", "unknown"),
                    decrypted_payload=decrypted,
                )
            )
        return results


aa_client = AccountAggregatorClient()
