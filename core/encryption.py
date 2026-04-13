import os
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings


def _get_key() -> bytes:
    key_b64 = settings.ENCRYPTION_KEY
    if not key_b64:
        # Dev fallback: 32-byte zero key (NOT for production)
        return b'\x00' * 32
    return base64.b64decode(key_b64)


def encrypt(plaintext: str) -> tuple[str, str]:
    """Returns (ciphertext_b64, nonce_b64)"""
    key = _get_key()
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ct = aesgcm.encrypt(nonce, plaintext.encode(), None)
    return base64.b64encode(ct).decode(), base64.b64encode(nonce).decode()


def decrypt(ciphertext_b64: str, nonce_b64: str) -> str:
    """Returns decrypted plaintext string"""
    key = _get_key()
    nonce = base64.b64decode(nonce_b64)
    ct = base64.b64decode(ciphertext_b64)
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ct, None).decode()
