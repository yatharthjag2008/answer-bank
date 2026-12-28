import pytest

from match_words import find_matches


def make_entries(*questions):
    return [{"question": question, "answer": "text"} for question in questions]


def test_clear_match_comes_first():
    entries = make_entries(
        "What is your greatest weakness?",
        "Why are you interested in this internship?",
        "Describe a challenge you overcame.",
        "How will you use the award money?",
    )
    matches = find_matches("Why do you want this internship?", entries)

    assert len(matches) == 3
    assert matches[0][1]["question"] == "Why are you interested in this internship?"
    assert matches[0][0] > matches[1][0]


def test_empty_bank():
    assert find_matches("Why this internship?", []) == []


def test_empty_question():
    with pytest.raises(ValueError):
        find_matches("   ", make_entries("Why this internship?"))


def test_fewer_than_three_saved():
    matches = find_matches("Tell me about the internship", make_entries("Why this internship?"))
    assert len(matches) == 1


def test_no_shared_words():
    entries = make_entries("Why this internship?", "What is your weakness?")
    assert find_matches("Favorite pizza topping?", entries) == []


def test_only_common_words():
    assert find_matches("Why you?", make_entries("Why are you?")) == []
