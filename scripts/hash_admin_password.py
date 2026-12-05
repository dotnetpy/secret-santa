"""Print a bcrypt hash for the admin password, to paste into ADMIN_PASSWORD_HASH.

Usage:
    uv run python scripts/hash_admin_password.py
"""

from getpass import getpass

import bcrypt


def main() -> None:
    password = getpass("Admin password: ")
    if password != getpass("Repeat: "):
        raise SystemExit("Passwords do not match")
    print(bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode())


if __name__ == "__main__":
    main()
