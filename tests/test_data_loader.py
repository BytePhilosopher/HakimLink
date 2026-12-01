"""Tests for JSON data loading and input validation.

Owner: Zufan Fekadie
"""

import json
import pytest

from hakimlink.data_loader import load_doctors, load_requests, load_towns


def _write_json(tmp_path, name, content):
    path = tmp_path / name
    path.write_text(json.dumps(content), encoding="utf-8")
    return path


def test_bad_json_rejected(tmp_path):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ValueError):
        load_doctors(bad_file)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_doctors(tmp_path / "missing.json")


def test_load_doctors_valid_and_invalid(tmp_path):
    valid = _write_json(
        tmp_path,
        "doctors.json",
        [
            {
                "license": "ET-101",
                "name": "Dr. Abebe",
                "specialty": "Cardiology",
                "town": "Addis Ababa",
                "rate": 500,
                "rating": 4.5,
            }
        ],
    )
    assert len(load_doctors(valid)) == 1

    # rate <= 0 rejected
    bad_rate = _write_json(
        tmp_path,
        "bad_rate.json",
        [{"license": "ET-1", "name": "Dr. X", "specialty": "GP", "town": "Adama", "rate": 0}],
    )
    with pytest.raises(ValueError):
        load_doctors(bad_rate)

    # missing required field rejected
    missing_field = _write_json(
        tmp_path,
        "missing_field.json",
        [{"license": "ET-1", "name": "", "specialty": "GP", "town": "Adama", "rate": 100}],
    )
    with pytest.raises(ValueError):
        load_doctors(missing_field)


def test_load_requests_valid_and_invalid(tmp_path):
    valid = _write_json(
        tmp_path,
        "requests.json",
        [
            {
                "request_id": "R1",
                "specialty": "Cardiology",
                "town": "Addis Ababa",
                "urgency": 0,
                "start": 10,
                "end": 12,
                "arrival_time": 1,
            }
        ],
    )
    assert len(load_requests(valid)) == 1

    # urgency out of 0..2 rejected
    bad_urgency = _write_json(
        tmp_path,
        "bad_urgency.json",
        [{"request_id": "R2", "specialty": "GP", "town": "Adama", "urgency": 3, "start": 8, "end": 9}],
    )
    with pytest.raises(ValueError):
        load_requests(bad_urgency)

    # start >= end rejected
    bad_interval = _write_json(
        tmp_path,
        "bad_interval.json",
        [{"request_id": "R3", "specialty": "GP", "town": "Adama", "urgency": 1, "start": 10, "end": 10}],
    )
    with pytest.raises(ValueError):
        load_requests(bad_interval)


def test_load_towns_valid_and_invalid(tmp_path):
    valid_adj = _write_json(
        tmp_path,
        "towns_adj.json",
        {"Addis Ababa": {"Adama": 99}, "Adama": {"Addis Ababa": 99}},
    )
    assert "Addis Ababa" in load_towns(valid_adj)

    valid_list = _write_json(
        tmp_path,
        "towns_list.json",
        [{"from": "Addis Ababa", "to": "Adama", "km": 99}],
    )
    assert len(load_towns(valid_list)) == 1

    bad_km = _write_json(
        tmp_path,
        "bad_km.json",
        [{"from": "Addis Ababa", "to": "Adama", "km": -5}],
    )
    with pytest.raises(ValueError):
        load_towns(bad_km)
