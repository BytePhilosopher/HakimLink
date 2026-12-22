"""Admin accounts for the CLI.

Usernames are keys in the project's own HashTable, so a login lookup is
O(1) on average. Passwords are never stored: each account keeps a random
salt and a PBKDF2-SHA256 hash of the password, and a login recomputes the
hash and compares the two in constant time.

Accounts live in data/admins.json. To add an admin or change a password:

    python -m hakimlink.auth USERNAME
"""

import getpass
import hashlib
import hmac
import json
import os
import re
import secrets
import sys

from hakimlink.structures.hash_table import HashTable

DEFAULT_ADMINS_PATH = "data/admins.json"
ITERATIONS = 100_000
USERNAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]{2,29}$")
MIN_PASSWORD_LENGTH = 6


def hash_password(password, salt_hex=None):
    """Return (salt_hex, hash_hex) for a password; a new salt if none is given."""
    if salt_hex is None:
        salt_hex = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), ITERATIONS
    )
    return salt_hex, digest.hex()


def validate_username(username):
    """Return the username, or raise ValueError if it breaks the naming rule."""
    if not USERNAME_PATTERN.match(username or ""):
        raise ValueError(
            "username must be 3-30 characters: a letter first, then letters, digits or _."
        )
    return username


def validate_password(password):
    """Return the password, or raise ValueError if it is too short."""
    if len(password or "") < MIN_PASSWORD_LENGTH:
        raise ValueError(f"password must be at least {MIN_PASSWORD_LENGTH} characters.")
    return password


def make_record(username, password):
    """Build the JSON record stored for one admin account."""
    validate_username(username)
    validate_password(password)
    salt_hex, hash_hex = hash_password(password)
    return {"username": username, "salt": salt_hex, "password_hash": hash_hex}


class AdminStore:
    """Admin accounts keyed by username in a HashTable."""

    def __init__(self, records=()):
        self._table = HashTable()
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("each admin record must be an object")
            username = record.get("username")
            validate_username(username)
            for field in ("salt", "password_hash"):
                if not isinstance(record.get(field), str) or not record[field]:
                    raise ValueError(f"admin {username!r}: missing {field!r}")
            if not self._table.register(username, record):
                raise ValueError(f"duplicate admin username {username!r}")

    @classmethod
    def from_file(cls, path=DEFAULT_ADMINS_PATH):
        """Load accounts from JSON. A missing file means no admin accounts."""
        if not os.path.exists(path):
            return cls()
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError(f"{path} must contain a list of admin records")
        return cls(data)

    def __len__(self):
        return len(self._table)

    def verify(self, username, password):
        """True only if the username exists and the password matches."""
        record = self._table.get(username)
        if record is None:
            # Hash anyway, so an unknown username takes as long as a wrong password.
            hash_password(password or "")
            return False
        _, candidate = hash_password(password or "", record["salt"])
        return hmac.compare_digest(candidate, record["password_hash"])


def save_admin(username, password, path=DEFAULT_ADMINS_PATH):
    """Add an admin, or replace the password of an existing one."""
    record = make_record(username, password)
    records = []
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            records = json.load(f)
    records = [r for r in records if r.get("username") != username]
    records.append(record)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
        f.write("\n")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("Usage: python -m hakimlink.auth USERNAME")
        return 2
    try:
        username = validate_username(argv[0])
        password = validate_password(getpass.getpass("New password: "))
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1
    if getpass.getpass("Repeat password: ") != password:
        print("Error: the passwords do not match.")
        return 1
    save_admin(username, password)
    print(f"Saved admin {username!r} in {DEFAULT_ADMINS_PATH}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
