import json

import pytest

import bank


def test_missing_file_loads_as_empty(tmp_path):
    assert bank.load_answers(str(tmp_path / "none.json")) == []


def test_add_keeps_old_answers(tmp_path):
    path = str(tmp_path / "private" / "answers.json")
    bank.add_answer("Why us?", "I like your work.", ["motivation"], path)
    bank.add_answer("Strength?", "I finish things.", ["strengths"], path)

    answers = bank.load_answers(path)
    assert [entry["id"] for entry in answers] == [1, 2]
    assert answers[0]["question"] == "Why us?"
    assert answers[0]["word_count"] == 4


def test_crash_while_saving_keeps_old_answers(tmp_path, monkeypatch):
    path = str(tmp_path / "answers.json")
    bank.add_answer("Why us?", "I like your work.", [], path)

    def crash_halfway(data, file, **options):
        file.write('[{"id": 1, "quest')
        raise RuntimeError("crash")

    monkeypatch.setattr(bank.json, "dump", crash_halfway)
    with pytest.raises(RuntimeError):
        bank.add_answer("Strength?", "I finish things.", [], path)

    assert len(bank.load_answers(path)) == 1


def test_broken_file_is_not_overwritten(tmp_path):
    path = tmp_path / "answers.json"
    path.write_text("not json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        bank.add_answer("Why us?", "I like your work.", [], str(path))

    assert path.read_text(encoding="utf-8") == "not json"


def test_example_file_is_valid():
    answers = bank.load_answers("answers.example.json")
    assert len(answers) == 15
    assert len({entry["id"] for entry in answers}) == 15
    for entry in answers:
        assert entry["word_count"] == len(entry["answer"].split())
