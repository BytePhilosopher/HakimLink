"""Admin account storage and password checks."""

import json

import pytest

from hakimlink.auth import AdminStore, hash_password, make_record, save_admin


def test_verify_accepts_only_the_right_pair():
    store = AdminStore([make_record("admin", "secret123")])
    assert store.verify("admin", "secret123") is True
    assert store.verify("admin", "secret124") is False
    assert store.verify("Admin", "secret123") is False
    assert store.verify("nobody", "secret123") is False
    assert store.verify("admin", "") is False


def test_password_is_never_stored_in_plain_text():
    record = make_record("admin", "secret123")
    assert "secret123" not in json.dumps(record)
    assert make_record("admin", "secret123")["password_hash"] != record["password_hash"]


def test_same_salt_gives_same_hash():
    salt, digest = hash_password("pw1234")
    assert hash_password("pw1234", salt) == (salt, digest)


@pytest.mark.parametrize("username, password", [
    ("ab", "secret123"), ("1admin", "secret123"), ("ad min", "secret123"), ("admin", "short"),
])
def test_make_record_rejects_bad_username_or_password(username, password):
    with pytest.raises(ValueError):
        make_record(username, password)


def test_duplicate_or_broken_records_are_rejected():
    record = make_record("admin", "secret123")
    with pytest.raises(ValueError):
        AdminStore([record, record])
    with pytest.raises(ValueError):
        AdminStore([{"username": "admin"}])


def test_save_admin_adds_and_replaces(tmp_path):
    path = tmp_path / "admins.json"
    save_admin("admin", "first123", path)
    save_admin("clerk", "other123", path)
    save_admin("admin", "second123", path)
    store = AdminStore.from_file(path)
    assert len(store) == 2
    assert store.verify("admin", "second123")
    assert not store.verify("admin", "first123")


def test_missing_file_means_no_admins(tmp_path):
    assert len(AdminStore.from_file(tmp_path / "none.json")) == 0


def test_shipped_admin_file_loads():
    assert len(AdminStore.from_file("data/admins.json")) >= 1
