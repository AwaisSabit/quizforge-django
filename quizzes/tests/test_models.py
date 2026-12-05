"""Model tests for topics, facts, questions, quizzes and attempts."""

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase

from quizzes.models import (
    Attempt,
    Fact,
    PracticeProgram,
    Question,
    Quiz,
    QuizQuestion,
    Topic,
)


def make_user(username):
    return User.objects.create_user(username=username, password="testpass123")


def make_topic(user, name="Loops"):
    return Topic.objects.create(
        name=name, subject="Python", description="About loops", created_by=user
    )


def make_fact(topic, term="for loop", definition="Repeats code.", difficulty="easy"):
    return Fact.objects.create(
        topic=topic,
        term=term,
        definition=definition,
        example=f"A {term} repeats things.",
        difficulty=difficulty,
    )


class TopicFactTests(TestCase):
    def test_topic_and_fact_strings(self):
        user = make_user("teacher")
        topic = make_topic(user)
        fact = make_fact(topic)
        self.assertEqual(str(topic), "Loops")
        self.assertIn("for loop", str(fact))
        self.assertEqual(topic.facts.count(), 1)

    def test_fact_defaults_to_medium(self):
        user = make_user("teacher")
        topic = make_topic(user)
        fact = Fact.objects.create(
            topic=topic, term="range", definition="Makes numbers."
        )
        self.assertEqual(fact.difficulty, "medium")


class QuestionTests(TestCase):
    def setUp(self):
        self.user = make_user("teacher")
        self.topic = make_topic(self.user)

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
        return Question.objects.create(**defaults)

    def test_check_answer_matches_exactly(self):
        question = self.make_question()
        self.assertTrue(question.check_answer("Repeats code."))
        self.assertFalse(question.check_answer("Stores data."))

    def test_check_answer_trims_whitespace(self):
        question = self.make_question()
        self.assertTrue(question.check_answer("  Repeats code.  "))

    def test_check_answer_blank_or_none_is_wrong(self):
        question = self.make_question()
        self.assertFalse(question.check_answer(""))
        self.assertFalse(question.check_answer(None))

    def test_code_output_answer_is_case_sensitive(self):
        question = self.make_question(
            question_type=Question.TYPE_CODE,
            question_text="What does this code print?",
            code="print('Hi')",
            options=["Hi", "hi", "HI", "Hello"],
            correct_answer="Hi",
        )
        self.assertTrue(question.check_answer("Hi"))
        self.assertFalse(question.check_answer("hi"))

    def test_correct_answer_must_be_one_of_the_options(self):
        question = self.make_question(correct_answer="Not in the list")
        with self.assertRaises(ValidationError):
            question.clean()


class QuizTests(TestCase):
    def test_quiz_orders_its_questions(self):
        user = make_user("teacher")
        topic = make_topic(user)
        quiz = Quiz.objects.create(
            topic=topic, title="Test quiz", time_limit_minutes=15, created_by=user
        )
        first = Question.objects.create(
            topic=topic,
            question_type=Question.TYPE_TRUE_FALSE,
            question_text="True or false: loops repeat.",
            options=["True", "False"],
            correct_answer="True",
            created_by=user,
        )
        second = Question.objects.create(
            topic=topic,
            question_type=Question.TYPE_TRUE_FALSE,
            question_text="True or false: loops store data.",
            options=["True", "False"],
            correct_answer="False",
            created_by=user,
        )
        QuizQuestion.objects.create(quiz=quiz, question=second, order=1)
        QuizQuestion.objects.create(quiz=quiz, question=first, order=0)
        ordered = [item.question for item in quiz.quizquestion_set.all()]
        self.assertEqual(ordered, [first, second])
        self.assertEqual(quiz.question_count(), 2)


class AttemptTests(TestCase):
    def test_percentage(self):
        user = make_user("teacher")
        student = make_user("student")
        topic = make_topic(user)
        quiz = Quiz.objects.create(
            topic=topic, title="Test quiz", time_limit_minutes=15, created_by=user
        )
        attempt = Attempt.objects.create(
            quiz=quiz, student=student, score=8, total_questions=10
        )
        self.assertEqual(attempt.percentage(), 80)

    def test_percentage_with_no_questions_is_zero(self):
        user = make_user("teacher")
        student = make_user("student")
        topic = make_topic(user)
        quiz = Quiz.objects.create(
            topic=topic, title="Test quiz", time_limit_minutes=15, created_by=user
        )
        attempt = Attempt.objects.create(quiz=quiz, student=student, score=0)
        self.assertEqual(attempt.percentage(), 0)


class PracticeProgramTests(TestCase):
    def test_program_string_and_fields(self):
        user = make_user("teacher")
        topic = make_topic(user)
        program = PracticeProgram.objects.create(
            topic=topic,
            title="Print numbers 1 to 10",
            prompt="Print the numbers from 1 to 10.",
            solution_code="for n in range(1, 11):\n    print(n)",
            difficulty="easy",
            created_by=user,
        )
        self.assertEqual(str(program), "Print numbers 1 to 10")
        self.assertEqual(program.topic, topic)
