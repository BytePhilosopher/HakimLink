"""Doctor sign-up review (hakimlink/registration.py): admins verify, doctors register."""

import pytest

from hakimlink import registration
from hakimlink.auth import AccountStore
from hakimlink.matching import MatchingEngine
from hakimlink.structures import min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.trie import Trie


def signup(store, username, license_number, submitted):
    return store.create(
        username, "Doctor2026x", "doctor", name="Dr. Hana Girma", town="Adama",
        phone="+251911000444", license=license_number,
        application={"specialty": "Cardiology", "languages": ["Amharic"], "rate": 900,
                     "status": "pending", "note": "", "submitted": submitted,
                     "reviewed": None, "reviewed_by": None})


@pytest.fixture
def setup(town_graph):
    engine = MatchingEngine(min_heap.create_heap(), Trie(), HashTable(),
                            road_graph=town_graph)
    store = AccountStore()
    signup(store, "drlate", "MOH-2020-00002", "2026-12-22T10:00:00")
    signup(store, "drearly", "MOH-2020-00001", "2026-12-21T10:00:00")
    return engine, store


def test_pending_signups_oldest_first(setup):
    _, store = setup
    assert [a.username for a in registration.pending_signups(store)] == ["drearly", "drlate"]


def test_approve_lists_the_doctor_as_verified_once(setup):
    engine, store = setup
    account = registration.approve(engine, store, "DrEarly", "admin")
    doctor = engine.find_doctor("MOH-2020-00001")
    assert doctor.verified and doctor.rate == 900 and doctor.name == "Dr. Hana Girma"
    assert account.application["reviewed_by"] == "admin"
    with pytest.raises(ValueError, match="already approved"):
        registration.approve(engine, store, "drearly", "admin")
    with pytest.raises(KeyError):
        registration.approve(engine, store, "nobody", "admin")


def test_reject_needs_a_reason_and_keeps_the_doctor_out(setup):
    engine, store = setup
    with pytest.raises(ValueError, match="10 to 300"):
        registration.reject(store, "drlate", "admin", "no")
    registration.reject(store, "drlate", "admin", "  License   expired in 2025 ")
    assert store.get("drlate").application["note"] == "License expired in 2025."
    assert engine.find_doctor("MOH-2020-00002") is None
    assert [a.username for a in registration.pending_signups(store)] == ["drearly"]
