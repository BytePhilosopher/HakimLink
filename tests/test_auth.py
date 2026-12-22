"""Account store: sign-up, login, roles, password changes and saving."""

import json

import pytest

from hakimlink.auth import AccountStore, hash_password


def _store(path=None):
    store = AccountStore(path=path)
    store.create("abebe", "Tadesse2026", "patient", name="Abebe Kebede",
                 town="Adama", phone="+251911223344")
    return store


def test_authenticate_accepts_only_the_right_pair():
    store = _store()
    assert store.authenticate("abebe", "Tadesse2026").name == "Abebe Kebede"
    assert store.authenticate("ABEBE ", "Tadesse2026") is not None    # username case-insensitive
    assert store.authenticate("abebe", "tadesse2026") is None         # password case-sensitive
    assert store.authenticate("nobody", "Tadesse2026") is None
    assert store.authenticate("abebe", "") is None


def test_create_rejects_taken_username_weak_password_and_bad_role():
    store = _store()
    with pytest.raises(ValueError, match="already taken"):
        store.create("Abebe", "Another2026", "patient", name="X Y")
    with pytest.raises(ValueError, match="digit"):
        store.create("selam", "onlyletters", "patient", name="Selam")
    with pytest.raises(ValueError, match="username"):
        store.create("selam", "selam2026x", "patient", name="Selam")
    with pytest.raises(ValueError):
        store.create("selam", "Strong2026", "doctor", name="Selam")
    assert len(store) == 1


def test_role_labels():
    store = _store()
    account = store.create("hawassa_hc", "Clinic2026", "health_center", name="Hawassa HC")
    assert account.role_label == "Health Center"
    assert not account.is_admin


def test_password_is_never_stored_in_plain_text(tmp_path):
    path = tmp_path / "users.json"
    _store(path)
    text = path.read_text()
    assert "Tadesse2026" not in text
    assert json.loads(text)[0]["role"] == "patient"


def test_same_salt_gives_same_hash():
    salt, digest = hash_password("pw123456")
    assert hash_password("pw123456", salt) == (salt, digest)


def test_change_password(tmp_path):
    path = tmp_path / "users.json"
    store = _store(path)
    with pytest.raises(ValueError, match="current password"):
        store.change_password("abebe", "wrong", "NewPass2027")
    with pytest.raises(ValueError, match="different"):
        store.change_password("abebe", "Tadesse2026", "Tadesse2026")
    store.change_password("abebe", "Tadesse2026", "NewPass2027")
    reloaded = AccountStore.from_file(path)
    assert reloaded.authenticate("abebe", "NewPass2027") is not None
    assert reloaded.authenticate("abebe", "Tadesse2026") is None


def test_accounts_survive_a_restart(tmp_path):
    path = tmp_path / "users.json"
    _store(path)
    reloaded = AccountStore.from_file(path)
    account = reloaded.get("abebe")
    assert (account.town, account.phone, account.role) == ("Adama", "+251911223344", "patient")


def test_broken_or_duplicate_records_are_rejected():
    record = {"username": "abebe", "role": "patient", "name": "A", "salt": "00",
              "password_hash": "11"}
    with pytest.raises(ValueError, match="duplicate"):
        AccountStore([record, record])
    with pytest.raises(ValueError, match="role"):
        AccountStore([{**record, "role": "doctor"}])
    with pytest.raises(ValueError, match="salt"):
        AccountStore([{**record, "salt": ""}])


def test_missing_file_means_no_accounts(tmp_path):
    assert len(AccountStore.from_file(tmp_path / "none.json")) == 0


def test_shipped_users_file_has_an_admin():
    store = AccountStore.from_file("data/users.json")
    assert any(account.is_admin for account in store.accounts())
