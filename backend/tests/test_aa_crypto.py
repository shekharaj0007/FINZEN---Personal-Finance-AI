"""
Round-trip self-test for the ECDH+HKDF+AES-GCM scheme in aa_crypto.py.

This simulates the FIP side of the exchange locally so we can verify our
own encrypt/decrypt plumbing is internally consistent, independent of
whether Setu's sandbox uses the exact same salt ordering (see the note in
aa_crypto.py's docstring — that detail should be confirmed against a real
sandbox response, not assumed).
"""
import base64
import os

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.services.aa_crypto import (
    _derive_symmetric_key,
    decrypt_fi_data,
    generate_fiu_key_material,
)


def _simulate_fip_encrypt(fiu_public_b64: str, fiu_nonce_b64: str, plaintext: bytes):
    """Stands in for what the FIP/AA gateway does on their side."""
    fip_private = X25519PrivateKey.generate()
    fip_public_bytes = fip_private.public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw
    )
    fip_nonce = os.urandom(32)

    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PublicKey

    fiu_public = X25519PublicKey.from_public_bytes(base64.b64decode(fiu_public_b64))
    shared_secret = fip_private.exchange(fiu_public)

    fiu_nonce = base64.b64decode(fiu_nonce_b64)
    salt = fiu_nonce + fip_nonce
    aes_key = _derive_symmetric_key(shared_secret, salt)

    iv = os.urandom(12)
    ciphertext = AESGCM(aes_key).encrypt(iv, plaintext, None)

    return {
        "fip_public_b64": base64.b64encode(fip_public_bytes).decode(),
        "fip_nonce_b64": base64.b64encode(fip_nonce).decode(),
        "iv_b64": base64.b64encode(iv).decode(),
        "ciphertext_b64": base64.b64encode(ciphertext).decode(),
    }


def test_roundtrip_encrypt_decrypt():
    fiu_keys = generate_fiu_key_material()
    plaintext = b'{"Transactions": [{"amount": "450.00", "narration": "SWIGGY"}]}'

    fip_side = _simulate_fip_encrypt(fiu_keys.public_key_b64, fiu_keys.nonce_b64, plaintext)

    decrypted = decrypt_fi_data(
        fiu_private_key=fiu_keys.private_key,
        fiu_nonce_b64=fiu_keys.nonce_b64,
        fip_public_key_b64=fip_side["fip_public_b64"],
        fip_nonce_b64=fip_side["fip_nonce_b64"],
        encrypted_payload_b64=fip_side["ciphertext_b64"],
        iv_b64=fip_side["iv_b64"],
    )

    assert decrypted == plaintext
