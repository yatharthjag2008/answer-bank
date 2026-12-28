import csv
import os

import bank

FOLDER = os.path.dirname(os.path.abspath(__file__))
ANSWERS_PATH = os.path.join(FOLDER, "answers.example.json")
QUESTIONS_PATH = os.path.join(FOLDER, "test_questions.csv")
RESULTS_PATH = os.path.join(FOLDER, "results.md")


def load_questions(path, entries):
    """Return a list of (question, expected) rows. expected is an id or "none"."""
    ids = [entry["id"] for entry in entries]
    rows = []
    seen = set()
    problems = []

    # utf-8-sig also reads files saved by Excel, which adds a hidden first character.
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["question", "correct_id"]:
            raise ValueError('The first line must be "question,correct_id".')

        for row in reader:
            line = f"Line {reader.line_num}"
            question = (row["question"] or "").strip()
            label = (row["correct_id"] or "").strip().lower()

            # DictReader puts extra columns under the key None.
            if None in row:
                problems.append(f'{line}: too many columns. Put "quotes" around a question with a comma.')
                continue
            if not question:
                problems.append(f"{line}: the question is missing.")
            elif question.lower() in seen:
                problems.append(f"{line}: duplicate question: {question}")
            seen.add(question.lower())

            expected = "none"
            if label != "none":
                if label.isdecimal() and int(label) in ids:
                    expected = int(label)
                else:
                    problems.append(f'{line}: "{label}" is not an id in the answers file or "none".')

            rows.append((question, expected))

    if not problems and len(rows) < 2:
        problems.append("Add at least 2 questions, so both halves have one.")
    if problems:
        raise ValueError("\n".join(problems))
    return rows


def split_rows(rows):
    """1st, 3rd, 5th... are for tuning. 2nd, 4th, 6th... are for testing."""
    return rows[0::2], rows[1::2]


def run_matcher(find_matches, rows, entries):
    """Ask the matcher once per row. Return (question, expected, matches) results."""
    results = []
    for question, expected in rows:
        matches = [(float(score), entry["id"]) for score, entry in find_matches(question, entries)]
        results.append((question, expected, matches))
    return results


def ids_above(matches, cutoff):
    return [entry_id for score, entry_id in matches if score >= cutoff]


def pick_answer(matches, cutoff):
    ids = ids_above(matches, cutoff)
    if ids:
        return ids[0]
    return "none"


def count_right(results, cutoff):
    right = 0
    for question, expected, matches in results:
        if pick_answer(matches, cutoff) == expected:
            right += 1
    return right


def choose_cutoff(results):
    """Return the cutoff that gets the most rows right. Ties go to the lowest."""
    scores = sorted({matches[0][0] for question, expected, matches in results if matches})

    # Try 0, halfway between each pair of neighboring scores, and above them all.
    cutoffs = [0.0]
    for low, high in zip(scores, scores[1:]):
        cutoffs.append((low + high) / 2)
    if scores:
        cutoffs.append(scores[-1] + 0.01)

    # max keeps the first of equally good cutoffs, and the list goes low to high.
    return max(cutoffs, key=lambda cutoff: count_right(results, cutoff))


def score_results(results, cutoff):
    """Return (right, total) pairs for each measure."""
    answerable = [result for result in results if result[1] != "none"]
    unanswerable = [result for result in results if result[1] == "none"]

    in_top_3 = 0
    for question, expected, matches in answerable:
        if expected in ids_above(matches, cutoff):
            in_top_3 += 1

    return {
        "Overall right": (count_right(results, cutoff), len(results)),
        "Right answer first": (count_right(answerable, cutoff), len(answerable)),
        "Right answer in top 3": (in_top_3, len(answerable)),
        '"none" correctly rejected': (count_right(unanswerable, cutoff), len(unanswerable)),
    }


def format_count(right, total):
    if total == 0:
        return "0 of 0 (no such questions)"
    return f"{right} of {total} ({100 * right / total:.0f}%)"


def describe(answer, entries):
    for entry in entries:
        if entry["id"] == answer:
            return f"{answer} ({entry['question']})"
    return "none"


def list_mistakes(results, cutoff, entries):
    lines = []
    for question, expected, matches in results:
        picked = pick_answer(matches, cutoff)
        if picked == expected:
            continue
        if not matches:
            score = "no score, the matcher returned nothing"
        elif picked == "none":
            score = f"{matches[0][0]:.4f}, below the cutoff, for {describe(matches[0][1], entries)}"
        else:
            score = f"{matches[0][0]:.4f}"
        lines.append(f"- Question: {question}")
        lines.append(f"  - Expected: {describe(expected, entries)}")
        lines.append(f"  - Picked: {describe(picked, entries)}")
        lines.append(f"  - Score: {score}")
    return lines or ["None."]


def make_report(rows, entries, matchers):
    tuning, test = split_rows(rows)
    lines = [
        "# Matcher evaluation",
        "",
        f"Questions used: {len(rows)} ({len(tuning)} tuning, {len(test)} test).",
        "",
        "Each cutoff was chosen on the tuning half only. All numbers and mistakes below",
        "are from the test half. A match scoring below the cutoff is not counted,",
        "including in the top 3.",
    ]

    for name, find_matches in matchers.items():
        cutoff = choose_cutoff(run_matcher(find_matches, tuning, entries))
        results = run_matcher(find_matches, test, entries)

        lines += ["", f"## {name}", "", f"Cutoff: {cutoff:.4f}", ""]
        for measure, (right, total) in score_results(results, cutoff).items():
            lines.append(f"- {measure}: {format_count(right, total)}")
        lines += ["", "### Mistakes", ""]
        lines += list_mistakes(results, cutoff, entries)

    return "\n".join(lines) + "\n"


def main(questions_path=QUESTIONS_PATH, results_path=RESULTS_PATH):
    # Imported here so the tests don't have to load the model library.
    import match_meaning
    import match_words

    entries = bank.load_answers(ANSWERS_PATH)
    try:
        rows = load_questions(questions_path, entries)
    except (OSError, ValueError) as error:
        print(f"Can't use {questions_path}:\n{error}")
        return

    matchers = {"Words": match_words.find_matches, "Meaning": match_meaning.find_matches}
    report = make_report(rows, entries, matchers)
    with open(results_path, "w", encoding="utf-8") as file:
        file.write(report)
    print(report)


if __name__ == "__main__":
    main()
