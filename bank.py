import json
import os
from datetime import date

DEFAULT_PATH = "private/answers.json"


def load_answers(path=DEFAULT_PATH):
    # A missing file means no answers yet. A broken file raises an error,
    # so we never save over it with an empty list.
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_answers(answers, path=DEFAULT_PATH):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    # Write a temporary file first, then swap it in with one step.
    # If the program crashes while writing, the old file is untouched.
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(answers, file, indent=2)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temp_path, path)


# shortcut: two programs adding at the same moment can drop one entry,
# add file locking if this ever runs in more than one place at once.
def add_answer(question, answer, tags, path=DEFAULT_PATH):
    answers = load_answers(path)

    highest_id = 0
    for entry in answers:
        highest_id = max(highest_id, entry["id"])

    new_entry = {
        "id": highest_id + 1,
        "question": question,
        "answer": answer,
        "tags": tags,
        "word_count": len(answer.split()),
        "date": date.today().isoformat(),
    }
    answers.append(new_entry)
    save_answers(answers, path)
    return new_entry
