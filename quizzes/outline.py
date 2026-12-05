"""Lesson outline generation from a topic's facts.

Template-based: objectives, key points, a small practice set and a
summary, all built from the facts the teacher supplied.
"""

from .generator import generate_blanks, generate_mcqs


def build_lesson_outline(topic):
    """Build a structured lesson outline for a topic.

    Returns a dict with:
    - objectives: one learning objective per fact term
    - key_points: each fact with term, definition and example
    - practice: up to 3 generated questions (unsaved)
    - summary: one short paragraph naming the key terms
    """
    facts = list(topic.facts.all())
    objectives = [f"Explain what {fact.term} means." for fact in facts]
    key_points = [
        {"term": fact.term, "definition": fact.definition, "example": fact.example}
        for fact in facts
    ]
    practice = (generate_mcqs(topic) + generate_blanks(topic))[:3]
    terms = ", ".join(fact.term for fact in facts)
    summary = (
        f"In this lesson we covered {topic.name}: {terms}. "
        "Students should now be able to explain each term, use it in an "
        "example, and answer questions about it."
        if terms
        else f"This lesson covers {topic.name}."
    )
    return {
        "topic": topic,
        "objectives": objectives,
        "key_points": key_points,
        "practice": practice,
        "summary": summary,
    }
