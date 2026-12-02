"""Menu-driven command-line interface.

1) Register doctor 2) Search doctor 3) Submit request 4) Process next request
5) View schedule 6) Cancel booking 7) Reports 0) Exit

Owner: Zufan Fekadie
"""

import os
import sys

if __package__ in (None, ""):
    # Allow running this file directly (python hakimlink/cli.py) by putting
    # the project root on sys.path so the `hakimlink` package resolves.
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hakimlink.structures.linked_list import DoublyLinkedList


MENU_TEXT = """
=== HakimLink CLI ===
1) Register doctor
2) Search doctor
3) Submit request
4) Process next request
5) View schedule
6) Cancel booking
7) Reports
0) Exit
"""


def print_menu():
    """Display the main CLI menu."""
    print(MENU_TEXT.strip())


def run_cli(engine=None, activity_log=None):
    """Run the menu loop sharing a single activity_log for bookings and cancellations."""
    if activity_log is None:
        if engine is not None and getattr(engine, "activity_log", None) is not None:
            activity_log = engine.activity_log
        else:
            activity_log = DoublyLinkedList(capacity=100)

    actions = {
        "1": "Register doctor",
        "2": "Search doctor",
        "3": "Submit request",
        "4": "Process next request",
        "5": "View schedule",
        "6": "Cancel booking",
        "7": "Reports",
    }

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
        elif choice == "7":
            print("\n--- Recent Bookings & Cancellations ---")
            if len(activity_log) == 0:
                print("No booking or cancellation events yet.")
            else:
                for event in activity_log:
                    print(f"- {event}")
        elif choice in actions:
            label = actions[choice]
            if engine is None:
                print(f"[{label}] Matching engine not connected yet.")
        else:
            print("Invalid choice. Please enter a number from 0 to 7.")


if __name__ == "__main__":
    shared_log = DoublyLinkedList(capacity=100)
    run_cli(activity_log=shared_log)
