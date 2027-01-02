"""JSON data loading and input validation for doctors, towns and requests.

Owner: Zufan Fekadie
"""

import json

from hakimlink.structures.graph import load_graph
from hakimlink.structures.hash_table import HashTable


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


def load_doctors(filepath, registry=None):
    """Load, validate, and register doctors into a HashTable (rejecting duplicates)."""
    data = _load_json(filepath)
    if not isinstance(data, list):
        raise ValueError("Doctors JSON must be a list of records")

    if registry is None:
        registry = HashTable()

    for idx, doc in enumerate(data):
        label = f"Doctor[{idx}]"
        if not isinstance(doc, dict):
            raise ValueError(f"{label}: record must be an object")

        license_no = _require_non_empty_str(doc, "license", label)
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

        if not registry.register(license_no, doc):
            raise ValueError(f"{label}: duplicate license number '{license_no}'")

    return registry


def load_towns(filepath, graph_instance=None):
    """Validate towns/roads JSON and load it into the given or default graph."""
    data = _load_json(filepath)
    if not isinstance(data, dict):
        raise ValueError("Towns JSON must be an object with 'towns' and 'roads'")

    towns = data.get("towns")
    roads = data.get("roads")
    if not isinstance(towns, list) or not isinstance(roads, list):
        raise ValueError("Towns JSON must contain 'towns' (list) and 'roads' (list)")

    for idx, town in enumerate(towns):
        if not isinstance(town, str) or not town.strip():
            raise ValueError(f"Town[{idx}]: name must be a non-empty string")

    for idx, road in enumerate(roads):
        label = f"Road[{idx}]"
        if not isinstance(road, dict):
            raise ValueError(f"{label}: road must be an object")
        _require_non_empty_str(road, "from", label)
        _require_non_empty_str(road, "to", label)
        km = road.get("km")
        if not _is_number(km) or km <= 0:
            raise ValueError(f"{label}: 'km' must be > 0")

    if graph_instance is not None:
        return graph_instance.load(filepath)
    return load_graph(filepath)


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
