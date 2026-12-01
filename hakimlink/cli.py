"""Menu-driven command-line interface.

1) Register doctor 2) Search doctor 3) Submit request 4) Process next request
5) View schedule 6) Cancel booking 7) Reports 0) Exit

Owner: Zufan Fekadie
"""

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


def run_cli(engine=None):
    """Run the basic menu loop (options only until MatchingEngine is merged)."""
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
        choice = input("Select an option: ").strip()

        if choice == "0":
            print("Goodbye!")
            break
        elif choice in actions:
            label = actions[choice]
            activity_log.add_head(f"Selected menu option: {label}")
            if choice == "7":
                print("\n--- Recent Activity ---")
                for event in activity_log:
                    print(f"- {event}")
            elif engine is None:
                print(f"[{label}] Matching engine not connected yet.")
        else:
            print("Invalid choice. Please enter a number from 0 to 7.")


if __name__ == "__main__":
    run_cli()
