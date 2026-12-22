"""Menu-driven command-line interface with user and admin roles.

The CLI opens on a login screen:

    1) Continue as user   - search doctors, submit a request, view a
                            schedule, rate a doctor
    2) Log in as admin    - username and password, then register, remove
                            and update doctors, process the request queue,
                            cancel bookings and view reports
    0) Exit

Every prompt validates its input. A bad answer prints the reason and asks
again; typing "cancel" at any prompt abandons the current action.

Owner: Zufan Fekadie
"""

import datetime
import getpass
import math
import os
import re
import sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hakimlink.auth import DEFAULT_ADMINS_PATH, AdminStore
from hakimlink.matching import MatchingEngine
from hakimlink.models import Doctor, Request
from hakimlink.structures import graph as town_graph
from hakimlink.structures.linked_list import DoublyLinkedList


MAX_LOGIN_ATTEMPTS = 3
CANCEL_WORD = "cancel"
URGENCY_LABELS = {0: "Emergency", 1: "Urgent", 2: "Routine"}
REQUESTER_TYPES = ("Patient", "Clinic", "Health Center")
MAX_RATE_ETB = 100_000

LOGIN_MENU = """
=== HakimLink ===
1) Continue as user
2) Log in as admin
0) Exit
"""

USER_MENU = """
=== HakimLink: User ===
1) Search doctors
2) Submit a request
3) View a doctor's schedule
4) Rate a doctor
0) Log out
"""

ADMIN_MENU = """
=== HakimLink: Admin ===
1) Register doctor
2) Remove doctor
3) Update doctor
4) Search doctors
5) Process next request
6) View a doctor's schedule
7) Cancel a booking
8) Reports
0) Log out
"""


class ActionCancelled(Exception):
    """The person typed 'cancel': drop the current action and show the menu."""


# ------------------------------------------------------------- formatting

def _format_hour(hour):
    """Format numeric hour (e.g. 14 or 14.5) as HH:MM."""
    whole = int(hour)
    minutes = int(round((hour - whole) * 60))
    if minutes == 60:
        whole, minutes = whole + 1, 0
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
    if kind == "removal":
        return f"REMOVED {doc_name} ({getattr(doctor, 'license_number', '?')})"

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


def _print_doctor(doc):
    status = "verified" if doc.verified else "not verified"
    print(
        f"- {doc.name} ({doc.license_number}) | {doc.specialty} | "
        f"{doc.town} | Rating: {doc.rating:.1f} | {doc.rate:g} ETB/hr | {status}"
    )


# ------------------------------------------------------------ engine setup

def build_default_engine(
    doctors_path="data/doctors.json",
    towns_path="data/towns.json",
    requests_path="data/requests.json",
    activity_log=None,
):
    """Load data files and build a MatchingEngine."""
    if activity_log is None:
        activity_log = DoublyLinkedList(capacity=100)
    return MatchingEngine.from_files(
        doctors_path, towns_path, requests_path, activity_log=activity_log
    )


def _iter_raw_keys(hash_table):
    """Yield all keys stored in a HashTable."""
    for head in hash_table._buckets:
        node = head
        while node is not None:
            yield node.key
            node = node.next


def _known_towns():
    """Towns in the loaded road network, in file order."""
    return list(town_graph.towns)


def _known_specialties(engine):
    """lowercase specialty -> spelling used by registered doctors."""
    specialties = {}
    for license_number in _iter_raw_keys(engine.doctor_table):
        doctor = engine.doctor_table.get(license_number)
        specialties.setdefault(doctor.specialty.lower(), doctor.specialty)
    return specialties


# ---------------------------------------------------------------- parsers
#
# Each parser turns raw text into a value or raises ValueError with a
# message that tells the person what a valid answer looks like.

LICENSE_PATTERN = re.compile(r"^MOH-(\d{4})-(\d{5})$")
NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z .'-]*$")
SPECIALTY_PATTERN = re.compile(r"^[A-Za-z][A-Za-z &/-]*$")
LANGUAGE_PATTERN = re.compile(r"^[A-Za-z][A-Za-z '-]*$")
HOUR_PATTERN = re.compile(r"^(\d{1,2})(?::(\d{2})|\.(\d+))?$")
SEARCH_PATTERN = re.compile(r"^[A-Za-z0-9 .'&/-]+$")


def _collapse_spaces(text):
    return " ".join(text.split())


def parse_new_license(raw):
    """A license for a new doctor: MOH-YYYY-NNNNN, e.g. MOH-2019-04517."""
    license_number = raw.strip().upper()
    match = LICENSE_PATTERN.match(license_number)
    if not match:
        raise ValueError("a license number looks like MOH-2019-04517 (MOH-year-5 digits).")
    year = int(match.group(1))
    this_year = datetime.date.today().year
    if not 1950 <= year <= this_year:
        raise ValueError(f"the license year must be between 1950 and {this_year}.")
    return license_number


def parse_doctor_name(raw):
    """2-60 characters: letters, spaces, dots, apostrophes and hyphens."""
    name = _collapse_spaces(raw)
    if not 2 <= len(name) <= 60:
        raise ValueError("a name must be 2 to 60 characters long.")
    if not NAME_PATTERN.match(name):
        raise ValueError("a name may contain only letters, spaces, dots, ' and -.")
    if sum(ch.isalpha() for ch in name) < 2:
        raise ValueError("a name must contain at least 2 letters.")
    return name


def parse_specialty_name(raw):
    """3-40 characters: letters, spaces, &, / and -."""
    specialty = _collapse_spaces(raw)
    if not 3 <= len(specialty) <= 40:
        raise ValueError("a specialty must be 3 to 40 characters long.")
    if not SPECIALTY_PATTERN.match(specialty):
        raise ValueError("a specialty may contain only letters, spaces, &, / and -.")
    # Capitalise each word but keep acronyms such as ENT as typed.
    return " ".join(word[0].upper() + word[1:] for word in specialty.split())


def parse_rate(raw):
    """Hourly rate in ETB: a number above 0 and at most MAX_RATE_ETB."""
    try:
        rate = float(raw)
    except ValueError:
        raise ValueError(f"the rate must be a number, e.g. 600 (got {raw!r}).") from None
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("the rate must be greater than 0.")
    if rate > MAX_RATE_ETB:
        raise ValueError(f"the rate must be at most {MAX_RATE_ETB:,} ETB per hour.")
    return int(rate) if rate.is_integer() else rate


def parse_yes_no(raw):
    answer = raw.strip().lower()
    if answer in ("y", "yes"):
        return True
    if answer in ("n", "no"):
        return False
    raise ValueError("answer y or n.")


def parse_languages(raw):
    """Comma-separated language names, e.g. 'Amharic, English'."""
    languages = []
    for part in raw.split(","):
        language = _collapse_spaces(part)
        if not language:
            raise ValueError("separate languages with single commas, e.g. Amharic, English.")
        if not 2 <= len(language) <= 30 or not LANGUAGE_PATTERN.match(language):
            raise ValueError(f"{language!r} is not a valid language name (letters only).")
        language = language[0].upper() + language[1:]
        if language.lower() not in (l.lower() for l in languages):
            languages.append(language)
    return languages


def parse_hour(raw, *, allow_24=False):
    """A time of day as hours: 14, 14.5 or 14:30."""
    text = raw.strip()
    match = HOUR_PATTERN.match(text)
    if not match:
        raise ValueError(f"type a time like 14, 14.5 or 14:30 (got {raw!r}).")
    hours = int(match.group(1))
    if match.group(2) is not None:
        minutes = int(match.group(2))
        if minutes > 59:
            raise ValueError("minutes must be from 00 to 59.")
        value = hours + minutes / 60
    elif match.group(3) is not None:
        value = float(text)
    else:
        value = float(hours)
    limit = 24 if allow_24 else 23.99
    if value > limit:
        raise ValueError("the time must be between 00:00 and 24:00." if allow_24
                         else "the start time must be between 00:00 and 23:59.")
    return value


def parse_stars(raw):
    text = raw.strip()
    if not text.isdigit() or not 1 <= int(text) <= 5:
        raise ValueError("give a whole number of stars from 1 to 5.")
    return int(text)


def parse_search_text(raw):
    text = _collapse_spaces(raw)
    if not text:
        raise ValueError("type at least one character.")
    if len(text) > 60:
        raise ValueError("a search must be at most 60 characters.")
    if not SEARCH_PATTERN.match(text):
        raise ValueError("search with letters, digits, spaces, dots or hyphens only.")
    return text


def _choice_parser(options):
    """Accept one of the given menu keys."""
    def parse(raw):
        choice = raw.strip()
        if choice not in options:
            raise ValueError(f"choose one of: {', '.join(options)}.")
        return choice
    return parse


def _town_parser():
    def parse(raw):
        towns = _known_towns()
        wanted = _collapse_spaces(raw).lower()
        for town in towns:
            if town.lower() == wanted:
                return town
        raise ValueError(f"unknown town {raw.strip()!r}. Towns: {', '.join(towns)}.")
    return parse


def _request_specialty_parser(engine):
    """A specialty at least one registered doctor offers."""
    def parse(raw):
        specialties = _known_specialties(engine)
        wanted = _collapse_spaces(raw).lower()
        if wanted in specialties:
            return specialties[wanted]
        offered = ", ".join(sorted(specialties.values())) or "none"
        raise ValueError(f"no doctor offers {raw.strip()!r}. Specialties: {offered}.")
    return parse


def _doctor_specialty_parser(engine):
    """Any valid specialty name, spelled like an existing one if it matches."""
    def parse(raw):
        specialty = parse_specialty_name(raw)
        return _known_specialties(engine).get(specialty.lower(), specialty)
    return parse


def _existing_doctor_parser(engine):
    def parse(raw):
        license_number = raw.strip().upper()
        if not license_number:
            raise ValueError("type a license number, e.g. MOH-2019-04517.")
        doctor = engine.find_doctor(license_number)
        if doctor is None:
            raise ValueError(f"no doctor is registered with license {license_number}.")
        return doctor
    return parse


def _new_license_parser(engine):
    def parse(raw):
        license_number = parse_new_license(raw)
        if engine.find_doctor(license_number) is not None:
            raise ValueError(f"license {license_number} is already registered.")
        return license_number
    return parse


def _end_hour_parser(start):
    def parse(raw):
        end = parse_hour(raw, allow_24=True)
        if end <= start:
            raise ValueError(f"the end time must be after the start ({_format_hour(start)}).")
        return end
    return parse


# ---------------------------------------------------------------- prompts

_NO_DEFAULT = object()


def _ask(prompt, parse, default=_NO_DEFAULT, allow_cancel=True):
    """Ask until ``parse`` accepts the answer.

    Pressing Enter returns ``default`` when one is given. Typing "cancel"
    raises ActionCancelled, unless ``allow_cancel`` is False (menus).
    """
    hint = f" Try again, or type '{CANCEL_WORD}' to go back." if allow_cancel else " Try again."
    while True:
        raw = input(prompt).strip()
        if allow_cancel and raw.lower() == CANCEL_WORD:
            raise ActionCancelled
        if not raw and default is not _NO_DEFAULT:
            return default
        try:
            return parse(raw)
        except ValueError as exc:
            print(f"  Invalid input: {exc}{hint}")


def _read_password(prompt):
    """Read a password without echoing it."""
    return getpass.getpass(prompt)


def _menu_choice(menu_text, options):
    print(menu_text.strip())
    return _ask("Select an option: ", _choice_parser(options), allow_cancel=False)


# ------------------------------------------------------------ user actions

def _handle_search(engine):
    text = _ask("Search by license number, or name or specialty prefix: ", parse_search_text)
    exact = engine.find_doctor(text.upper())
    if exact is not None:
        print("License match:")
        _print_doctor(exact)
        return
    matches = engine.search_doctors(text)
    if not matches:
        print("No matching doctors found.")
        return
    print(f"{len(matches)} doctor(s) found:")
    for doc in matches:
        _print_doctor(doc)


def _handle_submit(engine):
    print("New request (type 'cancel' at any prompt to go back).")
    print("Requester: 1) Patient  2) Clinic  3) Health Center")
    requester = REQUESTER_TYPES[int(_ask("Requester type: ", _choice_parser(("1", "2", "3")))) - 1]
    town = _ask("Town: ", _town_parser())
    specialty = _ask("Specialty: ", _request_specialty_parser(engine))
    urgency = int(_ask("Urgency (0=Emergency, 1=Urgent, 2=Routine): ",
                       _choice_parser(("0", "1", "2"))))
    start = _ask("Start time (e.g. 9, 14.5 or 14:30): ", parse_hour)
    end = _ask("End time (e.g. 10, 15.5 or 15:30): ", _end_hour_parser(start))

    req = Request(
        request_id=engine.next_request_id(),
        requester=requester,
        town=town,
        specialty=specialty,
        urgency=urgency,
        start=start,
        end=end,
        arrival_time=engine.next_arrival_time(),
    )
    engine.submit_request(req)
    print(
        f"Request {req.request_id} queued: {specialty} in {town}, "
        f"{_format_hour(start)}–{_format_hour(end)}, {URGENCY_LABELS[urgency]}."
    )


def _handle_view_schedule(engine):
    doctor = _ask("Doctor license number: ", _existing_doctor_parser(engine))
    slots = engine.doctor_schedule(doctor.license_number)
    if not slots:
        print(f"No bookings for {doctor.name} ({doctor.license_number}).")
    else:
        print(f"Schedule for {doctor.name} ({doctor.license_number}):")
        for start, end in slots:
            print(f"- {_format_hour(start)}–{_format_hour(end)}")
    free = engine.next_free_slot(doctor.license_number, 8, 1)
    print(f"Next free 1-hour slot from 08:00: {_format_hour(free)}")


def _handle_rate(engine):
    doctor = _ask("Doctor license number: ", _existing_doctor_parser(engine))
    stars = _ask("Stars (1-5): ", parse_stars)
    average = engine.rate_doctor(doctor.license_number, stars)
    print(f"Thank you. {doctor.name}'s new average rating: {average:.2f}")


# ----------------------------------------------------------- admin actions

def _handle_register(engine):
    print("New doctor (type 'cancel' at any prompt to go back).")
    license_number = _ask("License number (e.g. MOH-2019-04517): ", _new_license_parser(engine))
    name = _ask("Doctor name: ", parse_doctor_name)
    specialty = _ask("Specialty: ", _doctor_specialty_parser(engine))
    town = _ask("Town: ", _town_parser())
    languages = _ask("Languages, comma-separated [Amharic]: ", parse_languages,
                     default=["Amharic"])
    rate = _ask("Hourly rate (ETB): ", parse_rate)
    verified = _ask("License verified? (y/n) [y]: ", parse_yes_no, default=True)

    doctor = Doctor(
        license_number=license_number,
        name=name,
        specialty=specialty,
        town=town,
        rate=rate,
        languages=languages,
        verified=verified,
    )
    if not engine.register_doctor(doctor):
        raise ValueError(f"license {license_number} is already registered.")
    print(f"Registered {doctor.name} ({doctor.license_number}).")


def _handle_remove(engine):
    doctor = _ask("License number of the doctor to remove: ", _existing_doctor_parser(engine))
    _print_doctor(doctor)
    bookings = engine.doctor_schedule(doctor.license_number)
    if bookings:
        print(f"This doctor has {len(bookings)} booking(s); removing them cancels the booking(s).")
    if not _ask(f"Remove {doctor.name}? (y/n): ", parse_yes_no):
        print("Nothing removed.")
        return
    engine.remove_doctor(doctor.license_number)
    print(f"Removed {doctor.name} ({doctor.license_number}).")


def _handle_update(engine):
    doctor = _ask("Doctor license number: ", _existing_doctor_parser(engine))
    print("Press Enter to keep the current value.")
    answers = {
        "name": _ask(f"Name [{doctor.name}]: ", parse_doctor_name, default=None),
        "specialty": _ask(f"Specialty [{doctor.specialty}]: ",
                          _doctor_specialty_parser(engine), default=None),
        "town": _ask(f"Town [{doctor.town}]: ", _town_parser(), default=None),
        "languages": _ask(f"Languages [{', '.join(doctor.languages) or 'none'}]: ",
                          parse_languages, default=None),
        "rate": _ask(f"Hourly rate (ETB) [{doctor.rate:g}]: ", parse_rate, default=None),
        "verified": _ask(f"Verified (y/n) [{'y' if doctor.verified else 'n'}]: ",
                         parse_yes_no, default=None),
    }
    changes = {
        field: value for field, value in answers.items()
        if value is not None and value != getattr(doctor, field)
    }
    if not changes:
        print("Nothing changed.")
        return
    engine.update_doctor(doctor.license_number, **changes)
    print(f"Updated {doctor.name} ({doctor.license_number}): {', '.join(changes)}.")


def _handle_process(engine):
    result = engine.process_next_request()
    if result is None:
        print("No pending requests in the queue.")
        return

    print(f"Processing {result.request.request_id} ({URGENCY_LABELS[result.request.urgency]}).")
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


def _handle_cancel(engine):
    doctor = _ask("Doctor license number: ", _existing_doctor_parser(engine))
    bookings = engine.doctor_schedule(doctor.license_number)
    if not bookings:
        print(f"{doctor.name} has no bookings to cancel.")
        return
    print(f"Bookings for {doctor.name}:")
    for number, (start, end) in enumerate(bookings, start=1):
        print(f"{number}) {_format_hour(start)}–{_format_hour(end)}")
    options = tuple(str(n) for n in range(1, len(bookings) + 1))
    start, end = bookings[int(_ask("Booking number to cancel: ", _choice_parser(options))) - 1]
    engine.cancel_booking(doctor.license_number, start, end)
    print(
        f"Cancelled booking {_format_hour(start)}–{_format_hour(end)} "
        f"for {doctor.license_number}."
    )


def _handle_reports(engine, activity_log):
    print("\n--- Pending Requests ---")
    pending = engine.pending_requests()
    if not pending:
        print("No pending requests.")
    else:
        print(f"Total pending: {len(pending)} (next 5 shown)")
        for req in pending[:5]:
            print(
                f"- {req.request_id} | {req.specialty} | {req.town} | "
                f"{URGENCY_LABELS[req.urgency]} | "
                f"{_format_hour(req.start)}–{_format_hour(req.end)}"
            )

    doctor = _ask("\nDoctor license to view their schedule (Enter to skip): ",
                  _existing_doctor_parser(engine), default=None)
    if doctor is not None:
        slots = doctor.schedule.in_order()
        if not slots:
            print(f"No bookings for {doctor.name}.")
        else:
            for start, end in slots:
                print(f"- {_format_hour(start)}–{_format_hour(end)}")

    print("\n--- Recent Activity ---")
    if len(activity_log) == 0:
        print("No bookings, cancellations or removals yet.")
    else:
        for event in activity_log:
            print(f"- {format_log_event(event)}")


# ------------------------------------------------------------------ menus

def _run_action(action, *args):
    """Run one menu action; a cancel or an engine error returns to the menu."""
    try:
        action(*args)
    except ActionCancelled:
        print("Cancelled. Back to the menu.")
    except (ValueError, KeyError) as exc:
        message = exc.args[0] if isinstance(exc, KeyError) and exc.args else exc
        print(f"Error: {message}")


def _user_session(engine):
    actions = {
        "1": _handle_search,
        "2": _handle_submit,
        "3": _handle_view_schedule,
        "4": _handle_rate,
    }
    while True:
        choice = _menu_choice(USER_MENU, ("1", "2", "3", "4", "0"))
        if choice == "0":
            print("Logged out.")
            return
        _run_action(actions[choice], engine)


def _admin_session(engine, activity_log):
    actions = {
        "1": (_handle_register, engine),
        "2": (_handle_remove, engine),
        "3": (_handle_update, engine),
        "4": (_handle_search, engine),
        "5": (_handle_process, engine),
        "6": (_handle_view_schedule, engine),
        "7": (_handle_cancel, engine),
        "8": (_handle_reports, engine, activity_log),
    }
    while True:
        choice = _menu_choice(ADMIN_MENU, ("1", "2", "3", "4", "5", "6", "7", "8", "0"))
        if choice == "0":
            print("Logged out.")
            return
        action, *args = actions[choice]
        _run_action(action, *args)


def _admin_login(admin_store):
    """Ask for a username and password; True after a correct pair."""
    if len(admin_store) == 0:
        print("No admin accounts exist. Create one with: python -m hakimlink.auth USERNAME")
        return False
    for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
        username = input("Username: ").strip()
        password = _read_password("Password: ")
        if not username or not password:
            print("  Username and password are both required.")
        elif admin_store.verify(username, password):
            print(f"Welcome, {username}.")
            return True
        else:
            print("  Wrong username or password.")
        left = MAX_LOGIN_ATTEMPTS - attempt
        if left:
            print(f"  {left} attempt(s) left.")
    print("Too many failed attempts. Back to the start menu.")
    return False


def run_cli(engine=None, activity_log=None, admin_store=None):
    """Run the login screen and the user/admin menus until the person exits."""
    if engine is None:
        engine = build_default_engine(activity_log=activity_log)
    if activity_log is None:
        activity_log = engine.activity_log
        if activity_log is None:
            activity_log = engine.activity_log = DoublyLinkedList(capacity=100)
    if admin_store is None:
        admin_store = AdminStore.from_file(DEFAULT_ADMINS_PATH)

    try:
        while True:
            choice = _menu_choice(LOGIN_MENU, ("1", "2", "0"))
            if choice == "0":
                print("Goodbye!")
                return
            if choice == "1":
                _user_session(engine)
            elif _admin_login(admin_store):
                _admin_session(engine, activity_log)
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")


if __name__ == "__main__":
    shared_log = DoublyLinkedList(capacity=100)
    default_engine = build_default_engine(activity_log=shared_log)
    run_cli(engine=default_engine, activity_log=shared_log)
