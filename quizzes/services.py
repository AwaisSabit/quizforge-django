"""Quiz assembly: pick questions from a topic's bank into a quiz."""

import random
from datetime import timedelta

from django.utils import timezone

from .marking import mark_answer
from .models import Attempt, AttemptAnswer, Quiz, QuizQuestion

DIFFICULTY_MIX_CHOICES = [
    ("any", "Any difficulty"),
    ("easy", "Easy only"),
    ("medium", "Medium only"),
    ("hard", "Hard only"),
    ("balanced", "Balanced mix (easy, medium, hard)"),
]


def pick_questions(pool, count, difficulty_mix, rng=None):
    """Pick ``count`` questions from ``pool`` by difficulty mix.

    "balanced" takes questions round-robin from easy, medium and hard,
    and fills any shortfall from whatever is left. Returns fewer than
    ``count`` when the pool is too small.
    """
    rng = rng or random
    pool = list(pool)
    rng.shuffle(pool)
    if difficulty_mix in ("easy", "medium", "hard"):
        pool = [q for q in pool if q.difficulty == difficulty_mix]
        return pool[:count]
    if difficulty_mix == "balanced":
        by_level = {
            level: [q for q in pool if q.difficulty == level]
            for level in ("easy", "medium", "hard")
        }
        picked = []
        while len(picked) < count:
            added = False
            for level in ("easy", "medium", "hard"):
                if len(picked) >= count:
                    break
                if by_level[level]:
                    picked.append(by_level[level].pop(0))
                    added = True
            if not added:
                break
        return picked
    return pool[:count]


def assemble_quiz(topic, created_by, title, count, difficulty_mix, time_limit_minutes, rng=None):
    """Assemble a quiz from a topic's bank questions and save it.

    Raises ValueError when the topic has no questions at all.
    """
    pool = list(topic.questions.all())
    if not pool:
        raise ValueError("This topic has no questions yet.")
    picked = pick_questions(pool, count, difficulty_mix, rng=rng)
    quiz = Quiz.objects.create(
        topic=topic,
        title=title,
        time_limit_minutes=time_limit_minutes,
        created_by=created_by,
    )
    for order, question in enumerate(picked):
        QuizQuestion.objects.create(quiz=quiz, question=question, order=order)
    return quiz


def submit_attempt(quiz, student, answers, started_at=None):
    """Record a finished attempt: store answers, mark them, score it.

    ``answers`` maps question id (as a string) to the given answer text.
    Returns the saved Attempt.
    """
    ordered = list(
        quiz.quizquestion_set.select_related("question").order_by("order")
    )
    attempt = Attempt.objects.create(
        quiz=quiz,
        student=student,
        total_questions=len(ordered),
    )
    score = 0
    for item in ordered:
        question = item.question
        given = answers.get(str(question.pk), "")
        correct = mark_answer(question, given)
        AttemptAnswer.objects.create(
            attempt=attempt,
            question=question,
            given_answer=given,
            is_correct=correct,
        )
        if correct:
            score += 1
    attempt.score = score
    attempt.submitted_at = timezone.now()
    if started_at is not None:
        elapsed = (attempt.submitted_at - started_at).total_seconds()
        attempt.time_taken_seconds = max(0, int(elapsed))
    attempt.save()
    return attempt
