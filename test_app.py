# Every test uses a temporary folder, so your real answers are never touched.
import copy
import json

from streamlit.testing.v1 import AppTest

import app
import bank


def make_example(folder):
    path = folder / "answers.example.json"
    entry = {"id": 1, "question": "Why this internship?", "answer": "Example answer.", "tags": []}
    path.write_text(json.dumps([entry]), encoding="utf-8")
    return path


class FakeStore:
    """Stands in for the database."""

    def __init__(self):
        self.rows = {}
        self.broken = False  # Nothing works.
        self.read_only = False  # Reading works, saving fails.

    def load(self, user_id):
        if self.broken:
            raise ConnectionError
        return copy.deepcopy(self.rows.get(user_id))

    def save(self, user_id, answers):
        if self.broken or self.read_only:
            raise ConnectionError
        self.rows[user_id] = copy.deepcopy(answers)

    def delete(self, user_id):
        self.rows.pop(user_id, None)


def run_account(folder, store, user_id):
    def script(folder, store, user_id):
        import app

        app.main(folder, store=store, user_id=user_id)

    args = (str(folder), store, user_id)
    return AppTest.from_function(script, args=args, default_timeout=120).run()


def edit_first_answer(page, text):
    page.text_area(key="edit_1").input(text)
    page.button(key="save_1").click().run()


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
    next(button for button in page.button if button.label == "Save").click().run()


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
    page = AppTest.from_file("app.py", default_timeout=120)
    page.secrets["unused"] = "x"  # Ignores any secrets.toml on this computer.
    page.run()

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
    assert page.header[0].value == "Top 1 best matches"
    assert page.code[0].value == "Example answer."
    assert len(page.warning) == 1


def test_low_score_says_no_good_match(tmp_path):
    make_example(tmp_path)

    page = run_app(tmp_path)
    page.text_area[0].input("Favorite pizza topping?").run()

    assert page.error[0].value == "No good match"
    assert len(page.subheader) == 0

    closest = "Want to see the closest ones?"
    next(button for button in page.button if button.label == closest).click().run()
    assert page.header[0].value == "Closest ones"
    assert page.subheader[0].value == "Closest match: Why this internship?"
    assert len(page.warning) == 1

    page.text_area[0].input("Favorite ice cream flavor?").run()
    assert len(page.subheader) == 0


def test_website_with_accounts_asks_to_log_in():
    page = AppTest.from_file("app.py", default_timeout=120)
    page.secrets["auth"] = {"cookie_secret": "test"}
    page.secrets["supabase"] = {"url": "https://example.invalid", "key": "test"}
    page.run()

    assert not page.exception
    assert [button.label for button in page.button] == ["Log in with Google"]
    assert len(page.text_area) == 0


def test_edit_shows_only_for_that_account(tmp_path):
    example = make_example(tmp_path)
    before = example.read_bytes()
    store = FakeStore()

    page = run_account(tmp_path, store, "alice")
    edit_first_answer(page, "Alice's answer.")

    assert not page.exception
    assert run_account(tmp_path, store, "alice").code[0].value == "Alice's answer."
    assert run_account(tmp_path, store, "bob").code[0].value == "Example answer."
    assert example.read_bytes() == before


def test_account_can_add_a_question(tmp_path):
    make_example(tmp_path)
    store = FakeStore()

    page = run_account(tmp_path, store, "alice")
    save(page, "New question?", "New answer.")

    assert [entry["id"] for entry in store.rows["alice"]] == [1, 2]
    assert not (tmp_path / "private").exists()


def test_failed_save_keeps_the_typed_text(tmp_path):
    make_example(tmp_path)
    store = FakeStore()
    page = run_account(tmp_path, store, "alice")

    store.read_only = True
    save(page, "New question?", "New answer.")

    assert store.rows == {}
    assert page.text_area(key="new_answer").value == "New answer."
    assert page.error[0].value.startswith("Could not save")


def test_database_outage_keeps_the_typed_text(tmp_path):
    make_example(tmp_path)
    store = FakeStore()
    page = run_account(tmp_path, store, "alice")

    store.broken = True
    save(page, "New question?", "New answer.")
    assert page.error[0].value.startswith("Could not reach")

    store.broken = False
    page.run()
    assert page.text_area(key="new_answer").value == "New answer."


def test_delete_needs_the_box_ticked(tmp_path):
    make_example(tmp_path)
    store = FakeStore()
    page = run_account(tmp_path, store, "alice")
    edit_first_answer(page, "Alice's answer.")
    delete = lambda: next(b for b in page.button if b.label == "Delete").click().run()

    delete()
    assert "alice" in store.rows

    page.checkbox(key="confirm_delete").check()
    delete()
    assert "alice" not in store.rows
    assert page.text_area(key="edit_1").value == "Example answer."


def test_others_are_listed_once_below_the_top_3(tmp_path):
    questions = ["Why this internship?"] + [f"Saved question {n}?" for n in range(2, 9)]
    entries = [
        {"id": n, "question": question, "answer": f"Answer {n}.", "tags": []}
        for n, question in enumerate(questions, start=1)
    ]
    bank.save_answers(entries, str(tmp_path / "answers.example.json"))

    page = run_app(tmp_path)
    page.text_area[0].input("Why this internship?").run()

    assert len(page.subheader) == 3
    labels = [item.value.split(": ", 1)[0] for item in page.subheader]
    assert labels == ["Closest match", "2nd", "3rd"]
    top = [item.value.split(": ", 1)[1] for item in page.subheader]
    others = [item.value for item in page.caption if item.value.startswith("**")]
    others = [text[2:].split("**")[0] for text in others]
    assert sorted(top + others) == sorted(questions)
