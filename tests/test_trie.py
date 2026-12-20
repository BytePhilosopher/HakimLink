
from hakimlink.structures.trie import Trie


def test_empty_trie():
    trie = Trie()

    assert trie.search_exact("doctor") == set()
    assert trie.search_prefix("doc") == {}


def test_insert_and_exact_search():
    trie = Trie()

    trie.insert("Semira", "DOC001")

    assert trie.search_exact("semira") == {"DOC001"}
    assert trie.search_exact("SEMIRA") == {"DOC001"}


def test_shared_prefix():
    trie = Trie()

    trie.insert("Card", "DOC001")
    trie.insert("Cardiology", "DOC002")

    results = trie.search_prefix("card")

    assert results == {
        "card": {"DOC001"},
        "cardiology": {"DOC002"}
    }


def test_two_doctors_same_name():
    trie = Trie()

    trie.insert("Semira", "DOC001")
    trie.insert("Semira", "DOC002")

    assert trie.search_exact("Semira") == {
        "DOC001", "DOC002"
    }


def test_delete_one_doctor():
    trie = Trie()

    trie.insert("Semira", "DOC001")
    trie.insert("Semira", "DOC002")

    assert trie.delete("Semira", "DOC001") is True

    assert trie.search_exact("Semira") == {"DOC002"}


def test_delete_preserves_shared_prefix():
    trie = Trie()

    trie.insert("Card", "DOC001")
    trie.insert("Cardiology", "DOC002")

    trie.delete("Card", "DOC001")

    assert trie.search_exact("Card") == set()
    assert trie.search_exact("Cardiology") == {"DOC002"}


def test_delete_nonexistent_word():
    trie = Trie()

    assert trie.delete("Unknown", "DOC001") is False


def test_empty_prefix():
    trie = Trie()

    trie.insert("Semira", "DOC001")
    trie.insert("Solomon", "DOC002")

    assert trie.search_prefix("") == {
        "semira": {"DOC001"},
        "solomon": {"DOC002"}
    }


def test_no_matching_prefix():
    trie = Trie()

    trie.insert("Semira", "DOC001")

    assert trie.search_prefix("xyz") == {}


def test_delete_one_of_two_doctors_with_same_name():
    trie = Trie()
    trie.insert("Dr. Selam Tesfaye", "MOH-1")
    trie.insert("Dr. Selam Tesfaye", "MOH-2")

    assert trie.delete("dr. selam tesfaye", "MOH-1")

    assert trie.search_exact("Dr. Selam Tesfaye") == {"MOH-2"}
    assert trie.search_prefix("Dr. S") == {"dr. selam tesfaye": {"MOH-2"}}

