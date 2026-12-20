"""Menu-driven command-line interface.

1) Register doctor 2) Search doctor 3) Submit request 4) Process next request
5) View schedule 6) Cancel booking 7) Reports 8) Update doctor 9) Rate doctor
0) Exit

Owner: Zufan Fekadie
"""

import os
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hakimlink.data_loader import load_doctors, load_requests, load_towns
from hakimlink.matching import MatchingEngine
from hakimlink.models import Doctor, Request
from hakimlink.structures import min_heap
from hakimlink.structures.hash_table import HashTable
from hakimlink.structures.linked_list import DoublyLinkedList
from hakimlink.structures.trie import Trie


MENU_TEXT = """
=== HakimLink CLI ===
1) Register doctor
2) Search doctor
3) Submit request
4) Process next request
5) View schedule
6) Cancel booking
7) Reports
8) Update doctor
9) Rate doctor
0) Exit
"""


def print_menu():
    """Display the main CLI menu."""
    print(MENU_TEXT.strip())


def _format_hour(hour):
    """Format numeric hour (e.g. 14 or 14.5) as HH:MM."""
    whole = int(hour)
    minutes = int(round((hour - whole) * 60))
    return f"{whole:02d}:{minutes:02d}"


def format_log_event(event):
    """Format an activity_log entry into a human-readable line."""
    if isinstance(event, str):
        return event
    if not isinstance(event, dict):
        return str(event)

    kind = event.get("type", "event")
    doctor = event.get("doctor")
    doc_name = getattr(doctor, "name", str(doctor)) if doctor is not None else "Unknown doctor"
    start = event.get("start")
    end = event.get("end")
    slot = (
        f"{_format_hour(start)}–{_format_hour(end)}"
        if start is not None and end is not None
        else "unknown slot"
    )

    if kind == "booking":
        req = event.get("request")
        town = getattr(req, "town", getattr(doctor, "town", "unknown"))
        km = event.get("distance_km")
        km_str = f"{km:g} km" if km is not None else "? km"
        return f"BOOKED {doc_name} {slot} ({town}, {km_str})"
    if kind == "cancellation":
        town = getattr(doctor, "town", "unknown")
        return f"CANCELLED {doc_name} {slot} ({town})"
    return f"{kind.upper()} {doc_name} {slot}"


def build_default_engine(
    doctors_path="data/doctors.json",
    towns_path="data/towns.json",
    requests_path="data/requests.json",
    activity_log=None,
):
    """Load data files and build a MatchingEngine."""
    if activity_log is None:
        activity_log = DoublyLinkedList(capacity=100)

    if hasattr(MatchingEngine, "from_files"):
        return MatchingEngine.from_files(
            doctors_path, towns_path, requests_path, activity_log=activity_log
        )

    load_towns(towns_path)
    raw_doctors = load_doctors(doctors_path)
    raw_requests = load_requests(requests_path)

    doctor_table = HashTable()
    specialty_trie = Trie()
    for license_no in _iter_raw_keys(raw_doctors):
        doc_dict = raw_doctors.get(license_no)
        doc = Doctor(
            license_number=doc_dict["license"],
            name=doc_dict["name"],
            specialty=doc_dict["specialty"],
            town=doc_dict["town"],
            rate=doc_dict["rate"],
            languages=doc_dict.get("languages", []),
            verified=doc_dict.get("verified", True),
            rating=doc_dict.get("rating", 0.0),
        )
        doctor_table.register(doc.license_number, doc)
        specialty_trie.insert(doc.specialty, doc.license_number)

    engine = MatchingEngine(
        request_heap=min_heap.create_heap(),
        specialty_trie=specialty_trie,
        doctor_table=doctor_table,
        activity_log=activity_log,
    )
    for r in raw_requests:
        engine.submit_request(
            Request(
                request_id=r["request_id"],
                requester=r.get("requester", "Clinic"),
                town=r["town"],
                specialty=r["specialty"],
                urgency=r["urgency"],
                start=r["start"],
                end=r["end"],
                arrival_time=r.get("arrival_time", 0),
            )
        )
    return engine


def _iter_raw_keys(hash_table):
    """Yield all keys stored in a HashTable."""
    for head in hash_table._buckets:
        node = head
        while node is not None:
            yield node.key
            node = node.next


def _prompt_non_empty(prompt):
    val = input(prompt).strip()
    if not val:
        raise ValueError("Input cannot be empty.")
    return val


def _prompt_float(prompt):
    raw = input(prompt).strip()
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Expected a number, got {raw!r}.") from exc


def _prompt_int(prompt):
    raw = input(prompt).strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Expected an integer, got {raw!r}.") from exc


def _handle_register(engine):
    license_no = _prompt_non_empty("License number: ")
    name = _prompt_non_empty("Doctor name: ")
    specialty = _prompt_non_empty("Specialty: ")
    town = _prompt_non_empty("Town: ")
    rate = _prompt_float("Hourly rate (ETB): ")
    if rate <= 0:
        raise ValueError("Hourly rate must be greater than 0.")
    verified_raw = input("Verified? (y/n) [y]: ").strip().lower()
    verified = verified_raw in ("", "y", "yes")

    doctor = Doctor(
        license_number=license_no,
        name=name,
        specialty=specialty,
        town=town,
        rate=rate,
        verified=verified,
    )
    if hasattr(engine, "register_doctor"):
        ok = engine.register_doctor(doctor)
        if ok is False:
            raise ValueError(f"Doctor with license {license_no!r} already exists.")
    else:
        if not engine.doctor_table.register(doctor.license_number, doctor):
            raise ValueError(f"Doctor with license {license_no!r} already exists.")
        engine.specialty_trie.insert(doctor.specialty, doctor.license_number)
    print(f"Registered {doctor.name} ({doctor.license_number}).")


def _print_doctor(doc):
    print(
        f"- {doc.name} ({doc.license_number}) | {doc.specialty} | "
        f"{doc.town} | Rating: {doc.rating:.1f} | {doc.rate:g} ETB/hr"
    )


def _handle_search(engine):
    prefix = input("Search license number, or name or specialty prefix: ").strip()
    if hasattr(engine, "find_doctor") and prefix:
        exact = engine.find_doctor(prefix)
        if exact is not None:
            print("License match:")
            _print_doctor(exact)
            return
    if hasattr(engine, "search_doctors"):
        matches = engine.search_doctors(prefix)
    else:
        found = engine.specialty_trie.search_prefix(prefix)
        seen = set()
        matches = []
        for licenses in found.values():
            for lic in licenses:
                if lic not in seen:
                    seen.add(lic)
                    doc = engine.doctor_table.get(lic)
                    if doc is not None:
                        matches.append(doc)
        matches.sort(key=lambda d: d.name)

    if not matches:
        print("No matching doctors found.")
        return
    print(f"{len(matches)} doctor(s) found:")
    for doc in matches:
        _print_doctor(doc)


def _handle_submit(engine):
    req_id = _prompt_non_empty("Request ID: ")
    requester = _prompt_non_empty("Requester (clinic/patient): ")
    town = _prompt_non_empty("Town: ")
    specialty = _prompt_non_empty("Specialty: ")
    urgency = _prompt_int("Urgency (0=Emergency, 1=Urgent, 2=Routine): ")
    start = _prompt_float("Start hour (e.g. 9 or 14.5): ")
    end = _prompt_float("End hour (e.g. 10 or 15.5): ")
    raw_arrival = input("Arrival time (hours) [Enter = now]: ").strip()
    if raw_arrival:
        try:
            arrival = float(raw_arrival)
        except ValueError as exc:
            raise ValueError(f"Expected a number, got {raw_arrival!r}.") from exc
    else:
        arrival = engine.next_arrival_time() if hasattr(engine, "next_arrival_time") else 0

    req = Request(
        request_id=req_id,
        requester=requester,
        town=town,
        specialty=specialty,
        urgency=urgency,
        start=start,
        end=end,
        arrival_time=arrival,
    )
    engine.submit_request(req)
    print(f"Request {req.request_id} queued (urgency={req.urgency}).")


def _handle_process(engine):
    result = engine.process_next_request()
    if result is None:
        print("No pending requests in the queue.")
        return

    if result.matched:
        doc = result.doctor
        slot = f"{_format_hour(result.start)}–{_format_hour(result.end)}"
        print(
            f"BOOKED {doc.name} ({doc.license_number}) in {doc.town} "
            f"({result.distance_km:g} km) | {slot} | {result.fee_etb:g} ETB"
        )
    else:
        print(f"Not matched: {result.reason}")
        if result.alternative_slot is not None and result.suggested_doctor is not None:
            print(
                f"Suggested: {result.suggested_doctor.name} at "
                f"{_format_hour(result.alternative_slot)}"
            )


def _handle_view_schedule(engine):
    license_no = _prompt_non_empty("Doctor license number: ")
    if hasattr(engine, "doctor_schedule"):
        slots = engine.doctor_schedule(license_no)
    else:
        doc = engine.doctor_table.get(license_no)
        if doc is None:
            raise KeyError(f"No doctor found with license {license_no!r}.")
        slots = doc.schedule.in_order()

    if not slots:
        print(f"No bookings for {license_no}.")
    else:
        print(f"Schedule for {license_no}:")
        for start, end in slots:
            print(f"- {_format_hour(start)}–{_format_hour(end)}")
    if hasattr(engine, "next_free_slot"):
        free = engine.next_free_slot(license_no, 8, 1)
        print(f"Next free 1-hour slot from 08:00: {_format_hour(free)}")


def _handle_cancel(engine, activity_log):
    license_no = _prompt_non_empty("Doctor license number: ")
    start = _prompt_float("Booking start hour: ")
    end = _prompt_float("Booking end hour: ")
    if start >= end:
        raise ValueError("Start hour must be less than end hour.")

    if hasattr(engine, "cancel_booking"):
        removed = engine.cancel_booking(license_no, start, end)
        if not removed:
            print(f"No matching booking [{_format_hour(start)}–{_format_hour(end)}) found.")
            return
    else:
        doc = engine.doctor_table.get(license_no)
        if doc is None:
            raise KeyError(f"No doctor found with license {license_no!r}.")
        if not doc.schedule.delete(start, end):
            print(f"No matching booking [{_format_hour(start)}–{_format_hour(end)}) found.")
            return
        if activity_log is not None:
            activity_log.add_head({
                "type": "cancellation",
                "doctor": doc,
                "start": start,
                "end": end,
            })

    print(f"Cancelled booking {_format_hour(start)}–{_format_hour(end)} for {license_no}.")


def _handle_reports(engine, activity_log):
    print("\n--- Pending Requests ---")
    if hasattr(engine, "pending_requests"):
        pending = engine.pending_requests()
    else:
        pending = [item[3] for item in sorted(engine.request_heap)]

    if not pending:
        print("No pending requests.")
    else:
        print(f"Total pending: {len(pending)}")
        for req in pending[:5]:
            print(
                f"- {req.request_id} | {req.specialty} | {req.town} | "
                f"urgency={req.urgency} | {_format_hour(req.start)}–{_format_hour(req.end)}"
            )

    lic = input("\nEnter doctor license to view schedule (or press Enter to skip): ").strip()
    if lic:
        doc = engine.doctor_table.get(lic)
        if doc is None:
            print(f"No doctor found with license {lic!r}.")
        else:
            slots = doc.schedule.in_order()
            if not slots:
                print(f"No bookings for {doc.name}.")
            else:
                for start, end in slots:
                    print(f"- {_format_hour(start)}–{_format_hour(end)}")

    print("\n--- Recent Bookings & Cancellations ---")
    if len(activity_log) == 0:
        print("No booking or cancellation events yet.")
    else:
        for event in activity_log:
            print(f"- {format_log_event(event)}")


def _handle_update(engine):
    license_no = _prompt_non_empty("Doctor license number: ")
    doctor = engine.find_doctor(license_no)
    if doctor is None:
        raise KeyError(f"No doctor found with license {license_no!r}.")
    print("Press Enter to keep the current value.")
    changes = {}
    for field, label in (("name", "Name"), ("specialty", "Specialty"), ("town", "Town")):
        value = input(f"{label} [{getattr(doctor, field)}]: ").strip()
        if value:
            changes[field] = value
    rate = input(f"Hourly rate (ETB) [{doctor.rate:g}]: ").strip()
    if rate:
        try:
            changes["rate"] = float(rate)
        except ValueError as exc:
            raise ValueError(f"Expected a number, got {rate!r}.") from exc
    verified = input(f"Verified (y/n) [{'y' if doctor.verified else 'n'}]: ").strip().lower()
    if verified:
        if verified not in ("y", "yes", "n", "no"):
            raise ValueError("Answer y or n.")
        changes["verified"] = verified in ("y", "yes")
    if not changes:
        print("Nothing changed.")
        return
    engine.update_doctor(license_no, **changes)
    print(f"Updated {doctor.name} ({license_no}): {', '.join(changes)}.")


def _handle_rate(engine):
    license_no = _prompt_non_empty("Doctor license number: ")
    stars = _prompt_int("Stars (1-5): ")
    average = engine.rate_doctor(license_no, stars)
    print(f"Thank you. New average rating: {average:.2f}")


def run_cli(engine=None, activity_log=None):
    """Run the menu loop sharing a single activity_log for bookings and cancellations."""
    if activity_log is None:
        if engine is not None and getattr(engine, "activity_log", None) is not None:
            activity_log = engine.activity_log
        else:
            activity_log = DoublyLinkedList(capacity=100)

    while True:
        print_menu()
        try:
            choice = input("Select an option: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if choice == "0":
            print("Goodbye!")
            break

        if engine is None and choice in ("1", "2", "3", "4", "5", "6", "8", "9"):
            print("Matching engine not connected yet.")
            continue

        try:
            if choice == "1":
                _handle_register(engine)
            elif choice == "2":
                _handle_search(engine)
            elif choice == "3":
                _handle_submit(engine)
            elif choice == "4":
                _handle_process(engine)
            elif choice == "5":
                _handle_view_schedule(engine)
            elif choice == "6":
                _handle_cancel(engine, activity_log)
            elif choice == "7":
                if engine is None:
                    print("\n--- Recent Bookings & Cancellations ---")
                    if len(activity_log) == 0:
                        print("No booking or cancellation events yet.")
                    else:
                        for event in activity_log:
                            print(f"- {format_log_event(event)}")
                else:
                    _handle_reports(engine, activity_log)
            elif choice == "8":
                _handle_update(engine)
            elif choice == "9":
                _handle_rate(engine)
            else:
                print("Invalid choice. Please enter a number from 0 to 9.")
        except (ValueError, KeyError) as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    shared_log = DoublyLinkedList(capacity=100)
    default_engine = build_default_engine(activity_log=shared_log)
    run_cli(engine=default_engine, activity_log=shared_log)
