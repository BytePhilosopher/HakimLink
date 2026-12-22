"""User accounts: sign-up, login, roles and password changes.

Accounts are kept in the project's own HashTable, keyed by username, so a
login lookup is O(1) on average. Passwords are never stored: each account
keeps a random salt and a PBKDF2-SHA256 hash, and a login recomputes the
hash and compares the two in constant time.

Roles: patient, clinic and health_center accounts are created by sign-up
(CLI or web). Doctor accounts sign up on the web: they carry a license
number and an ``application`` (specialty, languages, rate, review status)
that an admin approves after checking the license; only then is the doctor
added to the registry and offered to patients. Admin accounts are created
only from the command line:

    python -m hakimlink.auth create-admin USERNAME

Accounts are saved to data/users.json.
"""

import datetime
import getpass
import hashlib
import hmac
import json
import os
import secrets
import sys
from dataclasses import asdict, dataclass
from typing import Optional

from hakimlink.structures.hash_table import HashTable
from hakimlink.validation import check_password, parse_username

DEFAULT_USERS_PATH = "data/users.json"
ITERATIONS = 100_000

ROLE_LABELS = {
    "patient": "Patient",
    "clinic": "Clinic",
    "health_center": "Health Center",
    "doctor": "Doctor",
    "admin": "Admin",
}
SIGNUP_ROLES = ("patient", "clinic", "health_center")   # the general sign-up form

# A doctor's application, as stored in Account.application["status"].
PENDING = "pending"        # waiting for an admin to check the license
APPROVED = "approved"      # in the registry; can be matched to patients
REJECTED = "rejected"      # the admin gave a reason; the doctor can correct and resend
REMOVED = "removed"        # was approved, then taken out of the registry


def hash_password(password, salt_hex=None):
    """Return (salt_hex, hash_hex) for a password; a new salt if none is given."""
    if salt_hex is None:
        salt_hex = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), ITERATIONS
    )
    return salt_hex, digest.hex()


@dataclass
class Account:
    username: str
    role: str
    name: str
    town: str = ""
    phone: str = ""
    salt: str = ""
    password_hash: str = ""
    created: str = ""
    license: str = ""                  # doctors only
    application: Optional[dict] = None  # doctors only: see PENDING / APPROVED / ...

    @property
    def role_label(self):
        return ROLE_LABELS[self.role]

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def is_doctor(self):
        return self.role == "doctor"

    @property
    def doctor_status(self):
        return (self.application or {}).get("status") if self.is_doctor else None


class AccountStore:
    """Accounts keyed by username in a HashTable; saved to ``path`` if given."""

    def __init__(self, accounts=(), path=None):
        self.path = path
        self._table = HashTable()
        for record in accounts:
            account = record if isinstance(record, Account) else self._from_record(record)
            if not self._table.register(account.username, account):
                raise ValueError(f"duplicate username {account.username!r}")

    @staticmethod
    def _from_record(record):
        if not isinstance(record, dict):
            raise ValueError("each account record must be an object")
        username = parse_username(str(record.get("username", "")))
        if record.get("role") not in ROLE_LABELS:
            raise ValueError(f"account {username!r}: unknown role {record.get('role')!r}")
        for field in ("name", "salt", "password_hash"):
            if not isinstance(record.get(field), str) or not record[field]:
                raise ValueError(f"account {username!r}: missing {field!r}")
        known = Account.__dataclass_fields__
        return Account(**{k: v for k, v in record.items() if k in known})

    @classmethod
    def from_file(cls, path=DEFAULT_USERS_PATH):
        """Load accounts from JSON. A missing file means no accounts yet."""
        if not os.path.exists(path):
            return cls(path=path)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError(f"{path} must contain a list of accounts")
        return cls(data, path=path)

    def save(self):
        if self.path is None:
            return
        records = [asdict(account) for account in self.accounts()]
        tmp_path = f"{self.path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)
            f.write("\n")
        os.replace(tmp_path, self.path)   # never leave a half-written file

    def __len__(self):
        return len(self._table)

    def accounts(self):
        """Every account, sorted by role then username."""
        found = [account for _, account in self._table.items()]
        found.sort(key=lambda a: (list(ROLE_LABELS).index(a.role), a.username))
        return found

    def get(self, username):
        return self._table.get(username)

    def exists(self, username):
        return self._table.contains(username)

    def by_license(self, license_number):
        """The doctor account holding a license number, or None: O(A)."""
        for _, account in self._table.items():
            if account.is_doctor and account.license == license_number:
                return account
        return None

    def create(self, username, password, role, name, town="", phone="",
               license="", application=None):
        """Validate and add a new account, save, and return it."""
        username = parse_username(username)
        if role not in ROLE_LABELS:
            raise ValueError(f"unknown role {role!r}")
        if self.exists(username):
            raise ValueError(f"the username {username!r} is already taken.")
        check_password(password, username)
        salt, digest = hash_password(password)
        account = Account(
            username=username, role=role, name=name, town=town, phone=phone,
            salt=salt, password_hash=digest,
            created=datetime.date.today().isoformat(),
            license=license, application=application,
        )
        self._table.register(username, account)
        self.save()
        return account

    def authenticate(self, username, password):
        """The account if the username and password match, else None."""
        account = self._table.get((username or "").strip().lower())
        if account is None:
            # Hash anyway, so an unknown username takes as long as a wrong password.
            hash_password(password or "")
            return None
        _, candidate = hash_password(password or "", account.salt)
        if hmac.compare_digest(candidate, account.password_hash):
            return account
        return None

    def change_password(self, username, current_password, new_password):
        account = self.authenticate(username, current_password)
        if account is None:
            raise ValueError("the current password is wrong.")
        if new_password == current_password:
            raise ValueError("the new password must be different from the current one.")
        check_password(new_password, account.username)
        account.salt, account.password_hash = hash_password(new_password)
        self.save()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0] != "create-admin":
        print("Usage: python -m hakimlink.auth create-admin USERNAME")
        return 2
    store = AccountStore.from_file(DEFAULT_USERS_PATH)
    try:
        username = parse_username(argv[1])
        password = getpass.getpass("New admin password: ")
        if getpass.getpass("Repeat password: ") != password:
            raise ValueError("the passwords do not match.")
        if store.exists(username):
            account = store.get(username)
            if not account.is_admin:
                raise ValueError(f"{username!r} is a {account.role_label} account, not an admin.")
            check_password(password, username)
            account.salt, account.password_hash = hash_password(password)
            store.save()
            print(f"Password changed for admin {username!r}.")
        else:
            store.create(username, password, "admin", name="Administrator")
            print(f"Created admin {username!r} in {DEFAULT_USERS_PATH}.")
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
