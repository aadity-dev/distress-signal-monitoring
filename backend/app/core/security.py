import base64
import os
import bcrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from backend.app.core.config import settings


def get_master_key_bytes() -> bytes:
    master_hex = settings.MASTER_KEY_HEX
    try:
        key_bytes = bytes.fromhex(master_hex)
        if len(key_bytes) != 32:
            # Fallback pad/truncate to 32 bytes for demo safety
            key_bytes = key_bytes.ljust(32, b"0")[:32]
        return key_bytes
    except Exception:
        # Default 32-byte key
        return b"\x01" * 32


def generate_data_key() -> bytes:
    """Generate a random 256-bit AES data key for a participant."""
    return os.urandom(32)


def encrypt_data_key(data_key: bytes, master_key: bytes = None) -> str:
    """Encrypt participant data key under master key using AES-GCM."""
    if master_key is None:
        master_key = get_master_key_bytes()
    aesgcm = AESGCM(master_key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, data_key, None)
    return base64.b64encode(nonce + ciphertext).decode("utf-8")


def decrypt_data_key(encrypted_key_b64: str, master_key: bytes = None) -> bytes:
    """Decrypt participant data key with master key."""
    if master_key is None:
        master_key = get_master_key_bytes()
    raw = base64.b64decode(encrypted_key_b64.encode("utf-8"))
    nonce = raw[:12]
    ciphertext = raw[12:]
    aesgcm = AESGCM(master_key)
    return aesgcm.decrypt(nonce, ciphertext, None)


def encrypt_text(plaintext: str, data_key: bytes) -> str:
    """Encrypt message plaintext using participant's data key (AES-256-GCM)."""
    aesgcm = AESGCM(data_key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.b64encode(nonce + ciphertext).decode("utf-8")


def decrypt_text(ciphertext_b64: str, data_key: bytes) -> str:
    """Decrypt message ciphertext using participant's data key."""
    raw = base64.b64decode(ciphertext_b64.encode("utf-8"))
    nonce = raw[:12]
    ciphertext = raw[12:]
    aesgcm = AESGCM(data_key)
    plaintext_bytes = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext_bytes.decode("utf-8")


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def generate_opaque_token() -> str:
    return os.urandom(32).hex()
