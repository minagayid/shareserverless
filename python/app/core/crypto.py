"""RSA key generation and signature verification helpers."""

from __future__ import annotations

import hashlib

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from pydantic import BaseModel


class KeyPair(BaseModel):
    public_key_pem: str
    private_key_pem: str
    fingerprint: str

    @classmethod
    def generate(cls) -> "KeyPair":
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public_key_pem = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")
        private_key_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode("utf-8")
        fingerprint = hashlib.sha256(public_key_pem.encode("utf-8")).hexdigest()[:16]
        return cls(
            public_key_pem=public_key_pem,
            private_key_pem=private_key_pem,
            fingerprint=fingerprint,
        )


async def verify_signature(public_key_pem: str, signature: bytes, message: bytes) -> bool:
    """Return whether an RSA PKCS#1 v1.5 SHA-256 signature is valid."""

    try:
        public_key = serialization.load_pem_public_key(public_key_pem.encode("utf-8"))
        if not isinstance(public_key, rsa.RSAPublicKey):
            return False
        public_key.verify(signature, message, padding.PKCS1v15(), hashes.SHA256())
    except Exception:
        return False
    return True
