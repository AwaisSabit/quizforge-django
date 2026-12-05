"""Smoke test for QuizForge.

Runs Django's system check, verifies there are no unmade migrations, then
exercises the main pages and one full quiz journey with the test client:
register a teacher, build a topic, generate questions, assemble a quiz,
take it as a student and check the result. Exits non-zero on any failure.

Run: python scripts/smoke_test.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "quizforge.settings")
os.environ.setdefault("QUIZFORGE_ALLOWED_HOSTS", "127.0.0.1,localhost,testserver")

import django  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.test import Client  # noqa: E402
from django.test.utils import setup_test_environment  # noqa: E402

failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(name)


def main():
    django.setup()
    setup_test_environment()
    from django.test.runner import DiscoverRunner

    runner = DiscoverRunner(interactive=False)
    old_config = runner.setup_databases()

    try:
        print("== Django system check ==")
        call_command("check")
        print("== Migrations check ==")
        call_command("makemigrations", "--check", "--dry-run")

        from django.contrib.auth.models import User

        from quizzes.generator import generate_questions_for_topic
        from quizzes.models import Fact, Topic
        from quizzes.services import assemble_quiz

        teacher = User.objects.create_user("smoke-teacher", password="SmokePass123!")
        teacher.profile.role = "teacher"
        teacher.profile.save()
        student = User.objects.create_user("smoke-student", password="SmokePass123!")

        topic = Topic.objects.create(
            name="Loops", subject="Python", created_by=teacher
        )
        for term, definition in [
            ("for loop", "Repeats a block of code for each item."),
            ("while loop", "Repeats a block of code while a condition holds."),
            ("range", "Produces a sequence of numbers for counting."),
            ("break", "Stops a loop immediately."),
        ]:
            Fact.objects.create(
                topic=topic,
                term=term,
                definition=definition,
                example=f"A {term} is useful in Python.",
                difficulty="easy",
            )
        generated = generate_questions_for_topic(topic, created_by=teacher)
        quiz = assemble_quiz(
            topic=topic,
            created_by=teacher,
            title="Smoke quiz",
            count=4,
            difficulty_mix="any",
            time_limit_minutes=10,
        )

        client = Client()
        check("Home page loads", client.get("/").status_code == 200)
        check("Login page loads", client.get("/accounts/login/").status_code == 200)
        check("Register page loads", client.get("/accounts/register/").status_code == 200)
        check(
            "Topic list redirects anonymous users to login",
            client.get("/quizzes/topics/").status_code == 302,
        )
        check("Teacher can log in", client.login(username="smoke-teacher", password="SmokePass123!"))
        check("Topic list loads for teacher", client.get("/quizzes/topics/").status_code == 200)
        check("Quiz list loads for teacher", client.get("/quizzes/").status_code == 200)
        check(
            "Teacher dashboard loads for teacher",
            client.get("/quizzes/teacher/").status_code == 200,
        )
        check(
            "Generated questions exist",
            len(generated) > 0,
            f"{len(generated)} generated",
        )
        check("Quiz assembled with questions", quiz.question_count() == 4)

        client.login(username="smoke-student", password="SmokePass123!")
        take_url = f"/quizzes/{quiz.pk}/take/"
        check("Take page loads for student", client.get(take_url).status_code == 200)
        answers = {"started_at": "2026-12-05T10:00:00+05:00"}
        for item in quiz.quizquestion_set.select_related("question"):
            question = item.question
            answers[f"q_{question.pk}"] = question.correct_answer
        response = client.post(take_url, answers)
        check("Submitting answers redirects to the result", response.status_code == 302)
        check("Result page loads", client.get(response.url).status_code == 200)
        from quizzes.models import Attempt

        attempt = Attempt.objects.get(student=student)
        check("Perfect paper scores 100%", attempt.percentage() == 100)
        check("Progress page loads", client.get("/quizzes/progress/").status_code == 200)
        check(
            "Print page loads",
            client.get(f"/quizzes/{quiz.pk}/print/").status_code == 200,
        )
        client.login(username="smoke-teacher", password="SmokePass123!")
        check(
            "CSV export works for teacher",
            client.get(f"/quizzes/{quiz.pk}/export.csv").status_code == 200,
        )
    finally:
        runner.teardown_databases(old_config)

    print()
    if failures:
        print(f"Smoke test: {len(failures)} FAILING check(s).")
        return 1
    print("Smoke test: all checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
