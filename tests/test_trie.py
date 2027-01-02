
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


def test_prefix_nested_sibling_branches_and_path_backtracking():
    trie = Trie()
    trie.insert("Car", "DOC001")
    trie.insert("Card", "DOC002")
    trie.insert("Cards", "DOC003")
    trie.insert("Care", "DOC004")
    trie.insert("Cart", "DOC005")
    trie.insert("Cat", "DOC006")

    assert trie.search_prefix("CA") == {
        "car": {"DOC001"},
        "card": {"DOC002"},
        "cards": {"DOC003"},
        "care": {"DOC004"},
        "cart": {"DOC005"},
        "cat": {"DOC006"},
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


def test_prefix_limit_zero_and_negative():
    trie = Trie()
    trie.insert("Card", "DOC001")
    trie.insert("Cardiology", "DOC002")
    trie.insert("Cardiac", "DOC003")

    assert trie.search_prefix("card", limit=0) == {}
    assert trie.search_prefix("card", limit=-1) == {}


def test_prefix_positive_limit():
    trie = Trie()
    trie.insert("Card", "DOC001")
    trie.insert("Cardiac", "DOC002")
    trie.insert("Cardiology", "DOC003")

    result = trie.search_prefix("card", limit=2)

    assert len(result) == 2
    assert set(result).issubset({"card", "cardiac", "cardiology"})


def test_prefix_limit_does_not_change_unlimited_search():
    trie = Trie()
    for i in range(100):
        trie.insert(f"Card{i:03d}", f"DOC{i:03d}")

    assert len(trie.search_prefix("card")) == 100
    assert trie.search_prefix("card", limit=None) == trie.search_prefix("card")
    assert len(trie.search_prefix("card", limit=37)) == 37


def test_duplicate_insert_and_limit():
    trie = Trie()
    trie.insert("Semira", "DOC001")
    trie.insert("Semira", "DOC001")

    assert trie.search_exact("Semira") == {"DOC001"}
    assert trie.search_prefix("sem", limit=1) == {"semira": {"DOC001"}}


def test_search_results_return_independent_license_sets():
    trie = Trie()
    trie.insert("Semira", "DOC001")
    trie.insert("Semira", "DOC002")

    exact_result = trie.search_exact("Semira")
    prefix_result = trie.search_prefix("sem")
    exact_result.remove("DOC001")
    prefix_result["semira"].remove("DOC002")

    assert trie.search_exact("Semira") == {"DOC001", "DOC002"}
    assert trie.search_prefix("sem") == {
        "semira": {"DOC001", "DOC002"}
    }

