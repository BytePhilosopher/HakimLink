"""HakimLink entry point: loads data and launches the menu-driven CLI."""

from hakimlink.cli import build_default_engine, run_cli
from hakimlink.structures.linked_list import DoublyLinkedList


def main():
    log = DoublyLinkedList(capacity=100)
    engine = build_default_engine(activity_log=log)
    run_cli(engine=engine, activity_log=log)


if __name__ == "__main__":
    main()
