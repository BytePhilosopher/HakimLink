"""Messages for account holders: "your request was matched", "no doctor was free", ...

The web app adds a notification whenever something happens to a request
that its owner did not do themselves: the automatic matcher (or an admin)
processed it, or staff cancelled the booking. Notifications are kept per
username, newest first, and saved to a JSON file next to state.json so
they survive a restart. Each account keeps at most MAX_PER_USER of them.
"""

import datetime
import json
import os
import threading

MAX_PER_USER = 50

# Notification kinds (the frontend picks a colour and icon from these).
BOOKED = "booked"            # patient: a doctor was assigned
NOT_MATCHED = "not_matched"  # patient: no doctor was available
CANCELLED = "cancelled"      # patient or doctor: a booking was cancelled
VISITED = "visited"          # patient: the doctor marked the visit as done
ASSIGNED = "assigned"        # doctor: a new visit was booked for them
APPROVED = "approved"        # doctor: registration approved
REJECTED = "rejected"        # doctor: registration rejected or removed


class NotificationStore:
    def __init__(self, path=None):
        self.path = path
        self._by_user = {}          # username -> [notification dict], newest first
        self._next_id = 1
        self._lock = threading.RLock()
        if path and os.path.exists(path):
            self._load()

    # ------------------------------------------------------------- reading

    def for_user(self, username, limit=20):
        with self._lock:
            return [dict(n) for n in self._by_user.get(username, [])[:limit]]

    def unread_count(self, username):
        with self._lock:
            return sum(not n["read"] for n in self._by_user.get(username, []))

    # ------------------------------------------------------------- writing

    def add(self, username, kind, title, message, request_id=None):
        """Store one notification for ``username`` and return it."""
        with self._lock:
            note = {
                "id": self._next_id,
                "kind": kind,
                "title": title,
                "message": message,
                "request_id": None if request_id is None else str(request_id),
                "created": datetime.datetime.now().isoformat(timespec="seconds"),
                "read": False,
            }
            self._next_id += 1
            notes = self._by_user.setdefault(username, [])
            notes.insert(0, note)
            del notes[MAX_PER_USER:]
            self._save()
            return dict(note)

    def mark_read(self, username, ids=None):
        """Mark some (or, with ids=None, all) of a user's notifications read."""
        with self._lock:
            wanted = None if ids is None else {int(i) for i in ids}
            changed = 0
            for note in self._by_user.get(username, []):
                if not note["read"] and (wanted is None or note["id"] in wanted):
                    note["read"] = True
                    changed += 1
            if changed:
                self._save()
            return changed

    def clear(self):
        with self._lock:
            self._by_user = {}
            self._save()

    # ------------------------------------------------------------ the file

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            self._by_user = {user: list(notes) for user, notes in data["users"].items()}
            self._next_id = int(data["next_id"])
        except (OSError, ValueError, KeyError, TypeError):
            # A damaged notifications file only loses old messages, never requests.
            self._by_user, self._next_id = {}, 1

    def _save(self):
        if not self.path:
            return
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        temp = f"{self.path}.tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump({"next_id": self._next_id, "users": self._by_user}, f, indent=1)
        os.replace(temp, self.path)
