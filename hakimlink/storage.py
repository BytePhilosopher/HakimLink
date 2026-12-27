"""Save and load the whole HakimLink state as JSON.

data/state.json holds everything that changes while the app runs:
doctors (with their bookings and ratings), every submitted request with
its status and match result, the ratings given per booking, and the
activity log. The road network still comes from data/towns.json.

The first start builds the state from the sample files (doctors.json and
requests.json); after that the engine saves itself after every change,
so requests, bookings and doctors survive a restart. ``reset_state``
goes back to the sample data.

Writes go to a temporary file that then replaces state.json, so a crash
mid-save never leaves a half-written file.
"""

import datetime
import json
import os

from hakimlink import data_loader
from hakimlink.matching import BOOKED, VISITED, WAITING, MatchingEngine, MatchResult
from hakimlink.models import Doctor, Request
from hakimlink.structures import graph
from hakimlink.structures import min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.linked_list import DoublyLinkedList
from hakimlink.structures.trie import Trie

DEFAULT_STATE_PATH = "data/state.json"
SAMPLE_DOCTORS = "data/doctors.json"
SAMPLE_TOWNS = "data/towns.json"
SAMPLE_REQUESTS = "data/requests.json"
FORMAT_VERSION = 1


# ------------------------------------------------------------------ save

def _doctor_ref(doctor):
    """Enough of a doctor to show a result even after the doctor is removed."""
    if doctor is None:
        return None
    return {"license": doctor.license_number, "name": doctor.name,
            "specialty": doctor.specialty, "town": doctor.town, "rate": doctor.rate}


def _outcome_record(result):
    if result is None:
        return None
    return {
        "doctor": _doctor_ref(result.doctor),
        "distance_km": result.distance_km,
        "route": result.route,
        "start": result.start,
        "end": result.end,
        "fee_etb": result.fee_etb,
        "alternative_slot": result.alternative_slot,
        "suggested_doctor": _doctor_ref(result.suggested_doctor),
        "reason": result.reason,
    }


def _event_record(event):
    record = {key: event.get(key) for key in ("type", "start", "end", "distance_km")}
    record["doctor"] = _doctor_ref(event.get("doctor"))
    request = event.get("request")
    record["request_id"] = str(request.request_id) if request is not None else None
    return record


def engine_to_dict(engine):
    doctors = []
    for doctor in engine.all_doctors():
        doctors.append({
            "license": doctor.license_number,
            "name": doctor.name,
            "specialty": doctor.specialty,
            "town": doctor.town,
            "rate": doctor.rate,
            "languages": list(doctor.languages),
            "verified": doctor.verified,
            "rating": doctor.rating,
            "rating_count": doctor.rating_count,
            "ratings": list(doctor.ratings),
            "bookings": [[start, end] for start, end in doctor.schedule.in_order()],
        })
    requests = []
    for request, status, outcome in engine.submitted_requests():
        requests.append({
            "request_id": str(request.request_id),
            "requester": request.requester,
            "owner": request.owner,
            "town": request.town,
            "specialty": request.specialty,
            "urgency": request.urgency,
            "start": request.start,
            "end": request.end,
            "arrival_time": request.arrival_time,
            "status": status,
            "outcome": _outcome_record(outcome),
            "rating": engine.rating_for(request.request_id),
        })
    log = engine.activity_log
    return {
        "version": FORMAT_VERSION,
        "saved_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "sequence": engine._sequence,
        "latest_arrival": engine._latest_arrival,
        "doctors": doctors,
        "requests": requests,
        "activity": [_event_record(event) for event in log] if log is not None else [],
        "activity_capacity": log.capacity if log is not None else 100,
    }


def save_engine(engine, path=DEFAULT_STATE_PATH):
    data = engine_to_dict(engine)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp_path, path)


# ------------------------------------------------------------------ load

def _snapshot_doctor(engine, ref):
    """The registered doctor, or a read-only copy if they were removed."""
    if ref is None:
        return None
    doctor = engine.find_doctor(ref["license"])
    if doctor is not None:
        return doctor
    return Doctor(license_number=ref["license"], name=ref["name"], specialty=ref["specialty"],
                  town=ref["town"], rate=ref["rate"])


def _outcome(engine, request, record):
    if record is None:
        return None
    return MatchResult(
        request=request,
        doctor=_snapshot_doctor(engine, record["doctor"]),
        distance_km=record["distance_km"],
        route=record.get("route"),
        start=record["start"],
        end=record["end"],
        fee_etb=record["fee_etb"],
        alternative_slot=record["alternative_slot"],
        suggested_doctor=_snapshot_doctor(engine, record["suggested_doctor"]),
        reason=record["reason"],
    )


def engine_from_dict(data, activity_log=None, road_graph=None):
    """Rebuild an engine; the town graph must already be loaded."""
    if not isinstance(data, dict) or data.get("version") != FORMAT_VERSION:
        raise ValueError("unsupported or damaged state file")
    if activity_log is None:
        activity_log = DoublyLinkedList(capacity=data.get("activity_capacity", 100))
    engine = MatchingEngine(
        min_heap.create_heap(), Trie(), HashTable(), activity_log,
        road_graph=road_graph,
    )

    for record in data["doctors"]:
        doctor = Doctor(
            license_number=record["license"], name=record["name"],
            specialty=record["specialty"], town=record["town"], rate=record["rate"],
            languages=list(record.get("languages") or []),
            verified=bool(record.get("verified")),
            rating=record.get("rating") or 0.0,
            rating_count=record.get("rating_count", 0),
            ratings=list(record.get("ratings") or []),
        )
        for start, end in record.get("bookings", []):
            doctor.schedule.insert(start, end)
        if not engine.register_doctor(doctor):
            raise ValueError(f"duplicate doctor {record['license']!r} in state file")

    for record in data["requests"]:
        request = Request(
            request_id=record["request_id"], requester=record["requester"],
            town=record["town"], specialty=record["specialty"], urgency=record["urgency"],
            start=record["start"], end=record["end"],
            arrival_time=record["arrival_time"], owner=record.get("owner"),
        )
        if record["status"] == WAITING:
            engine.submit_request(request)
        else:
            outcome = _outcome(engine, request, record.get("outcome"))
            if record["status"] in (BOOKED, VISITED) and (outcome is None or outcome.doctor is None):
                raise ValueError(f"{record['status']} request {request.request_id} has no doctor")
            engine.restore_request(request, record["status"], outcome, record.get("rating"))

    engine._sequence = data.get("sequence", engine._sequence)
    engine._latest_arrival = data.get("latest_arrival", engine._latest_arrival)

    for record in reversed(data.get("activity", [])):      # saved newest first
        event = {key: record.get(key) for key in ("type", "start", "end", "distance_km")}
        event["doctor"] = _snapshot_doctor(engine, record.get("doctor"))
        if record.get("request_id"):
            try:
                event["request"] = engine.request_info(record["request_id"])[0]
            except KeyError:
                pass
        activity_log.add_head(event)
    return engine


def load_engine(path=DEFAULT_STATE_PATH, towns_path=SAMPLE_TOWNS, activity_log=None):
    road_graph = graph.Graph()
    data_loader.load_towns(towns_path, graph_instance=road_graph)
    with open(path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path} is not valid JSON: {exc}") from exc
    try:
        return engine_from_dict(data, activity_log, road_graph)
    except (KeyError, TypeError) as exc:
        raise ValueError(f"{path} is damaged: missing or wrong field {exc}") from exc


# ------------------------------------------------------------ app entry

def open_engine(state_path=DEFAULT_STATE_PATH, doctors_path=SAMPLE_DOCTORS,
                towns_path=SAMPLE_TOWNS, requests_path=SAMPLE_REQUESTS, activity_log=None):
    """Load the saved state, or start from the sample data; autosave from then on."""
    if os.path.exists(state_path):
        engine = load_engine(state_path, towns_path, activity_log)
    else:
        if activity_log is None:
            activity_log = DoublyLinkedList(capacity=100)
        engine = MatchingEngine.from_files(doctors_path, towns_path, requests_path,
                                           activity_log=activity_log)
    engine.autosave_path = state_path
    save_engine(engine, state_path)
    return engine


def reset_state(state_path=DEFAULT_STATE_PATH, **paths):
    """Forget every change and start again from the sample data."""
    if os.path.exists(state_path):
        os.remove(state_path)
    return open_engine(state_path, **paths)
