# FILE_BUILD: bld-20261228T0825Z-7d9e3a1b | src/crypto_keys.py
import base64
import json
import secrets
import time
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64u_decode(raw: str) -> bytes:
    s = str(raw or "").strip()
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def generate_ed25519_keypair(kid: str = "") -> dict[str, str]:
    priv = Ed25519PrivateKey.generate()
    priv_raw = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_raw = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    clean_kid = str(kid or "").strip() or f"sa-{secrets.token_hex(4)}"
    return {
        "kid": clean_kid,
        "privkey_b64": _b64u_encode(priv_raw),
        "pubkey_b64": _b64u_encode(pub_raw),
    }


def sign_controller_token(
    key_row: dict[str, Any],
    aud_instance_uuid: str,
    *,
    ttl_sec: int = 45,
    jti: str = "",
) -> str:
    kid = str(key_row.get("kid") or "").strip()
    priv_b64 = str(key_row.get("privkey_b64") or "").strip()
    aud = str(aud_instance_uuid or "").strip()
    if not kid or not priv_b64 or not aud:
        raise ValueError("kid, privkey_b64, and aud_instance_uuid are required")
    priv_raw = _b64u_decode(priv_b64)
    priv = Ed25519PrivateKey.from_private_bytes(priv_raw)
    now = int(time.time())
    exp = now + max(15, min(60, int(ttl_sec)))
    hdr_b64 = _b64u_encode(json.dumps({"alg": "EdDSA", "typ": "JWT", "kid": kid}, separators=(",", ":")).encode("utf-8"))
    pay_b64 = _b64u_encode(
        json.dumps(
            {
                "iss": "climate-superadmin",
                "aud": aud,
                "iat": now,
                "exp": exp,
                "jti": str(jti or "").strip() or secrets.token_hex(16),
            },
            separators=(",", ":"),
        ).encode("utf-8")
    )
    sig_b64 = _b64u_encode(priv.sign(f"{hdr_b64}.{pay_b64}".encode("ascii")))
    return f"{hdr_b64}.{pay_b64}.{sig_b64}"
# BUILD_END: bld-20261228T0825Z-7d9e3a1b | src/crypto_keys.py | Ed25519 keypair generation and short-lived controller token signing
