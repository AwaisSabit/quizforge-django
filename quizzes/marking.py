"""Auto-marking: score attempts and work out how hard questions are.

Marking is exact: an answer is right only when it matches the stored
correct answer (whitespace trimmed; code output is case-sensitive).
"""

from .models import AttemptAnswer


def mark_answer(question, given):
    """True when the given answer is correct. A blank answer is wrong."""
    if given is None or str(given).strip() == "":
        return False
    return question.check_answer(given)


def mark_attempt(attempt):
    """Re-mark every stored answer in an attempt and update its score."""
    score = 0
    for answer in attempt.answers.select_related("question"):
        answer.is_correct = mark_answer(answer.question, answer.given_answer)
        answer.save(update_fields=["is_correct"])
        if answer.is_correct:
            score += 1
    attempt.score = score
    attempt.total_questions = attempt.answers.count()
    attempt.save(update_fields=["score", "total_questions"])
    return attempt


def question_success_rate(question):
    """Share of attempts that answered this question correctly (0 to 1).

    Returns None when nobody has answered it yet.
    """
    answers = AttemptAnswer.objects.filter(question=question)
    total = answers.count()
    if total == 0:
        return None
    correct = answers.filter(is_correct=True).count()
    return correct / total


def hardest_questions(quiz, limit=5):
    """The quiz's questions with the lowest success rate first."""
    from .models import Question

    questions = list(quiz.questions.all())
    scored = []
    for question in questions:
        rate = question_success_rate(question)
        scored.append((question, rate if rate is not None else 1.0))
    scored.sort(key=lambda item: item[1])
    return [question for question, _ in scored[:limit]]
