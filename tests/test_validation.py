"""Input parsers used by the CLI and the account store."""

import pytest

from hakimlink import validation as v


@pytest.mark.parametrize("raw, expected", [
    ("9", 9.0), ("09:00", 9.0), ("14:30", 14.5), ("2pm", 14.0), ("2:30 PM", 14.5),
    ("12am", 0.0), ("12pm", 12.0), ("11:45am", 11.75), ("0", 0.0), ("23:45", 23.75),
    ("14.30", 14.5),
])
def test_parse_time_accepts(raw, expected):
    assert v.parse_time(raw) == expected


@pytest.mark.parametrize("raw", [
    "", "abc", "-1", "24", "25", "14:10", "14:60", "1:5", "13pm", "0am", "9 o'clock", "100",
])
def test_parse_time_rejects(raw):
    with pytest.raises(ValueError):
        v.parse_time(raw)


def test_midnight_only_as_end_time():
    assert v.parse_time("24:00", allow_midnight_end=True) == 24.0
    with pytest.raises(ValueError):
        v.parse_time("24:30", allow_midnight_end=True)


@pytest.mark.parametrize("start, end", [(9, 9), (9, 8), (9, 9.25), (6, 18.5)])
def test_check_duration_rejects(start, end):
    with pytest.raises(ValueError):
        v.check_duration(start, end)


def test_check_duration_accepts_half_hour_to_twelve_hours():
    assert v.check_duration(9, 9.5) == 9.5
    assert v.check_duration(6, 18) == 18


@pytest.mark.parametrize("raw, expected", [
    ("0911223344", "+251911223344"), ("+251 911 22 33 44", "+251911223344"),
    ("251711223344", "+251711223344"), ("091-122-3344", "+251911223344"),
])
def test_parse_phone_accepts(raw, expected):
    assert v.parse_phone(raw) == expected


@pytest.mark.parametrize("raw", ["", "12345", "0811223344", "091122334", "09112233445",
                                 "+1911223344", "09112233ab"])
def test_parse_phone_rejects(raw):
    with pytest.raises(ValueError):
        v.parse_phone(raw)


def test_username_is_lowercased_and_reserved_names_blocked_at_signup():
    assert v.parse_username("  Abebe_K1 ") == "abebe_k1"
    assert v.parse_username("admin") == "admin"
    with pytest.raises(ValueError):
        v.parse_username("admin", for_signup=True)
    for bad in ("ab", "1abc", "ab cd", "abc-d", "a" * 21):
        with pytest.raises(ValueError):
            v.parse_username(bad)


def test_password_problems_lists_every_broken_rule():
    assert v.password_problems("Tadesse2026", "abebe") == []
    problems = v.password_problems("abc", "abebe")
    assert "use 8 to 64 characters" in problems
    assert "include at least one digit" in problems
    assert v.password_problems("abebe12345", "abebe") == ["do not include your username"]
    assert v.password_problems("password123") == ["this password is too common"]
    assert "do not use spaces" in v.password_problems("my pass 123")
    assert "include at least one letter" in v.password_problems("12345678901")


def test_password_is_case_sensitive_but_username_check_is_not():
    assert v.password_problems("ABEBE2026x", "abebe") == ["do not include your username"]


def test_names_are_title_cased_and_checked():
    assert v.parse_person_name("  abebe   kebede-tola ") == "Abebe Kebede-Tola"
    assert v.parse_doctor_name("dr. selam tesfaye") == "Dr. Selam Tesfaye"
    assert v.parse_doctor_name("doctor selam") == "Dr. Selam"
    assert v.parse_doctor_name("selam") == "Dr. Selam"
    assert v.parse_organization_name("hawassa clinic 2") == "Hawassa Clinic 2"
    for bad in ("a", "abebe 2", "ab@cd", "ab..cd", "--"):
        with pytest.raises(ValueError):
            v.parse_person_name(bad)


@pytest.mark.parametrize("raw", ["MOH-1", "MOH-19-04517", "MOH-1949-00001", "MOH-2999-00001",
                                 "ABC-2019-04517", "MOH-2019-0451", "MOH-2019-00000"])
def test_parse_license_rejects(raw):
    with pytest.raises(ValueError):
        v.parse_license(raw)


def test_parse_license_uppercases():
    assert v.parse_license(" moh-2019-04517 ") == "MOH-2019-04517"


@pytest.mark.parametrize("raw, expected", [("600", 600), ("1,500", 1500), ("900 etb", 900)])
def test_parse_rate_accepts(raw, expected):
    assert v.parse_rate(raw) == expected


@pytest.mark.parametrize("raw", ["0", "-5", "99", "10001", "600.5", "abc", "nan", "1e3"])
def test_parse_rate_rejects(raw):
    with pytest.raises(ValueError):
        v.parse_rate(raw)


def test_parse_specialty_title_cases():
    assert v.parse_specialty_name("internal  medicine") == "Internal Medicine"
    for bad in ("ab", "neuro1ogy", "x" * 41):
        with pytest.raises(ValueError):
            v.parse_specialty_name(bad)


@pytest.mark.parametrize("raw", ["0", "6", "4.5", "five", "-1", ""])
def test_parse_stars_rejects(raw):
    with pytest.raises(ValueError):
        v.parse_stars(raw)


def test_parse_yes_no():
    assert v.parse_yes_no("YES") is True
    assert v.parse_yes_no("n") is False
    with pytest.raises(ValueError):
        v.parse_yes_no("maybe")


TOWNS = ["Addis Ababa", "Adama", "Adigrat", "Bishoftu"]


def test_pick_by_number_name_or_unique_prefix():
    assert v.pick("2", TOWNS, "town") == "Adama"
    assert v.pick("ADDIS ABABA", TOWNS, "town") == "Addis Ababa"
    assert v.pick("bish", TOWNS, "town") == "Bishoftu"


@pytest.mark.parametrize("raw, message", [
    ("0", "from 1 to 4"), ("5", "from 1 to 4"), ("ad", "not a town"),
    ("paris", "not a town"),
])
def test_pick_rejects(raw, message):
    with pytest.raises(ValueError, match=message):
        v.pick(raw, TOWNS, "town")


def test_pick_ambiguous_prefix_asks_for_more_letters():
    assert v.pick("adi", TOWNS, "town") == "Adigrat"
    with pytest.raises(ValueError, match="Adama, Adamitulu"):
        v.pick("adam", ["Adama", "Adamitulu"], "town")


def test_pick_many_dedupes_and_rejects_empty_items():
    assert v.pick_many("1, bish, 1", TOWNS, "town") == ["Addis Ababa", "Bishoftu"]
    with pytest.raises(ValueError):
        v.pick_many("1,,2", TOWNS, "town")


def test_search_text():
    assert v.parse_search_text("  ABE  ") == "abe"
    for bad in ("a", "<script>", "x" * 61):
        with pytest.raises(ValueError):
            v.parse_search_text(bad)
