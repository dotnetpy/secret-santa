"""Print fresh values for JWT_SECRET and PASSWORD_KEY.

Usage:
    uv run python scripts/generate_secrets.py
"""

import secrets

from cryptography.fernet import Fernet

print(f"JWT_SECRET={secrets.token_urlsafe(48)}")
print(f"PASSWORD_KEY={Fernet.generate_key().decode()}")
