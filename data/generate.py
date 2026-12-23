"""Generate sample doctors and service requests for HakimLink.

Output matches the format that hakimlink/data_loader.py validates, and every
town comes from data/towns.json so Dijkstra can reach it. A fixed seed makes
the output reproducible, so test results and benchmarks can be repeated.

Usage (from the repository root):

    python data/generate.py                          # 100 doctors, 50 requests -> data/
    python data/generate.py --doctors 5000 --requests 1000 --seed 7
    python data/generate.py --doctors 500 --out /tmp/hakimlink-data

Owner: Yostina Abera
"""

import argparse
import json
import random
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent
TOWNS_FILE = DATA_DIR / "towns.json"

FIRST_NAMES = [
    "Abebe", "Almaz", "Aster", "Bekele", "Bethlehem", "Biruk", "Dawit", "Eden",
    "Elias", "Feven", "Genet", "Girma", "Hana", "Haile", "Helen", "Kalkidan",
    "Kebede", "Lidya", "Meron", "Mekdes", "Mulugeta", "Nahom", "Rahel", "Samuel",
    "Selam", "Solomon", "Tigist", "Tsion", "Yared", "Yonas", "Zewdu", "Zinash",
]

LAST_NAMES = [
    "Abera", "Alemu", "Assefa", "Ayele", "Bekele", "Desta", "Gebre", "Getachew",
    "Girma", "Haile", "Kassa", "Lemma", "Mekonnen", "Mengistu", "Negash",
    "Tadesse", "Tekle", "Tesfaye", "Wolde", "Worku", "Yohannes", "Zeleke",
]

SPECIALTIES = [
    "Cardiology", "Dermatology", "Emergency Medicine", "Family Medicine",
    "General Practice", "Gynecology", "Internal Medicine", "Neurology",
    "Obstetrics", "Ophthalmology", "Orthopedics", "Pediatrics", "Psychiatry",
    "Radiology", "Surgery",
]

LANGUAGES = ["Amharic", "Afaan Oromo", "Tigrinya", "Somali", "Sidamo", "English"]

REQUESTERS = ["Patient", "Clinic", "Health Center"]

# Working day in hours: bookings start between 08:00 and 16:00.
DAY_START, DAY_END = 8, 17


def load_town_names(towns_file=TOWNS_FILE):
    """Return the town names from towns.json."""
    with open(towns_file, "r", encoding="utf-8") as f:
        return list(json.load(f)["towns"])


def generate_doctors(count, seed=42, towns=None):
    """Return `count` doctor records with unique license numbers."""
    if count < 0:
        raise ValueError("count must be >= 0")
    rng = random.Random(seed)
    towns = towns or load_town_names()

    doctors = []
    for i in range(count):
        year = 2005 + (i % 20)
        languages = ["Amharic"] + rng.sample(LANGUAGES[1:], rng.randint(0, 2))
        doctors.append({
            # The sequence number keeps every license unique.
            "license": f"MOH-{year}-{i + 1:05d}",
            "name": f"Dr. {rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
            "specialty": rng.choice(SPECIALTIES),
            "town": rng.choice(towns),
            "languages": languages,
            "rate": rng.randrange(300, 1550, 50),          # ETB per hour
            "rating": round(rng.uniform(3.0, 5.0), 1),
            "verified": True,                              # only verified doctors are listed
        })
    return doctors


def generate_requests(count, seed=42, towns=None):
    """Return `count` service requests in arrival order."""
    if count < 0:
        raise ValueError("count must be >= 0")
    rng = random.Random(seed + 1)   # different stream from doctors
    towns = towns or load_town_names()

    requests = []
    for i in range(count):
        start = rng.randint(DAY_START, DAY_END - 2)
        duration = rng.choice([1, 1, 1, 2])
        requests.append({
            "request_id": f"REQ-{i + 1:05d}",
            "requester": rng.choice(REQUESTERS),
            "specialty": rng.choice(SPECIALTIES),
            "town": rng.choice(towns),
            # Mostly routine, some urgent, few emergencies.
            "urgency": rng.choices([0, 1, 2], weights=[1, 3, 6])[0],
            "start": start,
            "end": start + duration,
            "arrival_time": i,
        })
    return requests


def write_json(records, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate HakimLink sample data.")
    parser.add_argument("--doctors", type=int, default=100, help="number of doctors (default 100)")
    parser.add_argument("--requests", type=int, default=50, help="number of requests (default 50)")
    parser.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    parser.add_argument("--out", default=str(DATA_DIR), help="output directory (default data/)")
    args = parser.parse_args(argv)

    out = Path(args.out)
    write_json(generate_doctors(args.doctors, args.seed), out / "doctors.json")
    write_json(generate_requests(args.requests, args.seed), out / "requests.json")
    print(f"Wrote {args.doctors} doctors and {args.requests} requests to {out}/")


if __name__ == "__main__":
    main()
