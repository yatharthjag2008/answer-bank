import pytest

import evaluate

ENTRIES = [{"id": number, "question": f"saved {number}"} for number in (1, 2, 3)]


def fake_matcher(table):
    """table maps a question to a list of (score, id) pairs, best first."""

    def find_matches(question, entries):
        return [(score, entries[entry_id - 1]) for score, entry_id in table[question]]

    return find_matches


def write_csv(tmp_path, text):
    path = tmp_path / "questions.csv"
    path.write_text(text, encoding="utf-8-sig")
    return path


def test_load_questions(tmp_path):
    path = write_csv(tmp_path, 'question,correct_id\n"a, b",2\nc,None\n')
    assert evaluate.load_questions(path, ENTRIES) == [("a, b", 2), ("c", "none")]


@pytest.mark.parametrize(
    "body, message",
    [
        (",1\nb,1\n", "question is missing"),
        ("a,1\nA ,2\n", "duplicate question"),
        ("a,99\nb,1\n", '"99" is not an id'),
        ("a,\nb,1\n", "is not an id"),
        ("a, b,1\nc,1\n", "too many columns"),
        ("", "at least 2"),
    ],
)
def test_bad_files(tmp_path, body, message):
    path = write_csv(tmp_path, "question,correct_id\n" + body)
    with pytest.raises(ValueError, match=message):
        evaluate.load_questions(path, ENTRIES)


def test_split_alternates():
    assert evaluate.split_rows([1, 2, 3, 4, 5]) == ([1, 3, 5], [2, 4])


def test_cutoff_separates_right_from_none():
    results = [("a", 1, [(0.8, 1)]), ("b", "none", [(0.4, 2)])]
    assert evaluate.choose_cutoff(results) == pytest.approx(0.6)


def test_cutoff_can_be_zero():
    assert evaluate.choose_cutoff([("a", 1, [(0.2, 1)])]) == 0.0


def test_cutoff_can_reject_everything():
    results = [("a", "none", [(0.5, 1)])]
    assert evaluate.choose_cutoff(results) > 0.5


def test_scoring():
    results = [
        ("right", 1, [(0.9, 1)]),
        ("second", 2, [(0.9, 1), (0.8, 2)]),
        ("second but too low", 2, [(0.9, 1), (0.1, 2)]),
        ("rejected", "none", [(0.2, 3)]),
        ("accepted", "none", [(0.7, 3)]),
        ("nothing returned", "none", []),
    ]
    assert evaluate.score_results(results, 0.5) == {
        "Overall right": (3, 6),
        "Right answer first": (1, 3),
        "Right answer in top 3": (2, 3),
        '"none" correctly rejected': (2, 3),
    }


def test_report_tunes_on_one_half_and_scores_the_other():
    rows = [("t1", 1), ("x1", 1), ("t2", "none"), ("x2", "none")]
    matcher = fake_matcher(
        {"t1": [(0.8, 1)], "t2": [(0.4, 2)], "x1": [(0.5, 1)], "x2": [(0.1, 2)]}
    )
    report = evaluate.make_report(rows, ENTRIES, {"Fake": matcher})

    assert "Questions used: 4 (2 tuning, 2 test)." in report
    assert "Cutoff: 0.6000" in report
    assert "- Overall right: 1 of 2 (50%)" in report
    assert "- Question: x1" in report
    assert "Score: 0.5000, below the cutoff, for 1 (saved 1)" in report
