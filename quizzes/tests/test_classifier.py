"""Tests for the difficulty classifier and the quality checks."""

from io import StringIO

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase

from quizzes.classifier import (
    labelled_questions,
    suggest_difficulty,
    train_model,
)
from quizzes.generator import generate_questions_for_topic
from quizzes.models import Question, Topic
from quizzes.quality import check_question
from quizzes.tests.test_generators import make_topic_with_facts


class ClassifierTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="teacher", password="testpass123"
        )
        self.topic = make_topic_with_facts(self.user)
        generate_questions_for_topic(self.topic, created_by=self.user)

    def test_report_counts_and_accuracy_are_real(self):
        model, vectorizer, report = train_model()
        self.assertEqual(report["total"], Question.objects.count())
        self.assertGreaterEqual(report["total"], 25)
        self.assertEqual(report["train"] + report["test"], report["total"])
        self.assertGreaterEqual(report["accuracy"], 0)
        self.assertLessEqual(report["accuracy"], 1)
        self.assertEqual(sorted(report["levels"]), ["easy", "hard", "medium"])

    def test_suggest_difficulty_returns_a_level(self):
        suggestion = suggest_difficulty("What does a nested loop do?")
        self.assertIn(suggestion, ["easy", "medium", "hard"])

    def test_training_needs_at_least_six_labelled_questions(self):
        Question.objects.all().delete()
        with self.assertRaisesMessage(ValueError, "at least 6"):
            train_model()

    def test_training_needs_two_difficulty_levels(self):
        Question.objects.exclude(difficulty="easy").delete()
        with self.assertRaisesMessage(ValueError, "two difficulty levels"):
            train_model()

    def test_labelled_questions_come_from_the_bank(self):
        data = labelled_questions()
        self.assertEqual(len(data), Question.objects.count())
        self.assertTrue(all(isinstance(text, str) for text, _ in data))

    def test_train_command_prints_the_accuracy(self):
        out = StringIO()
        call_command("train_classifier", stdout=out)
        self.assertIn("Held-out accuracy", out.getvalue())
        self.assertIn("25 labelled questions", out.getvalue())

    def test_train_command_errors_on_an_empty_bank(self):
        Question.objects.all().delete()
        with self.assertRaises(CommandError):
            call_command("train_classifier", stdout=StringIO())


class QualityCheckTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="teacher", password="testpass123"
        )
        self.topic = Topic.objects.create(
            name="Loops", subject="Python", created_by=self.user
        )

    def make_question(self, **kwargs):
        defaults = {
            "topic": self.topic,
            "question_type": Question.TYPE_MCQ,
            "question_text": "What is a for loop?",
            "options": ["Repeats code.", "Stores data.", "Prints text.", "Adds numbers."],
            "correct_answer": "Repeats code.",
            "difficulty": "easy",
            "created_by": self.user,
        }
        defaults.update(kwargs)
        return Question(**defaults)

    def test_clean_question_has_no_warnings(self):
        self.assertEqual(check_question(self.make_question()), [])

    def test_longest_correct_option_is_flagged(self):
        question = self.make_question(
            options=[
                "Repeats a block of code once for each item in a sequence, one by one.",
                "Stores data.",
                "Prints text.",
                "Adds numbers.",
            ],
            correct_answer="Repeats a block of code once for each item in a sequence, one by one.",
        )
        warnings = check_question(question)
        self.assertTrue(any("longest" in w for w in warnings))

    def test_duplicate_options_are_flagged(self):
        question = self.make_question(
            options=["Repeats code.", "Repeats code.", "Prints text.", "Adds numbers."]
        )
        warnings = check_question(question)
        self.assertTrue(any("identical" in w for w in warnings))

    def test_all_of_the_above_is_flagged(self):
        question = self.make_question(
            question_text="Which of these is true? (all of the above may apply)"
        )
        warnings = check_question(question)
        self.assertTrue(any("all of the above" in w for w in warnings))

    def test_missing_correct_answer_is_flagged(self):
        question = self.make_question(correct_answer="")
        warnings = check_question(question)
        self.assertTrue(any("No correct answer" in w for w in warnings))

    def test_correct_answer_outside_the_options_is_flagged(self):
        question = self.make_question(correct_answer="Not listed anywhere")
        warnings = check_question(question)
        self.assertTrue(any("not one of the options" in w for w in warnings))
