# Every test uses a temporary folder, so your real answers are never touched.
import json

from streamlit.testing.v1 import AppTest

import app
import bank


def make_example(folder):
    path = folder / "answers.example.json"
    entry = {"id": 1, "question": "Why this internship?", "answer": "Example answer."}
    path.write_text(json.dumps([entry]), encoding="utf-8")
    return path


def run_app(folder):
    # AppTest copies this function into its own script, so it imports inside.
    def script(folder):
        import app

        app.main(folder)

    return AppTest.from_function(script, args=(str(folder),), default_timeout=120).run()


def save(page, question, answer):
    page.text_input(key="new_question").input(question)
    page.text_area(key="new_answer").input(answer)
    # The Save button is the second button, after "Find matches".
    page.button[1].click().run()


def test_uses_example_without_private_file(tmp_path):
    assert app.answers_path(str(tmp_path)) == str(tmp_path / "answers.example.json")


def test_uses_private_file_when_it_exists(tmp_path):
    bank.save_answers([], app.private_path(str(tmp_path)))
    assert app.answers_path(str(tmp_path)) == app.private_path(str(tmp_path))


def test_first_save_creates_private_file(tmp_path):
    example = make_example(tmp_path)
    before = example.read_bytes()

    page = run_app(tmp_path)
    save(page, "New question?", "New answer.")

    saved = bank.load_answers(app.private_path(str(tmp_path)))
    assert [entry["question"] for entry in saved] == ["New question?"]
    assert example.read_bytes() == before
    assert page.text_input(key="new_question").value == ""


def test_empty_answer_is_not_saved(tmp_path):
    make_example(tmp_path)

    page = run_app(tmp_path)
    save(page, "New question?", "   ")

    assert not (tmp_path / "private").exists()
    assert page.text_input(key="new_question").value == "New question?"


def test_good_match_shows_answer(tmp_path):
    make_example(tmp_path)

    page = run_app(tmp_path)
    page.text_area[0].input("Why this internship?").run()

    assert not page.exception
    assert len(page.error) == 0
    assert page.code[0].value == "Example answer."
    assert len(page.warning) == 1


def test_low_score_says_no_good_match(tmp_path):
    make_example(tmp_path)

    page = run_app(tmp_path)
    page.text_area[0].input("Favorite pizza topping?").run()

    assert page.error[0].value == "No good match"
    assert len(page.warning) == 1
