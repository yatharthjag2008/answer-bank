# Every test uses a temporary folder, so your real answers are never touched.
import json

from streamlit.testing.v1 import AppTest

import app
import bank


def make_example(folder):
    path = folder / "answers.example.json"
    entry = {"id": 1, "question": "Why this internship?", "answer": "Example answer.", "tags": []}
    path.write_text(json.dumps([entry]), encoding="utf-8")
    return path


def run_app(folder, local=True):
    # AppTest copies this function into its own script, so it imports inside.
    def script(folder, local):
        import app

        app.main(folder, local)

    args = (str(folder), local)
    return AppTest.from_function(script, args=args, default_timeout=120).run()


def save(page, question, answer):
    page.text_input(key="new_question").input(question)
    page.text_area(key="new_answer").input(answer)
    # The Save button is the second button, after "Find matches".
    page.button[1].click().run()


def test_uses_example_without_private_file(tmp_path):
    assert app.answers_path(str(tmp_path), local=True) == str(tmp_path / "answers.example.json")


def test_uses_private_file_when_it_exists(tmp_path):
    bank.save_answers([], app.private_path(str(tmp_path)))
    assert app.answers_path(str(tmp_path), local=True) == app.private_path(str(tmp_path))


def test_demo_ignores_private_file(tmp_path):
    bank.save_answers([], app.private_path(str(tmp_path)))
    path = app.answers_path(str(tmp_path), local=False)
    assert path == str(tmp_path / "answers.example.json")


def test_demo_add_is_not_written_to_disk(tmp_path):
    example = make_example(tmp_path)
    before = example.read_bytes()

    page = run_app(tmp_path, local=False)
    save(page, "New question?", "New answer.")

    assert [item.label for item in page.expander] == ["Why this internship?", "New question?"]
    assert example.read_bytes() == before
    assert not (tmp_path / "private").exists()


def test_demo_addition_is_not_seen_by_others(tmp_path):
    make_example(tmp_path)
    save(run_app(tmp_path, local=False), "New question?", "New answer.")

    other_visitor = run_app(tmp_path, local=False)

    assert len(other_visitor.expander) == 1


def test_saved_tab_lists_new_answer(tmp_path):
    make_example(tmp_path)

    page = run_app(tmp_path)
    save(page, "New question?", "New answer.")

    assert [item.label for item in page.expander] == ["New question?"]


def test_plain_start_is_the_demo():
    # This is how the website runs it: no server address is set.
    page = AppTest.from_file("app.py", default_timeout=120).run()

    assert not page.exception
    assert page.info[0].value.startswith("Demo:")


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
