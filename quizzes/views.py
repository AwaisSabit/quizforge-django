"""Views for topics and facts."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import teacher_required
from .forms import (
    CodeQuestionForm,
    FactForm,
    PracticeProgramForm,
    QuestionForm,
    QuizForm,
    TopicForm,
)
from .generator import generate_questions_for_topic
from .models import Attempt, Question, Quiz, Topic
from .outline import build_lesson_outline
from .services import assemble_quiz, submit_attempt


@login_required
def topic_list(request):
    """All topics, newest first."""
    topics = Topic.objects.select_related("created_by").prefetch_related("facts")
    return render(request, "quizzes/topic_list.html", {"topics": topics})


@login_required
def topic_detail(request, pk):
    """One topic with its facts."""
    topic = get_object_or_404(Topic.objects.prefetch_related("facts"), pk=pk)
    return render(request, "quizzes/topic_detail.html", {"topic": topic})


@teacher_required
def topic_create(request):
    """A teacher creates a new topic."""
    if request.method == "POST":
        form = TopicForm(request.POST)
        if form.is_valid():
            topic = form.save(commit=False)
            topic.created_by = request.user
            topic.save()
            messages.success(request, f"Topic '{topic.name}' created. Now add some facts.")
            return redirect("topic_detail", pk=topic.pk)
    else:
        form = TopicForm()
    return render(request, "quizzes/topic_form.html", {"form": form})


@teacher_required
def fact_add(request, pk):
    """A teacher adds one fact to a topic."""
    topic = get_object_or_404(Topic, pk=pk)
    if request.method == "POST":
        form = FactForm(request.POST)
        if form.is_valid():
            fact = form.save(commit=False)
            fact.topic = topic
            fact.save()
            messages.success(request, f"Fact '{fact.term}' added.")
            return redirect("topic_detail", pk=topic.pk)
    else:
        form = FactForm()
    return render(
        request, "quizzes/fact_form.html", {"form": form, "topic": topic}
    )


@login_required
def question_list(request, pk):
    """The question bank for one topic."""
    from .classifier import suggest_difficulty
    from .quality import check_question

    topic = get_object_or_404(Topic.objects.prefetch_related("questions"), pk=pk)
    questions = topic.questions.all()
    rows = []
    for question in questions:
        suggested = suggest_difficulty(question.question_text)
        if suggested == question.difficulty:
            suggested = None
        rows.append(
            {
                "question": question,
                "suggested": suggested,
                "warnings": check_question(question),
            }
        )
    return render(
        request,
        "quizzes/question_list.html",
        {"topic": topic, "rows": rows},
    )


@teacher_required
def question_add(request, pk):
    """A teacher writes one question for the bank."""
    topic = get_object_or_404(Topic, pk=pk)
    if request.method == "POST":
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.save(commit=False)
            question.topic = topic
            question.created_by = request.user
            question.save()
            messages.success(request, "Question added to the bank.")
            return redirect("question_list", pk=topic.pk)
    else:
        form = QuestionForm()
    return render(
        request,
        "quizzes/question_form.html",
        {"form": form, "topic": topic},
    )


@teacher_required
def question_add_code(request, pk):
    """A teacher writes a code-output question for the bank."""
    topic = get_object_or_404(Topic, pk=pk)
    if request.method == "POST":
        form = CodeQuestionForm(request.POST)
        if form.is_valid():
            question = form.build_question(topic, created_by=request.user)
            question.save()
            messages.success(request, "Code-output question added to the bank.")
            return redirect("question_list", pk=topic.pk)
    else:
        form = CodeQuestionForm()
    return render(
        request,
        "quizzes/question_code_form.html",
        {"form": form, "topic": topic},
    )


@login_required
def lesson_outline(request, pk):
    """A printable lesson outline built from a topic's facts."""
    topic = get_object_or_404(Topic.objects.prefetch_related("facts"), pk=pk)
    outline = build_lesson_outline(topic)
    return render(request, "quizzes/lesson_outline.html", {"outline": outline})


@login_required
def quiz_list(request):
    """All quizzes, newest first."""
    quizzes = Quiz.objects.select_related("topic", "created_by")
    return render(request, "quizzes/quiz_list.html", {"quizzes": quizzes})


@login_required
def quiz_detail(request, pk):
    """One quiz with its questions in order."""
    quiz = get_object_or_404(
        Quiz.objects.select_related("topic").prefetch_related("questions"), pk=pk
    )
    ordered = quiz.quizquestion_set.select_related("question").order_by("order")
    return render(
        request,
        "quizzes/quiz_detail.html",
        {"quiz": quiz, "ordered": ordered},
    )


@teacher_required
def quiz_create(request):
    """A teacher assembles a quiz from a topic's bank."""
    if request.method == "POST":
        form = QuizForm(request.POST)
        if form.is_valid():
            try:
                quiz = assemble_quiz(
                    topic=form.cleaned_data["topic"],
                    created_by=request.user,
                    title=form.cleaned_data["title"],
                    count=form.cleaned_data["question_count"],
                    difficulty_mix=form.cleaned_data["difficulty_mix"],
                    time_limit_minutes=form.cleaned_data["time_limit_minutes"],
                )
            except ValueError as exc:
                messages.error(request, str(exc))
                return render(request, "quizzes/quiz_form.html", {"form": form})
            messages.success(
                request,
                f"Quiz '{quiz.title}' assembled with {quiz.question_count()} questions.",
            )
            return redirect("quiz_detail", pk=quiz.pk)
    else:
        form = QuizForm()
    return render(request, "quizzes/quiz_form.html", {"form": form})


@login_required
def take_quiz(request, pk):
    """Take a quiz: all questions on one page with a countdown timer."""
    from django.utils import timezone

    quiz = get_object_or_404(
        Quiz.objects.select_related("topic"), pk=pk
    )
    ordered = list(
        quiz.quizquestion_set.select_related("question").order_by("order")
    )
    if request.method == "POST":
        answers = {
            key[2:]: value
            for key, value in request.POST.items()
            if key.startswith("q_")
        }
        started_raw = request.POST.get("started_at", "")
        try:
            started_at = timezone.datetime.fromisoformat(started_raw)
        except ValueError:
            started_at = None
        attempt = submit_attempt(quiz, request.user, answers, started_at=started_at)
        messages.success(
            request,
            f"You scored {attempt.score} out of {attempt.total_questions}.",
        )
        return redirect("attempt_result", pk=attempt.pk)
    return render(
        request,
        "quizzes/take_quiz.html",
        {
            "quiz": quiz,
            "ordered": ordered,
            "time_limit_seconds": quiz.time_limit_minutes * 60,
            "started_at": timezone.now().isoformat(),
        },
    )


@login_required
def attempt_result(request, pk):
    """One attempt with its score and per-question answers."""
    from .models import Attempt

    attempt = get_object_or_404(
        Attempt.objects.select_related("quiz", "student")
        .prefetch_related("answers__question"),
        pk=pk,
    )
    if attempt.student != request.user and not request.user.profile.is_teacher:
        from django.core.exceptions import PermissionDenied

        raise PermissionDenied("This attempt is not yours.")
    return render(request, "quizzes/attempt_result.html", {"attempt": attempt})


@teacher_required
def teacher_dashboard(request):
    """Class results for the teacher: per-quiz averages and hard questions."""
    from django.db.models import Avg, Count

    from .marking import hardest_questions, question_success_rate

    quizzes = Quiz.objects.filter(created_by=request.user).prefetch_related(
        "attempts"
    )
    quiz_rows = []
    for quiz in quizzes:
        attempts = quiz.attempts.filter(submitted_at__isnull=False)
        stats = attempts.aggregate(
            average_score=Avg("score"),
            average_total=Avg("total_questions"),
            completions=Count("id"),
        )
        total = stats["average_total"] or 0
        average = stats["average_score"] or 0
        quiz_rows.append(
            {
                "quiz": quiz,
                "average_percent": round(100 * average / total) if total else 0,
                "completions": stats["completions"],
            }
        )
    hardest = []
    for quiz in quizzes:
        for question in hardest_questions(quiz, limit=5):
            rate = question_success_rate(question)
            hardest.append(
                {
                    "question": question,
                    "quiz": quiz,
                    "success_rate": round(rate * 100) if rate is not None else None,
                }
            )
    hardest.sort(key=lambda row: row["success_rate"] if row["success_rate"] is not None else 100)
    return render(
        request,
        "quizzes/teacher_dashboard.html",
        {
            "quiz_rows": quiz_rows,
            "hardest": hardest[:10],
            "topic_count": Topic.objects.filter(created_by=request.user).count(),
            "question_count": Question.objects.filter(created_by=request.user).count(),
        },
    )


@login_required
def quiz_print(request, pk):
    """A print-friendly quiz page: questions with room to write answers."""
    quiz = get_object_or_404(
        Quiz.objects.select_related("topic"), pk=pk
    )
    ordered = quiz.quizquestion_set.select_related("question").order_by("order")
    return render(
        request,
        "quizzes/quiz_print.html",
        {"quiz": quiz, "ordered": ordered},
    )


@teacher_required
def quiz_export_csv(request, pk):
    """Download a quiz's attempts as a CSV file."""
    import csv

    from django.http import HttpResponse

    quiz = get_object_or_404(Quiz, pk=pk)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="quiz-{quiz.pk}-results.csv"'
    )
    writer = csv.writer(response)
    writer.writerow(
        ["Student", "Submitted", "Score", "Total", "Percentage", "Time taken (seconds)"]
    )
    for attempt in quiz.attempts.select_related("student").order_by("submitted_at"):
        writer.writerow(
            [
                attempt.student.username,
                attempt.submitted_at,
                attempt.score,
                attempt.total_questions,
                attempt.percentage(),
                attempt.time_taken_seconds,
            ]
        )
    return response


@login_required
def practice_list(request):
    """Practice programs, optionally filtered by topic."""
    topic_id = request.GET.get("topic")
    programs = PracticeProgram.objects.select_related("topic", "created_by")
    if topic_id:
        programs = programs.filter(topic_id=topic_id)
    topics = Topic.objects.all()
    return render(
        request,
        "quizzes/practice_list.html",
        {"programs": programs, "topics": topics, "selected_topic": topic_id},
    )


@login_required
def practice_detail(request, pk):
    """One practice program; the solution stays hidden until revealed."""
    program = get_object_or_404(
        PracticeProgram.objects.select_related("topic"), pk=pk
    )
    return render(request, "quizzes/practice_detail.html", {"program": program})


@teacher_required
def practice_add(request):
    """A teacher writes a practice program with its solution."""
    if request.method == "POST":
        form = PracticeProgramForm(request.POST)
        if form.is_valid():
            program = form.save(commit=False)
            program.created_by = request.user
            program.save()
            messages.success(request, f"Practice program '{program.title}' added.")
            return redirect("practice_detail", pk=program.pk)
    else:
        form = PracticeProgramForm()
    return render(request, "quizzes/practice_form.html", {"form": form})


@login_required
def my_progress(request):
    """A student's history: attempts, average per topic, best per quiz."""
    from django.db.models import Avg, Count, Max

    attempts = (
        Attempt.objects.filter(student=request.user)
        .select_related("quiz", "quiz__topic")
        .order_by("-started_at")
    )
    per_topic = (
        attempts.values("quiz__topic__name")
        .annotate(
            average=Avg("score"),
            total=Avg("total_questions"),
            count=Count("id"),
        )
        .order_by("quiz__topic__name")
    )
    topic_averages = []
    for row in per_topic:
        total = row["total"] or 0
        average = row["average"] or 0
        topic_averages.append(
            {
                "topic": row["quiz__topic__name"],
                "average_percent": round(100 * average / total) if total else 0,
                "attempts": row["count"],
            }
        )
    best_per_quiz = (
        attempts.values("quiz__title")
        .annotate(best=Max("score"), total=Max("total_questions"))
        .order_by("quiz__title")
    )
    best_scores = [
        {
            "quiz": row["quiz__title"],
            "best_percent": round(100 * (row["best"] or 0) / (row["total"] or 1)),
        }
        for row in best_per_quiz
    ]
    questions_attempted = sum(
        attempt.answers.count() for attempt in attempts
    )
    return render(
        request,
        "quizzes/progress.html",
        {
            "attempts": attempts,
            "topic_averages": topic_averages,
            "best_scores": best_scores,
            "questions_attempted": questions_attempted,
        },
    )


@teacher_required
def generate_questions(request, pk):
    """Generate questions from a topic's facts and save them to the bank."""
    topic = get_object_or_404(Topic, pk=pk)
    if request.method != "POST":
        return redirect("question_list", pk=topic.pk)
    created = generate_questions_for_topic(topic, created_by=request.user)
    if created:
        messages.success(
            request, f"Generated {len(created)} questions for '{topic.name}'."
        )
    else:
        messages.warning(
            request,
            "Could not generate questions — a topic needs at least 4 facts.",
        )
    return redirect("question_list", pk=topic.pk)
