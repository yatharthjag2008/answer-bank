import os

import streamlit as st
from supabase import create_client

import accounts
import bank
import match_meaning

FOLDER = os.path.dirname(os.path.abspath(__file__))
CUTOFF = 0.3750  # The "Meaning" cutoff in results.md.
PRIVACY = (
    "What you save is stored in a database that the site's owner can read. "
    "Don't save anything you wouldn't want them to see. You can delete it at any time."
)


def private_path(folder):
    return os.path.join(folder, "private", "answers.json")


def answers_path(folder, local):
    """The file to read: your own answers if you have any, else the examples."""
    if local and os.path.exists(private_path(folder)):
        return private_path(folder)
    return os.path.join(folder, "answers.example.json")


def account_answers(store, user_id, folder):
    """A new account starts with the example answers."""
    saved = store.load(user_id)
    if saved is None:
        return bank.load_answers(answers_path(folder, local=False))
    return saved


def set_message(place, show, text):
    """Remember a message to show on the next run, next to what was clicked."""
    st.session_state.message = (place, show, text)


def show_message(place):
    if "message" in st.session_state and st.session_state.message[0] == place:
        _, show, text = st.session_state.pop("message")
        show(text)


def save_new_answer(folder, local, store, user_id):
    """Runs when the Save button is pressed. Never writes to the example file."""
    question = st.session_state.new_question.strip()
    answer = st.session_state.new_answer.strip()
    if not question or not answer:
        set_message("add", st.error, "Type both a question and an answer.")
        return

    tags = [tag.strip() for tag in st.session_state.new_tags.split(",") if tag.strip()]
    entry = {"question": question, "answer": answer, "tags": tags}

    if local:
        bank.add_answer(question, answer, tags, private_path(folder))
        set_message("add", st.success, "Saved to private/answers.json.")
    elif store:
        try:
            answers = account_answers(store, user_id, folder)
            entry["id"] = max([old["id"] for old in answers], default=0) + 1
            store.save(user_id, answers + [entry])
        except Exception:
            set_message("add", st.error, "Could not save. Your text is still here, so try again.")
            return
        set_message("add", st.success, "Saved to your account.")
    else:
        # The demo keeps additions in this visitor's browser session only.
        st.session_state.setdefault("added", []).append(entry)
        set_message("add", st.success, "Added. It will be gone when you refresh the page.")

    # Empty the boxes only after a successful save, so nothing typed is lost.
    st.session_state.new_question = ""
    st.session_state.new_answer = ""
    st.session_state.new_tags = ""


def save_edit(folder, store, user_id, entry_id):
    """Runs when "Save changes" is pressed under one of the saved questions."""
    text = st.session_state[f"edit_{entry_id}"].strip()
    if not text:
        set_message(entry_id, st.error, "The answer can't be empty.")
        return

    try:
        answers = account_answers(store, user_id, folder)
        for entry in answers:
            if entry["id"] == entry_id:
                entry["answer"] = text
        store.save(user_id, answers)
    except Exception:
        set_message(entry_id, st.error, "Could not save. Your text is still here, so try again.")
        return
    set_message(entry_id, st.success, "Saved to your account.")


def delete_my_data(store, user_id):
    if not st.session_state.confirm_delete:
        set_message("delete", st.error, "Tick the box first.")
        return

    try:
        store.delete(user_id)
    except Exception:
        set_message("delete", st.error, "Could not delete. Try again.")
        return

    # Forget the text in the edit boxes, or the old answers would still show.
    for key in list(st.session_state):
        if key.startswith("edit_"):
            del st.session_state[key]
    st.session_state.confirm_delete = False
    set_message("delete", st.success, "Deleted. You are back to the example answers.")


def keep_typed_text():
    """Streamlit forgets a box that isn't drawn, so store its text again."""
    for key in list(st.session_state):
        if key in ("new_question", "new_answer", "new_tags") or key.startswith("edit_"):
            st.session_state[key] = st.session_state[key]


def show_closest(question):
    st.session_state.closest_for = question


def show_others(question, entries, top):
    """List every saved question outside the top 3, best first, in small text."""
    shown = [entry for score, entry in top]
    rest = [entry for entry in entries if entry not in shown]
    if not rest:
        return

    st.divider()
    st.caption("Other saved questions")
    # The matcher gives 3 at a time, so keep asking until none are left.
    while rest:
        matches = match_meaning.find_matches(question, rest)
        for score, entry in matches:
            st.caption(f"**{entry['question']}** (score {score:.4f})")
            st.caption(entry["answer"])
        shown = [entry for score, entry in matches]
        rest = [entry for entry in rest if entry not in shown]


def show_matches(question, entries):
    if not entries:
        st.info('No saved answers yet. Add one in the "Add a question" tab.')
        return

    # Streamlit keeps this result, so the model is only loaded once.
    st.cache_resource(match_meaning.get_model)()
    matches = match_meaning.find_matches(question, entries)

    if matches[0][0] < CUTOFF:
        st.error("No good match")
        # Remember which question was asked for, so a new question hides them again.
        if st.session_state.get("closest_for") != question:
            st.button("Want to see the closest ones?", on_click=show_closest, args=(question,))
            return
        st.header("Closest ones")
    else:
        st.header(f"Top {len(matches)} best matches")
    st.warning("Check that the answer fits. The matcher often misses questions you have no answer for.")

    # There are never more than 3 matches, so zip stops at the last one.
    for label, (score, entry) in zip(["Closest match", "2nd", "3rd"], matches):
        with st.container(border=True):
            st.subheader(f"{label}: {entry['question']}", anchor=False)
            st.caption(f"Score: {score:.4f}")
            # st.code shows a copy button in its top right corner.
            st.code(entry["answer"], language=None, wrap_lines=True)

    show_others(question, entries, matches)


def show_saved(entries, folder, store, user_id):
    st.caption(f"{len(entries)} saved. Click a question to see its answer.")
    for entry in entries:
        with st.expander(entry["question"]):
            st.code(entry["answer"], language=None, wrap_lines=True)
            if entry["tags"]:
                st.caption("Tags: " + ", ".join(entry["tags"]))
            if store:
                entry_id = entry["id"]
                st.session_state.setdefault(f"edit_{entry_id}", entry["answer"])
                st.text_area("Change this answer", key=f"edit_{entry_id}")
                st.button(
                    "Save changes",
                    key=f"save_{entry_id}",
                    on_click=save_edit,
                    args=(folder, store, user_id, entry_id),
                )
                show_message(entry_id)


def main(folder=FOLDER, local=False, store=None, user_id=None):
    # Three ways to run: "local" uses your own file, "store" uses the signed-in
    # person's account, and with neither it is a demo that saves nothing.
    st.title("Answer bank")
    st.write("Paste an application question to find an answer you have already written.")

    if store:
        st.caption(PRIVACY)
        st.button("Log out", on_click=st.logout)
    elif not local:
        st.info(
            "Demo: the answers are made up. Anything you add is hidden from other "
            "visitors and is gone when you refresh the page."
        )

    if store:
        try:
            entries = account_answers(store, user_id, folder)
        except Exception:
            # Stop here, so a failed read is never mistaken for an empty account.
            st.error("Could not reach the database. Try again in a minute.")
            keep_typed_text()
            return
    else:
        entries = bank.load_answers(answers_path(folder, local))
        entries += st.session_state.get("added", [])

    find_tab, saved_tab, add_tab = st.tabs(["Find a match", "Saved questions", "Add a question"])

    with find_tab:
        question = st.text_area("Paste a question", placeholder="Why do you want this internship?")
        st.button("Find matches", type="primary")
        if question.strip():
            show_matches(question, entries)

    with saved_tab:
        show_saved(entries, folder, store, user_id)

    with add_tab:
        with st.form("new_entry"):
            st.text_input("Question", key="new_question")
            st.text_area("Answer", key="new_answer")
            st.text_input("Tags (optional, separate with commas)", key="new_tags")
            st.form_submit_button("Save", on_click=save_new_answer, args=(folder, local, store, user_id))
        show_message("add")

    if store:
        with st.expander("Delete my data"):
            st.write("This removes every answer and change saved to your account.")
            st.checkbox("Yes, delete it all", key="confirm_delete")
            st.button("Delete", on_click=delete_my_data, args=(store, user_id))
            show_message("delete")


def account_settings():
    """The website's login and database settings, or None if not set up."""
    try:
        if "auth" in st.secrets and "supabase" in st.secrets:
            return st.secrets["supabase"]
    except FileNotFoundError:
        pass
    return None


@st.cache_resource
def connect(url, key):
    return accounts.AccountStore(create_client(url, key))


def run_website():
    settings = account_settings()
    if settings is None:
        main()
    elif not st.user.get("is_logged_in", False):
        st.title("Answer bank")
        st.write("Log in to keep your own copy of the answers.")
        st.caption(PRIVACY)
        st.button("Log in with Google", type="primary", on_click=st.login)
    else:
        # "sub" is Google's permanent ID for this person.
        store = connect(settings["url"], settings["key"])
        main(store=store, user_id=st.user["sub"])


if __name__ == "__main__":
    # Only a server that is closed to other computers may use your own answers.
    if st.get_option("server.address") == "127.0.0.1":
        main(local=True)
    else:
        run_website()
