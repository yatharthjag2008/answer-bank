import sys

import bank
import match_meaning
import match_words


def show(name, matches):
    print(f"--- {name} ---")
    if not matches:
        print("No matches.")
    for score, entry in matches:
        print(f"{score:.2f}  {entry['question']}")


def main():
    question = " ".join(sys.argv[1:])
    if not question.strip():
        print('Please type a question, like: compare.py "Why this internship?"')
        return

    entries = bank.load_answers(match_words.EXAMPLE_PATH)
    if not entries:
        print("The answer bank is empty, so there is nothing to match.")
        return

    show("Words", match_words.find_matches(question, entries))
    show("Meaning", match_meaning.find_matches(question, entries))


if __name__ == "__main__":
    main()
