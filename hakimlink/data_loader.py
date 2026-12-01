"""JSON data loading and input validation for doctors, towns and requests.

Owner: Zufan Fekadie
"""

import json


def _is_number(value):
    """Return True if value is an int or float (excluding bool)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _require_non_empty_str(record, field, label):
    val = record.get(field)
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{label}: '{field}' must be a non-empty string")
    return val.strip()


def _load_json(filepath):
    """Load JSON from filepath, raising ValueError on malformed JSON."""
    with open(filepath, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in {filepath}: {exc}") from exc


def load_doctors(filepath):
    """Load and validate doctor records from a JSON file."""
    data = _load_json(filepath)
    if not isinstance(data, list):
        raise ValueError("Doctors JSON must be a list of records")

    doctors = []
    for idx, doc in enumerate(data):
        label = f"Doctor[{idx}]"
        if not isinstance(doc, dict):
            raise ValueError(f"{label}: record must be an object")

        _require_non_empty_str(doc, "license", label)
        _require_non_empty_str(doc, "name", label)
        _require_non_empty_str(doc, "specialty", label)
        _require_non_empty_str(doc, "town", label)

        rate = doc.get("rate")
        if not _is_number(rate) or rate <= 0:
            raise ValueError(f"{label}: 'rate' must be > 0")

        if "rating" in doc and doc["rating"] is not None:
            rating = doc["rating"]
            if not _is_number(rating) or not (0 <= rating <= 5):
                raise ValueError(f"{label}: 'rating' must be between 0 and 5")

        doctors.append(doc)
    return doctors


def load_towns(filepath):
    """Load and validate town/road data from a JSON file."""
    data = _load_json(filepath)

    if isinstance(data, dict):
        # Supports {"towns": [...], "roads": [...]} or adjacency dict {"TownA": {"TownB": km}}
        if "roads" in data:
            roads = data["roads"]
            if not isinstance(roads, list):
                raise ValueError("Towns JSON: 'roads' must be a list")
            for idx, road in enumerate(roads):
                _validate_road(road, f"Road[{idx}]")
            return data

        for town, neighbors in data.items():
            if not isinstance(town, str) or not town.strip():
                raise ValueError("Towns JSON: town name must be a non-empty string")
            if not isinstance(neighbors, dict):
                raise ValueError(f"Town '{town}': neighbors must be an object")
            for dest, km in neighbors.items():
                if not isinstance(dest, str) or not dest.strip():
                    raise ValueError(f"Town '{town}': destination must be a non-empty string")
                if not _is_number(km) or km <= 0:
                    raise ValueError(f"Road '{town}' -> '{dest}': distance must be > 0")
        return data

    if isinstance(data, list):
        for idx, item in enumerate(data):
            if not isinstance(item, dict):
                raise ValueError(f"Town[{idx}]: record must be an object")
            if "from" in item or "to" in item or "km" in item:
                _validate_road(item, f"Road[{idx}]")
            else:
                _require_non_empty_str(item, "name", f"Town[{idx}]")
        return data

    raise ValueError("Towns JSON must be a list or an object")


def _validate_road(road, label):
    if not isinstance(road, dict):
        raise ValueError(f"{label}: road must be an object")
    _require_non_empty_str(road, "from", label)
    _require_non_empty_str(road, "to", label)
    km = road.get("km")
    if not _is_number(km) or km <= 0:
        raise ValueError(f"{label}: 'km' must be > 0")


def load_requests(filepath):
    """Load and validate patient/clinic request records from a JSON file."""
    data = _load_json(filepath)
    if not isinstance(data, list):
        raise ValueError("Requests JSON must be a list of records")

    requests = []
    for idx, req in enumerate(data):
        label = f"Request[{idx}]"
        if not isinstance(req, dict):
            raise ValueError(f"{label}: record must be an object")

        req_id = req.get("request_id")
        if not (isinstance(req_id, (str, int)) and not isinstance(req_id, bool)) or (
            isinstance(req_id, str) and not req_id.strip()
        ):
            raise ValueError(f"{label}: 'request_id' must be a non-empty string or integer")

        _require_non_empty_str(req, "specialty", label)
        _require_non_empty_str(req, "town", label)

        urgency = req.get("urgency")
        if not isinstance(urgency, int) or isinstance(urgency, bool) or urgency not in (0, 1, 2):
            raise ValueError(f"{label}: 'urgency' must be 0 (Emergency), 1 (Urgent), or 2 (Routine)")

        start = req.get("start")
        end = req.get("end")
        if not _is_number(start) or not _is_number(end) or start < 0 or start >= end:
            raise ValueError(f"{label}: require 0 <= start < end")

        if "arrival_time" in req and req["arrival_time"] is not None:
            if not _is_number(req["arrival_time"]) or req["arrival_time"] < 0:
                raise ValueError(f"{label}: 'arrival_time' must be >= 0")

        requests.append(req)
    return requests
