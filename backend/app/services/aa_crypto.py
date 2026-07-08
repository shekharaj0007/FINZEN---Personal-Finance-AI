"""
FI data end-to-end encryption, per the ReBIT Account Aggregator technical
specification (the same scheme Setu, Finvu, and OneMoney all implement,
since it's mandated by the AA framework, not a Setu-specific detail).

Scheme: ECDH over Curve25519 -> HKDF-SHA256 to derive a symmetric key ->
AES-256-ECB-with-derived-IV is what the spec historically used in v1;
most current gateways (including Setu) use AES/GCM. This module implements
the ECDH + HKDF derivation exactly per spec, and AES-GCM for the symmetric
step, which is what Setu's sandbox returns as of their v2 API.

IMPORTANT: when wiring this against a real sandbox, verify the exact salt
ordering (remote nonce || local nonce vs local || remote) and cipher mode
against the actual response payload / Setu's Postman collection — gateways
have historically differed on byte order here, and this is the one detail
worth confirming empirically rather than trusting any single write-up.
Reference: https://api.rebit.org.in and https://docs.setu.co/data/account-aggregator
"""
import base64
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


@dataclass
class FIUKeyMaterial:
    """What the FIU (us) generates and sends in the FI/data-session request,
    matching the AA spec's KeyMaterial object shape."""

    private_key: X25519PrivateKey
    public_key_b64: str
    nonce_b64: str

    def to_consent_payload(self) -> dict:
        return {
            "cryptoAlg": "ECDH",
            "curve": "Curve25519",
            "params": {},
            "DHPublicKey": {
                "expiry": "",
                "Parameters": "",
                "KeyValue": self.public_key_b64,
            },
            "Nonce": self.nonce_b64,
        }


def generate_fiu_key_material() -> FIUKeyMaterial:
    """Generates a fresh ephemeral X25519 keypair + nonce for one FI data
    request. Per spec, these MUST be ephemeral — never reuse across requests."""
    private_key = X25519PrivateKey.generate()
    public_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    nonce = os.urandom(32)
    return FIUKeyMaterial(
        private_key=private_key,
        public_key_b64=base64.b64encode(public_bytes).decode(),
        nonce_b64=base64.b64encode(nonce).decode(),
    )


def _derive_symmetric_key(shared_secret: bytes, salt: bytes) -> bytes:
    """HKDF-SHA256 over the ECDH shared secret, per the AA encryption spec."""
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=b"").derive(shared_secret)


def decrypt_fi_data(
    fiu_private_key: X25519PrivateKey,
    fiu_nonce_b64: str,
    fip_public_key_b64: str,
    fip_nonce_b64: str,
    encrypted_payload_b64: str,
    iv_b64: str,
) -> bytes:
    """Decrypts a single FI data blob using the FIU's ephemeral private key
    plus the FIP's public key + nonce returned alongside the encrypted payload.

    Returns the decrypted plaintext bytes (typically an XML or JSON FI
    data document, per the consent's requested format).
    """
    fip_public_key = X25519PublicKey.from_public_bytes(base64.b64decode(fip_public_key_b64))
    shared_secret = fiu_private_key.exchange(fip_public_key)

    fiu_nonce = base64.b64decode(fiu_nonce_b64)
    fip_nonce = base64.b64decode(fip_nonce_b64)
    salt = fiu_nonce + fip_nonce  # verify ordering against sandbox response — see module docstring

    aes_key = _derive_symmetric_key(shared_secret, salt)

    aesgcm = AESGCM(aes_key)
    iv = base64.b64decode(iv_b64)
    ciphertext = base64.b64decode(encrypted_payload_b64)
    return aesgcm.decrypt(iv, ciphertext, None)
