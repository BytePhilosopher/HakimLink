"""Input validation for the CLI and the account store.

Every parser takes the raw text a person typed and returns a clean value,
or raises ValueError with a message that says what a valid answer looks
like. The CLI lowercases answers before parsing, so case never causes a
mismatch; parsers that produce display text (names, specialties) return it
in title case. Passwords are the exception: they are case-sensitive and
never lowercased.
"""

import datetime
import re

# ------------------------------------------------------------------ text

def clean(text):
    """Lowercase, trim, and collapse runs of spaces."""
    return " ".join((text or "").split()).lower()


def title_case(text):
    """'dr. abebe kebede-tola' -> 'Dr. Abebe Kebede-Tola'."""
    return re.sub(r"(^|[\s\-'(/&])([a-z])", lambda m: m.group(1) + m.group(2).upper(), text)


# -------------------------------------------------------------- accounts

USERNAME_RULES = "3-20 characters: starts with a letter; then letters, digits or _"
USERNAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]{2,19}$")
RESERVED_USERNAMES = {"admin", "administrator", "root", "system", "hakimlink", "support"}

PASSWORD_RULES = (
    "8-64 characters, at least one letter and one digit, no spaces, "
    "and not containing your username"
)
COMMON_PASSWORDS = {
    "password", "password1", "password123", "12345678", "123456789", "1234567890",
    "qwerty123", "abc12345", "11111111", "iloveyou1", "admin123", "welcome1",
    "letmein1", "passw0rd", "ethiopia1", "addisababa1",
}


def parse_username(raw, *, for_signup=False):
    username = clean(raw)
    if not USERNAME_PATTERN.match(username):
        raise ValueError(f"a username is {USERNAME_RULES} (got {raw.strip()!r}).")
    if for_signup and username in RESERVED_USERNAMES:
        raise ValueError(f"{username!r} is reserved. Choose another username.")
    return username


def password_problems(password, username=""):
    """Every rule the password breaks, as a list of short messages."""
    problems = []
    if not 8 <= len(password) <= 64:
        problems.append("use 8 to 64 characters")
    if not any(ch.isalpha() for ch in password):
        problems.append("include at least one letter")
    if not any(ch.isdigit() for ch in password):
        problems.append("include at least one digit")
    if any(ch.isspace() for ch in password):
        problems.append("do not use spaces")
    if username and username.lower() in password.lower():
        problems.append("do not include your username")
    if password.lower() in COMMON_PASSWORDS:
        problems.append("this password is too common")
    return problems


def check_password(password, username=""):
    problems = password_problems(password, username)
    if problems:
        raise ValueError("; ".join(problems) + ".")
    return password


PHONE_RULES = "an Ethiopian mobile number such as 0911223344 or +251911223344"


def parse_phone(raw):
    """Ethiopian mobile number (09... Ethio telecom or 07... Safaricom) -> +2519XXXXXXXX."""
    digits = re.sub(r"[\s\-()]", "", raw or "")
    match = re.fullmatch(r"(?:\+?251|0)([79]\d{8})", digits)
    if not match:
        raise ValueError(f"enter {PHONE_RULES}.")
    return "+251" + match.group(1)


NAME_PATTERN = re.compile(r"^[a-z][a-z .'\-]*$")
ORG_NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9 .'&\-]*$")


def parse_person_name(raw):
    """2-60 characters: letters, spaces, dots, apostrophes, hyphens."""
    name = clean(raw)
    if not 2 <= len(name) <= 60:
        raise ValueError("a name must be 2 to 60 characters long.")
    if not NAME_PATTERN.match(name):
        raise ValueError("a name may contain only letters, spaces, dots, ' and -.")
    if sum(ch.isalpha() for ch in name) < 2:
        raise ValueError("a name must contain at least 2 letters.")
    if re.search(r"[.'\-]{2}", name):
        raise ValueError("a name cannot have two punctuation marks in a row.")
    return title_case(name)


def parse_organization_name(raw):
    """A clinic or health-center name: letters, digits, spaces, . ' & -."""
    name = clean(raw)
    if not 3 <= len(name) <= 80:
        raise ValueError("an organization name must be 3 to 80 characters long.")
    if not ORG_NAME_PATTERN.match(name):
        raise ValueError("an organization name may contain letters, digits, spaces, . ' & and -.")
    if sum(ch.isalpha() for ch in name) < 3:
        raise ValueError("an organization name must contain at least 3 letters.")
    return title_case(name)


# --------------------------------------------------------------- doctors

LICENSE_RULES = "MOH-year-5 digits, e.g. MOH-2019-04517"
LICENSE_PATTERN = re.compile(r"^moh-(\d{4})-(\d{5})$")


def parse_license(raw):
    """A well-formed license number, returned in upper case."""
    license_number = clean(raw).replace(" ", "")
    match = LICENSE_PATTERN.match(license_number)
    if not match:
        raise ValueError(f"a license number is {LICENSE_RULES}.")
    year = int(match.group(1))
    this_year = datetime.date.today().year
    if not 1950 <= year <= this_year:
        raise ValueError(f"the license year must be between 1950 and {this_year}.")
    if match.group(2) == "00000":
        raise ValueError("the license serial cannot be 00000.")
    return license_number.upper()


def parse_doctor_name(raw):
    """A person's name, always shown with the 'Dr.' title."""
    text = clean(raw)
    text = re.sub(r"^(dr\.?|doctor)\s+", "", text)
    name = parse_person_name(text)
    return f"Dr. {name}"


SPECIALTY_PATTERN = re.compile(r"^[a-z][a-z &/\-]*$")


def parse_specialty_name(raw):
    """3-40 characters: letters, spaces, &, / and -."""
    specialty = clean(raw)
    if not 3 <= len(specialty) <= 40:
        raise ValueError("a specialty must be 3 to 40 characters long.")
    if not SPECIALTY_PATTERN.match(specialty):
        raise ValueError("a specialty may contain only letters, spaces, &, / and -.")
    return title_case(specialty)


MIN_RATE_ETB = 100
MAX_RATE_ETB = 10_000


def parse_rate(raw):
    """Hourly rate: a whole number of ETB from MIN_RATE_ETB to MAX_RATE_ETB."""
    text = clean(raw).replace(",", "").removesuffix("etb").strip()
    if not text.isdigit():
        raise ValueError(f"the rate must be a whole number of birr, e.g. 600 (got {raw.strip()!r}).")
    rate = int(text)
    if not MIN_RATE_ETB <= rate <= MAX_RATE_ETB:
        raise ValueError(f"the rate must be between {MIN_RATE_ETB} and {MAX_RATE_ETB:,} ETB per hour.")
    return rate


def parse_yes_no(raw):
    answer = clean(raw)
    if answer in ("y", "yes"):
        return True
    if answer in ("n", "no"):
        return False
    raise ValueError("answer y (yes) or n (no).")


def parse_stars(raw):
    text = clean(raw)
    if not text.isdigit() or not 1 <= int(text) <= 5:
        raise ValueError("give a whole number of stars from 1 (poor) to 5 (excellent).")
    return int(text)


SEARCH_PATTERN = re.compile(r"^[a-z0-9 .'&/\-]+$")


def parse_search_text(raw):
    text = clean(raw)
    if len(text) < 2:
        raise ValueError("type at least 2 characters.")
    if len(text) > 60:
        raise ValueError("a search must be at most 60 characters.")
    if not SEARCH_PATTERN.match(text):
        raise ValueError("search with letters, digits, spaces, dots or hyphens only.")
    return text


# ------------------------------------------------------------------ time

TIME_RULES = "like 9, 9:30, 14:00, 2pm or 2:30pm, in 15-minute steps"
TIME_PATTERN = re.compile(r"^(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?$")
MIN_DURATION = 0.5
MAX_DURATION = 12


def parse_time(raw, *, allow_midnight_end=False):
    """A time of day -> hours as a number (14:30 -> 14.5).

    Accepts 24-hour (14, 14:30) and 12-hour (2pm, 2:30pm) forms. Minutes
    must be 00, 15, 30 or 45. ``allow_midnight_end`` accepts 24:00 for an
    end time.
    """
    text = clean(raw).replace(" ", "")
    match = TIME_PATTERN.match(text)
    if not match:
        raise ValueError(f"type a time {TIME_RULES} (got {raw.strip()!r}).")
    hours = int(match.group(1))
    minutes = int(match.group(2) or 0)
    suffix = match.group(3)
    if minutes not in (0, 15, 30, 45):
        raise ValueError("minutes must be :00, :15, :30 or :45.")
    if suffix:
        if not 1 <= hours <= 12:
            raise ValueError("with am/pm the hour must be from 1 to 12.")
        hours = hours % 12 + (12 if suffix == "pm" else 0)
    value = hours + minutes / 60
    if value == 24 and allow_midnight_end:
        return 24.0
    if hours > 23:
        raise ValueError("the hour must be from 0 to 23 (or 24:00 for an end time)."
                         if allow_midnight_end else "the hour must be from 0 to 23.")
    return float(value)


def check_duration(start, end):
    if end <= start:
        raise ValueError("the end time must be after the start time.")
    if end - start < MIN_DURATION:
        raise ValueError("a request must be at least 30 minutes long.")
    if end - start > MAX_DURATION:
        raise ValueError(f"a request can be at most {MAX_DURATION} hours long.")
    return end


def format_time(hours):
    """14.5 -> '14:30'."""
    whole = int(hours)
    minutes = int(round((hours - whole) * 60))
    if minutes == 60:
        whole, minutes = whole + 1, 0
    return f"{whole:02d}:{minutes:02d}"


# --------------------------------------------------------------- choices

def pick(raw, options, what):
    """Choose from ``options`` by list number, full name or a unique prefix.

    ``options`` is a list of display strings; matching ignores case.
    """
    text = clean(raw)
    if text.isdigit():
        number = int(text)
        if 1 <= number <= len(options):
            return options[number - 1]
        raise ValueError(f"choose a number from 1 to {len(options)}.")
    for option in options:
        if option.lower() == text:
            return option
    if len(text) >= 3:
        starts = [option for option in options if option.lower().startswith(text)]
        if len(starts) == 1:
            return starts[0]
        if len(starts) > 1:
            raise ValueError(f"{raw.strip()!r} matches {', '.join(starts)}. Type more letters.")
    raise ValueError(f"{raw.strip()!r} is not a {what} in the list. Type its number or name.")


def pick_many(raw, options, what):
    """Several choices separated by commas, e.g. '1, 3' or 'amharic, english'."""
    parts = [part for part in clean(raw).split(",")]
    if any(not part.strip() for part in parts):
        raise ValueError("separate choices with single commas, e.g. 1, 3.")
    chosen = []
    for part in parts:
        option = pick(part, options, what)
        if option not in chosen:
            chosen.append(option)
    return chosen
