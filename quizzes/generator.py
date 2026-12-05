"""Question generation from topic facts.

Everything here is rule-based: questions are built from facts the teacher
supplied. There is no language model and no internet call.

Distractors always come from other facts in the SAME topic, so they are
plausible and on-topic, and the correct answer never appears twice.
"""

import random
import re

from .models import Question

MIN_FACTS = 4


def _pick_distractors(pool, correct, count=3, rng=None):
    """Pick ``count`` distinct items from ``pool`` that are not ``correct``."""
    rng = rng or random
    candidates = [item for item in dict.fromkeys(pool) if item != correct]
    rng.shuffle(candidates)
    return candidates[:count]


def generate_mcqs(topic, rng=None):
    """Build MCQ questions from a topic's facts.

    Two kinds per fact:
    - definition question: "What is <term>?" (options are definitions)
    - term-recall question: "Which term means: <definition>?" (options are terms)

    Returns a list of unsaved Question objects. Returns an empty list when
    the topic has fewer than 4 facts, because 3 distinct distractors are
    impossible then.
    """
    rng = rng or random
    facts = list(topic.facts.all())
    if len(facts) < MIN_FACTS:
        return []

    definitions = [fact.definition for fact in facts]
    terms = [fact.term for fact in facts]
    questions = []

    for fact in facts:
        distractors = _pick_distractors(definitions, fact.definition, rng=rng)
        if len(distractors) < 3:
            continue
        options = distractors + [fact.definition]
        rng.shuffle(options)
        questions.append(
            Question(
                topic=topic,
                question_type=Question.TYPE_MCQ,
                question_text=f"What is {fact.term}?",
                options=options,
                correct_answer=fact.definition,
                difficulty=fact.difficulty,
                source=Question.SOURCE_GENERATED,
            )
        )

        term_distractors = _pick_distractors(terms, fact.term, rng=rng)
        if len(term_distractors) < 3:
            continue
        options = term_distractors + [fact.term]
        rng.shuffle(options)
        questions.append(
            Question(
                topic=topic,
                question_type=Question.TYPE_MCQ,
                question_text=f"Which term means: {fact.definition}",
                options=options,
                correct_answer=fact.term,
                difficulty=fact.difficulty,
                source=Question.SOURCE_GENERATED,
            )
        )

    return questions


def generate_blanks(topic, rng=None):
    """Build fill-in-the-blank questions from a topic's facts.

    The fact's example sentence has its term replaced by a blank, and the
    student picks the missing term from the term itself plus 3 sibling
    terms. A fact is skipped when its term does not appear in its example
    sentence.
    """
    rng = rng or random
    facts = list(topic.facts.all())
    if len(facts) < MIN_FACTS:
        return []

    terms = [fact.term for fact in facts]
    questions = []

    for fact in facts:
        if not fact.example:
            continue
        pattern = re.compile(re.escape(fact.term), re.IGNORECASE)
        if not pattern.search(fact.example):
            continue
        blanked = pattern.sub("____", fact.example, count=1)
        distractors = _pick_distractors(terms, fact.term, rng=rng)
        if len(distractors) < 3:
            continue
        options = distractors + [fact.term]
        rng.shuffle(options)
        questions.append(
            Question(
                topic=topic,
                question_type=Question.TYPE_BLANK,
                question_text=f"Fill in the blank: {blanked}",
                options=options,
                correct_answer=fact.term,
                difficulty=fact.difficulty,
                source=Question.SOURCE_GENERATED,
            )
        )

    return questions


def generate_true_false(topic, rng=None):
    """Build true/false questions from a topic's facts.

    A true statement pairs a fact's term with its own definition. A false
    statement pairs the same definition with a DIFFERENT fact's term. The
    correct answer ("True" or "False") is stored with the question.
    """
    rng = rng or random
    facts = list(topic.facts.all())
    if len(facts) < MIN_FACTS:
        return []

    terms = [fact.term for fact in facts]
    questions = []

    for fact in facts:
        questions.append(
            Question(
                topic=topic,
                question_type=Question.TYPE_TRUE_FALSE,
                question_text=f"True or false: {fact.term} — {fact.definition}",
                options=["True", "False"],
                correct_answer="True",
                difficulty=fact.difficulty,
                source=Question.SOURCE_GENERATED,
            )
        )
        other_terms = [term for term in terms if term != fact.term]
        if not other_terms:
            continue
        wrong_term = rng.choice(other_terms)
        questions.append(
            Question(
                topic=topic,
                question_type=Question.TYPE_TRUE_FALSE,
                question_text=f"True or false: {wrong_term} — {fact.definition}",
                options=["True", "False"],
                correct_answer="False",
                difficulty=fact.difficulty,
                source=Question.SOURCE_GENERATED,
            )
        )

    return questions


def generate_questions_for_topic(topic, created_by, rng=None):
    """Generate and save every question type for a topic.

    Returns the list of saved Question objects. More generators are added
    by later commits; this function grows with them.
    """
    generated = []
    generated.extend(generate_mcqs(topic, rng=rng))
    generated.extend(generate_blanks(topic, rng=rng))
    generated.extend(generate_true_false(topic, rng=rng))
    for question in generated:
        question.created_by = created_by
        question.save()
    return generated
