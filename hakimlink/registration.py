"""Doctor registration review: the admin verifies, the doctor registers.

Doctors join HakimLink only by signing up themselves (web app, see
auth.py). An admin then checks the license with the Ministry of Health and
either approves it, which adds the doctor to the registry as verified so
patients can be matched to them, or rejects it with a reason the doctor can
act on. Admins never type a doctor in themselves. The web app and the CLI
both review sign-ups through these functions, so the rules are the same.
"""

import datetime

from hakimlink.auth import APPROVED, PENDING, REJECTED
from hakimlink.models import Doctor

MIN_REASON, MAX_REASON = 10, 300


def _now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def pending_signups(accounts):
    """Doctor accounts waiting for review, oldest first."""
    found = [a for a in accounts.accounts() if a.doctor_status == PENDING]
    found.sort(key=lambda a: a.application.get("submitted") or "")
    return found


def _pending_or_error(accounts, username):
    account = accounts.get((username or "").strip().lower())
    if account is None or not account.is_doctor:
        raise KeyError(f"No doctor sign-up with username {username!r}")
    if account.doctor_status != PENDING:
        raise ValueError(f"This sign-up is already {account.doctor_status}.")
    return account


def approve(engine, accounts, username, reviewer):
    """Verify a pending doctor: list them in the registry as verified.

    A license already in the registry (e.g. a sample-data doctor) is linked
    to the account and updated with the details the doctor sent.
    KeyError for an unknown sign-up, ValueError if it is not pending.
    """
    account = _pending_or_error(accounts, username)
    app = account.application
    fields = {"name": account.name, "specialty": app["specialty"], "town": account.town,
              "rate": app["rate"], "languages": list(app["languages"])}
    if engine.find_doctor(account.license) is not None:
        engine.update_doctor(account.license, **fields, verified=True)
    else:
        engine.register_doctor(Doctor(license_number=account.license, verified=True, **fields))
    app.update(status=APPROVED, note="", reviewed=_now(), reviewed_by=reviewer)
    accounts.save()
    return account


def clean_reason(raw):
    """The reason shown to a rejected doctor: 10-300 characters, ending with a full stop."""
    reason = " ".join(str(raw or "").split())
    if not MIN_REASON <= len(reason) <= MAX_REASON:
        raise ValueError(f"tell the doctor why, in {MIN_REASON} to {MAX_REASON} characters.")
    return reason if reason[-1] in ".!?" else reason + "."


def reject(accounts, username, reviewer, reason):
    """Turn down a pending sign-up with a reason the doctor will see."""
    account = _pending_or_error(accounts, username)
    account.application.update(status=REJECTED, note=clean_reason(reason),
                               reviewed=_now(), reviewed_by=reviewer)
    accounts.save()
    return account
