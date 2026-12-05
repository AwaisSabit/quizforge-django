"""Tests for taking a quiz, marking, results and progress pages."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from quizzes.generator import generate_questions_for_topic
from quizzes.models import Attempt, Question, Topic
from quizzes.services import assemble_quiz, submit_attempt
from quizzes.tests.test_generators import FACTS, make_topic_with_facts


def make_users():
    teacher = User.objects.create_user(username="teacher", password="testpass123")
    teacher.profile.role = "teacher"
    teacher.profile.save()
    student = User.objects.create_user(username="student", password="testpass123")
    return teacher, student


class TakeQuizTests(TestCase):
    def setUp(self):
        self.teacher, self.student = make_users()
        self.topic = make_topic_with_facts(self.teacher)
        generate_questions_for_topic(self.topic, created_by=self.teacher)
        self.quiz = assemble_quiz(
            topic=self.topic,
            created_by=self.teacher,
            title="Loops quiz",
            count=5,
            difficulty_mix="any",
            time_limit_minutes=30,
        )
        self.questions = list(
            self.quiz.quizquestion_set.select_related("question").order_by("order")
        )
        self.take_url = reverse("take_quiz", args=[self.quiz.pk])

    def answers_for(self, correct=True):
        answers = {}
        for item in self.questions:
            question = item.question
            if correct:
                answers[f"q_{question.pk}"] = question.correct_answer
            else:
                wrong = next(
                    option
                    for option in question.options
                    if option != question.correct_answer
                )
                answers[f"q_{question.pk}"] = wrong
        answers["started_at"] = timezone.now().isoformat()
        return answers

    def test_take_page_needs_login(self):
        response = self.client.get(self.take_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_take_page_shows_timer_and_questions(self):
        self.client.login(username="student", password="testpass123")
        response = self.client.get(self.take_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Time left")
        self.assertContains(response, self.questions[0].question.question_text)

    def test_perfect_paper_scores_100_percent(self):
        self.client.login(username="student", password="testpass123")
        response = self.client.post(self.take_url, self.answers_for(correct=True))
        attempt = Attempt.objects.get(student=self.student)
        self.assertEqual(attempt.score, 5)
        self.assertEqual(attempt.total_questions, 5)
        self.assertEqual(attempt.percentage(), 100)
        self.assertRedirects(response, reverse("attempt_result", args=[attempt.pk]))

    def test_all_wrong_paper_scores_zero(self):
        self.client.login(username="student", password="testpass123")
        self.client.post(self.take_url, self.answers_for(correct=False))
        attempt = Attempt.objects.get(student=self.student)
        self.assertEqual(attempt.score, 0)
        self.assertEqual(attempt.percentage(), 0)

    def test_skipped_question_counts_as_wrong(self):
        self.client.login(username="student", password="testpass123")
        answers = self.answers_for(correct=True)
        skipped = self.questions[0].question
        answers.pop(f"q_{skipped.pk}")
        self.client.post(self.take_url, answers)
        attempt = Attempt.objects.get(student=self.student)
        self.assertEqual(attempt.score, 4)
        skipped_answer = attempt.answers.get(question=skipped)
        self.assertFalse(skipped_answer.is_correct)
        self.assertEqual(skipped_answer.given_answer, "")

    def test_code_output_marking_is_case_sensitive(self):
        from quizzes.models import QuizQuestion

        code_question = Question.objects.create(
            topic=self.topic,
            question_type=Question.TYPE_CODE,
            question_text="What does this code print?",
            code="print('Hi')",
            options=["Hi", "hi", "HI", "Hello"],
            correct_answer="Hi",
            created_by=self.teacher,
        )
        QuizQuestion.objects.create(
            quiz=self.quiz, question=code_question, order=5
        )
        attempt = submit_attempt(
            self.quiz,
            self.student,
            {str(code_question.pk): "hi"},
        )
        answer = attempt.answers.get(question=code_question)
        self.assertFalse(answer.is_correct)

    def test_submit_attempt_records_time_taken(self):
        started = timezone.now() - timezone.timedelta(seconds=90)
        attempt = submit_attempt(
            self.quiz, self.student, {}, started_at=started
        )
        self.assertEqual(attempt.score, 0)
        self.assertGreaterEqual(attempt.time_taken_seconds, 90)
        self.assertLess(attempt.time_taken_seconds, 600)

    def test_result_page_shows_per_question_feedback(self):
        self.client.login(username="student", password="testpass123")
        self.client.post(self.take_url, self.answers_for(correct=False))
        attempt = Attempt.objects.get(student=self.student)
        response = self.client.get(reverse("attempt_result", args=[attempt.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "0 out of 5")
        self.assertContains(response, "Wrong")

    def test_progress_page_lists_attempt_history(self):
        self.client.login(username="student", password="testpass123")
        self.client.post(self.take_url, self.answers_for(correct=True))
        response = self.client.get(reverse("my_progress"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Loops quiz")
        self.assertContains(response, "100%")

    def test_teacher_dashboard_blocks_students(self):
        self.client.login(username="student", password="testpass123")
        response = self.client.get(reverse("teacher_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_teacher_dashboard_loads_for_teachers(self):
        self.client.login(username="teacher", password="testpass123")
        response = self.client.get(reverse("teacher_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Loops quiz")
