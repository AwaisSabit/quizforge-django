"""Seed demo data: demo users, a Loops topic, a quiz and practice programs."""

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from quizzes.generator import generate_questions_for_topic
from quizzes.models import Fact, PracticeProgram, Topic
from quizzes.services import assemble_quiz

DEMO_PASSWORD = "DemoPass123!"

LOOPS_FACTS = [
    (
        "for loop",
        "Repeats a block of code once for each item in a sequence.",
        "A for loop prints every name in the list, one by one.",
        "easy",
    ),
    (
        "while loop",
        "Repeats a block of code for as long as a condition stays true.",
        "A while loop keeps asking for the password until the user types it correctly.",
        "medium",
    ),
    (
        "range",
        "A built-in function that produces a sequence of numbers, often used to repeat something a set number of times.",
        "Use range(5) to repeat a task five times.",
        "easy",
    ),
    (
        "break",
        "A statement that stops a loop immediately and jumps out of it.",
        "Use break to stop the loop as soon as you find what you are looking for.",
        "medium",
    ),
    (
        "continue",
        "A statement that skips the rest of the current round of a loop and starts the next round.",
        "Use continue to skip the even numbers and only print the odd ones.",
        "medium",
    ),
    (
        "nested loop",
        "A loop placed inside another loop, so the inner loop runs fully for every round of the outer loop.",
        "A nested loop prints a table by looping over rows and, inside each row, over columns.",
        "hard",
    ),
    (
        "infinite loop",
        "A loop that never stops because its condition never becomes false.",
        "An infinite loop keeps printing forever because its condition is always true.",
        "hard",
    ),
    (
        "enumerate",
        "A built-in function that gives you both the position and the value of each item while looping.",
        "Use enumerate to print each student's name together with their number in the list.",
        "hard",
    ),
]

PRACTICE_PROGRAMS = [
    (
        "Print numbers 1 to 10",
        "Write a program that prints the numbers from 1 to 10, one per line.",
        "for number in range(1, 11):\n    print(number)",
        "easy",
    ),
    (
        "Find the largest of three numbers",
        "Ask the user for three numbers and print the largest one.",
        'first = int(input("First number: "))\n'
        'second = int(input("Second number: "))\n'
        'third = int(input("Third number: "))\n'
        "print(max(first, second, third))",
        "medium",
    ),
    (
        "Count vowels in a word",
        "Ask the user for a word and print how many vowels (a, e, i, o, u) it has.",
        'word = input("Enter a word: ").lower()\n'
        "count = 0\n"
        "for letter in word:\n"
        '    if letter in "aeiou":\n'
        "        count += 1\n"
        "print(count)",
        "medium",
    ),
]


class Command(BaseCommand):
    help = "Create demo users, a Loops topic, a generated quiz and practice programs."

    def handle(self, *args, **options):
        teacher, _ = User.objects.get_or_create(username="demo-teacher")
        teacher.set_password(DEMO_PASSWORD)
        teacher.email = "teacher@example.com"
        teacher.save()
        teacher.profile.role = "teacher"
        teacher.profile.save()

        student, _ = User.objects.get_or_create(username="demo-student")
        student.set_password(DEMO_PASSWORD)
        student.email = "student@example.com"
        student.save()
        student.profile.role = "student"
        student.profile.save()

        Topic.objects.filter(name="Loops").delete()
        topic = Topic.objects.create(
            name="Loops",
            subject="Python",
            description="Python loops: for, while, range, break, continue and more.",
            created_by=teacher,
        )
        for term, definition, example, difficulty in LOOPS_FACTS:
            Fact.objects.create(
                topic=topic,
                term=term,
                definition=definition,
                example=example,
                difficulty=difficulty,
            )
        generated = generate_questions_for_topic(topic, created_by=teacher)
        quiz = assemble_quiz(
            topic=topic,
            created_by=teacher,
            title="Loops — quick quiz",
            count=10,
            difficulty_mix="balanced",
            time_limit_minutes=20,
        )
        for title, prompt, solution, difficulty in PRACTICE_PROGRAMS:
            PracticeProgram.objects.get_or_create(
                topic=topic,
                title=title,
                defaults={
                    "prompt": prompt,
                    "solution_code": solution,
                    "difficulty": difficulty,
                    "created_by": teacher,
                },
            )
        self.stdout.write(
            f"Demo ready: topic 'Loops' with {len(LOOPS_FACTS)} facts, "
            f"{len(generated)} generated questions, quiz '{quiz.title}' "
            f"with {quiz.question_count()} questions, "
            f"{len(PRACTICE_PROGRAMS)} practice programs."
        )
        self.stdout.write("Teacher login: demo-teacher / DemoPass123!")
        self.stdout.write("Student login: demo-student / DemoPass123!")
