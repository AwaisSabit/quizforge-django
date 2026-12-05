"""Generator tests: MCQs, blanks, true/false and the 4-fact guard."""

import random

from django.contrib.auth.models import User
from django.test import TestCase

from quizzes.generator import (
    generate_blanks,
    generate_mcqs,
    generate_questions_for_topic,
    generate_true_false,
)
from quizzes.models import Fact, Question, Topic
from quizzes.outline import build_lesson_outline
from quizzes.services import assemble_quiz

FACTS = [
    (
        "for loop",
        "Repeats a block of code once for each item in a sequence.",
        "A for loop prints every name in the list.",
        "easy",
    ),
    (
        "while loop",
        "Repeats a block of code while a condition stays true.",
        "A while loop keeps asking until the answer is right.",
        "easy",
    ),
    (
        "range",
        "Produces a sequence of numbers for counting.",
        "Use range(3) to count to three.",
        "medium",
    ),
    (
        "break",
        "Stops a loop immediately.",
        "Use break to stop the loop early.",
        "medium",
    ),
    (
        "continue",
        "Skips to the next round of a loop.",
        "Use continue to skip this round.",
        "hard",
    ),
]


def make_topic_with_facts(user, facts=FACTS, name="Loops"):
    topic = Topic.objects.create(name=name, subject="Python", created_by=user)
    for term, definition, example, difficulty in facts:
        Fact.objects.create(
            topic=topic,
            term=term,
            definition=definition,
            example=example,
            difficulty=difficulty,
        )
    return topic


class GeneratorTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="teacher", password="testpass123"
        )
        self.topic = make_topic_with_facts(self.user)
        self.rng = random.Random(42)

    def assert_well_formed_options(self, question):
        self.assertEqual(len(question.options), 4)
        self.assertEqual(len(set(question.options)), 4)
        self.assertIn(question.correct_answer, question.options)
        self.assertEqual(
            question.options.count(question.correct_answer),
            1,
            "The correct answer must not appear twice.",
        )

    def test_mcqs_have_one_correct_option_and_no_duplicates(self):
        mcqs = generate_mcqs(self.topic, rng=self.rng)
        self.assertEqual(len(mcqs), 10)  # 2 per fact
        for question in mcqs:
            self.assertEqual(question.question_type, Question.TYPE_MCQ)
            self.assert_well_formed_options(question)

    def test_mcqs_cover_both_kinds(self):
        mcqs = generate_mcqs(self.topic, rng=self.rng)
        definition_questions = [q for q in mcqs if q.question_text.startswith("What is")]
        recall_questions = [q for q in mcqs if q.question_text.startswith("Which term means")]
        self.assertEqual(len(definition_questions), 5)
        self.assertEqual(len(recall_questions), 5)
        # Distractors come from the same topic, so they are on-topic.
        first = definition_questions[0]
        self.assertIn("Repeats a block of code once for each item in a sequence.", first.options)

    def test_blanks_blank_the_term(self):
        blanks = generate_blanks(self.topic, rng=self.rng)
        self.assertEqual(len(blanks), 5)
        for question in blanks:
            self.assertEqual(question.question_type, Question.TYPE_BLANK)
            self.assertIn("____", question.question_text)
            self.assertNotIn(question.correct_answer, question.question_text)
            self.assert_well_formed_options(question)

    def test_blank_skips_facts_whose_example_lacks_the_term(self):
        Fact.objects.create(
            topic=self.topic,
            term="pass",
            definition="Does nothing, a placeholder.",
            example="Sometimes you need a placeholder.",
            difficulty="easy",
        )
        blanks = generate_blanks(self.topic, rng=self.rng)
        terms = [q.correct_answer for q in blanks]
        self.assertNotIn("pass", terms)

    def test_true_false_statements_are_labelled_correctly(self):
        statements = generate_true_false(self.topic, rng=self.rng)
        self.assertEqual(len(statements), 10)
        true_ones = [q for q in statements if q.correct_answer == "True"]
        false_ones = [q for q in statements if q.correct_answer == "False"]
        self.assertEqual(len(true_ones), 5)
        self.assertEqual(len(false_ones), 5)
        for question in statements:
            self.assertEqual(question.options, ["True", "False"])
        # A false statement pairs the definition with a different term.
        false_q = false_ones[0]
        term = false_q.question_text.split("—")[0].replace("True or false:", "").strip()
        definition = false_q.question_text.split("—", 1)[1].strip()
        owner = Fact.objects.get(topic=self.topic, definition=definition)
        self.assertNotEqual(term, owner.term)

    def test_generation_refuses_a_topic_with_fewer_than_four_facts(self):
        small = Topic.objects.create(name="Tiny", subject="Python", created_by=self.user)
        for term, definition, example, difficulty in FACTS[:3]:
            Fact.objects.create(
                topic=small,
                term=term,
                definition=definition,
                example=example,
                difficulty=difficulty,
            )
        self.assertEqual(generate_mcqs(small, rng=self.rng), [])
        self.assertEqual(generate_blanks(small, rng=self.rng), [])
        self.assertEqual(generate_true_false(small, rng=self.rng), [])
        self.assertEqual(
            generate_questions_for_topic(small, created_by=self.user), []
        )

    def test_assembly_raises_when_a_topic_has_no_questions(self):
        empty = Topic.objects.create(name="Empty", subject="Python", created_by=self.user)
        with self.assertRaisesMessage(ValueError, "no questions"):
            assemble_quiz(
                topic=empty,
                created_by=self.user,
                title="Empty quiz",
                count=5,
                difficulty_mix="any",
                time_limit_minutes=10,
            )

    def test_lesson_outline_covers_every_fact(self):
        outline = build_lesson_outline(self.topic)
        self.assertEqual(len(outline["objectives"]), 5)
        self.assertEqual(len(outline["key_points"]), 5)
        self.assertLessEqual(len(outline["practice"]), 3)
        self.assertIn("for loop", outline["summary"])
