import os
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import bank

EXAMPLE_PATH = os.path.join(os.path.dirname(__file__), "answers.example.json")


def find_matches(question, entries):
    """Return up to 3 (score, entry) pairs, best first."""
    if not question.strip():
        raise ValueError("The question is empty.")
    if not entries:
        return []

    texts = [entry["question"] for entry in entries]
    texts.append(question)

    # stop_words skips common words like "why" and "you", so they don't count.
    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        vectors = vectorizer.fit_transform(texts)
    except ValueError:
        # Every text was made of common words only, so nothing can be compared.
        return []

    # The last row is the new question. Compare it to all the other rows.
    scores = cosine_similarity(vectors[-1], vectors[:-1])[0]
    if max(scores) == 0:
        return []

    pairs = list(zip(scores, entries))
    pairs.sort(key=lambda pair: pair[0], reverse=True)
    return pairs[:3]


def main():
    question = " ".join(sys.argv[1:])
    if not question.strip():
        print('Please type a question, like: match_words.py "Why this internship?"')
        return

    entries = bank.load_answers(EXAMPLE_PATH)
    if not entries:
        print("The answer bank is empty, so there is nothing to match.")
        return

    matches = find_matches(question, entries)
    if not matches:
        print("No saved question shares any meaningful words with yours.")
        return

    for score, entry in matches:
        lines = entry["answer"].splitlines() or [""]
        print(f"{score:.2f}  {entry['question']}")
        print(f"      {lines[0]}")


if __name__ == "__main__":
    main()
