from __future__ import annotations
import base64
from config import SECRET_KEY

class SecurityError(Exception):
    pass
def _xor_bytes(data: bytes, key: bytes) -> bytes:
    if not key:
        raise SecurityError('Secret key must not be empty.')
    return bytes((b ^ key[idx % len(key)] for idx, b in enumerate(data)))

def encrypt_password(password: str, secret_key: str | None=None) -> str:
    key = (secret_key or SECRET_KEY).encode('utf-8')
    data = password.encode('utf-8')
    cipher = _xor_bytes(data, key)
    return base64.urlsafe_b64encode(cipher).decode('ascii')

def decrypt_password(ciphertext: str, secret_key: str | None=None) -> str:
    key = (secret_key or SECRET_KEY).encode('utf-8')
    try:
        decoded = base64.urlsafe_b64decode(ciphertext.encode('ascii'))
    except Exception as exc:
        raise SecurityError('Ciphertext is not valid Base64') from exc
    plain = _xor_bytes(decoded, key)
    return plain.decode('utf-8')
