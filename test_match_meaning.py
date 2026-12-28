# match_meaning keeps the model after the first load, so all tests share it.
import pytest

from match_meaning import find_matches, get_model


def make_entries(*questions):
    return [{"question": question, "answer": "text"} for question in questions]


def test_same_meaning_comes_first():
    entries = make_entries(
        "What is your greatest weakness?",
        "Why are you interested in this internship?",
        "Describe a challenge you overcame.",
        "How will you use the award money?",
    )
    matches = find_matches("What makes you want to intern with us?", entries)

    assert len(matches) == 3
    assert matches[0][1] == entries[1]
    assert matches[0][0] > matches[1][0]


def test_answers_are_ignored():
    entries = [
        {"question": "What is your greatest weakness?", "answer": "Favorite pizza topping"},
        {"question": "What food do you like?", "answer": "text"},
    ]
    matches = find_matches("Favorite pizza topping?", entries)
    assert matches[0][1] == entries[1]


def test_empty_bank():
    assert find_matches("Why this internship?", []) == []


def test_empty_question():
    with pytest.raises(ValueError):
        find_matches("   ", make_entries("Why this internship?"))


def test_fewer_than_three_saved():
    matches = find_matches("Tell me about the internship", make_entries("Why this internship?"))
    assert len(matches) == 1


def test_model_loaded_once():
    assert get_model() is get_model()
