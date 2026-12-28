import os

import streamlit as st

import bank
import match_meaning

FOLDER = os.path.dirname(os.path.abspath(__file__))
CUTOFF = 0.3750  # The "Meaning" cutoff in results.md.


def private_path(folder):
    return os.path.join(folder, "private", "answers.json")


def answers_path(folder, local):
    """The file to read: your own answers if you have any, else the examples."""
    if local and os.path.exists(private_path(folder)):
        return private_path(folder)
    return os.path.join(folder, "answers.example.json")


def save_new_answer(folder):
    """Runs when the Save button is pressed. Always writes to the private file."""
    question = st.session_state.new_question.strip()
    answer = st.session_state.new_answer.strip()
    if not question or not answer:
        st.session_state.message = (st.error, "Type both a question and an answer.")
        return

    tags = [tag.strip() for tag in st.session_state.new_tags.split(",") if tag.strip()]
    bank.add_answer(question, answer, tags, private_path(folder))

    # Empty the boxes only after a successful save, so nothing typed is lost.
    st.session_state.new_question = ""
    st.session_state.new_answer = ""
    st.session_state.new_tags = ""
    st.session_state.message = (st.success, "Saved to private/answers.json.")


def show_matches(question, entries):
    if not entries:
        st.info("No saved answers yet. Add one below.")
        return

    # Streamlit keeps this result, so the model is only loaded once.
    st.cache_resource(match_meaning.get_model)()
    matches = match_meaning.find_matches(question, entries)

    if matches[0][0] < CUTOFF:
        st.error("No good match")
    st.warning("Check that the answer fits. The matcher often misses questions you have no answer for.")

    for score, entry in matches:
        with st.container(border=True):
            st.text(entry["question"])
            st.caption(f"Score: {score:.4f}")
            # st.code shows a copy button in its top right corner.
            st.code(entry["answer"], language=None, wrap_lines=True)


def main(folder=FOLDER, local=False):
    # Without "local" this is the public demo: example answers only, no saving.
    st.title("Answer bank")

    path = answers_path(folder, local)
    if not local:
        st.info("Demo: the answers are made up, and saving is turned off.")
    st.caption(f"Using {os.path.basename(path)}. Hover over an answer to see its copy button.")

    question = st.text_area("Paste a question")
    st.button("Find matches")
    if question.strip():
        show_matches(question, bank.load_answers(path))

    if not local:
        return

    st.header("Save a new answer")
    with st.form("new_entry"):
        st.text_input("Question", key="new_question")
        st.text_area("Answer", key="new_answer")
        st.text_input("Tags (separate with commas)", key="new_tags")
        st.form_submit_button("Save", on_click=save_new_answer, args=(folder,))

    if "message" in st.session_state:
        show, text = st.session_state.pop("message")
        show(text)


if __name__ == "__main__":
    # Only a server that is closed to other computers may use your own answers.
    main(local=st.get_option("server.address") == "127.0.0.1")
