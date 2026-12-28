from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# The model is loaded the first time it is needed, then reused.
model = None


def get_model():
    global model
    if model is None:
        model = SentenceTransformer("all-MiniLM-L6-v2")
    return model


def find_matches(question, entries):
    """Return up to 3 (score, entry) pairs, best first."""
    if not question.strip():
        raise ValueError("The question is empty.")
    if not entries:
        return []

    texts = [entry["question"] for entry in entries]
    texts.append(question)

    # Each text becomes a list of numbers. Similar meanings give similar numbers.
    vectors = get_model().encode(texts)

    # The last row is the new question. Compare it to all the other rows.
    scores = cosine_similarity(vectors[-1:], vectors[:-1])[0]

    pairs = list(zip(scores, entries))
    pairs.sort(key=lambda pair: pair[0], reverse=True)
    return pairs[:3]
