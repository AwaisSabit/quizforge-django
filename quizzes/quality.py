"""Rule-based quality checks for weak questions.

These are warnings, not blocks: a flagged question still works, but the
teacher should look at it before using it in a quiz.
"""

LONGEST_OPTION_RATIO = 1.5
SUSPECT_PHRASES = ("all of the above", "none of the above")


def check_question(question):
    """Return a list of warnings for a question (empty when it looks fine)."""
    warnings = []
    options = list(question.options or [])

    if not (question.correct_answer or "").strip():
        warnings.append("No correct answer stored.")
    elif options and question.correct_answer not in options:
        warnings.append("The correct answer is not one of the options.")

    lowered = [str(option).strip().lower() for option in options]
    if len(set(lowered)) != len(lowered):
        warnings.append("Two options are identical.")

    text = (question.question_text or "").lower()
    for phrase in SUSPECT_PHRASES:
        if phrase in text:
            warnings.append(f"Contains '{phrase}' — students can guess it.")
            break

    if options and question.correct_answer in options:
        lengths = sorted((len(str(o)) for o in options), reverse=True)
        correct_len = len(str(question.correct_answer))
        if len(lengths) > 1 and correct_len == lengths[0]:
            if correct_len >= LONGEST_OPTION_RATIO * lengths[1]:
                warnings.append(
                    "The correct option is by far the longest — a giveaway."
                )

    return warnings


def check_bank(topic):
    """Map question id to its warnings for every question in a topic."""
    return {
        question.pk: check_question(question)
        for question in topic.questions.all()
    }
