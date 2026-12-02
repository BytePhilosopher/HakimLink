"""HakimLink entry point: launches the menu-driven CLI."""

from hakimlink.cli import run_cli
from hakimlink.structures.linked_list import DoublyLinkedList


def main():
    run_cli(activity_log=DoublyLinkedList(capacity=100))


if __name__ == "__main__":
    main()
