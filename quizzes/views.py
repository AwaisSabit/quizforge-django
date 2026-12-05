"""Views for topics and facts."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import teacher_required
from .forms import CodeQuestionForm, FactForm, QuestionForm, TopicForm
from .generator import generate_questions_for_topic
from .models import Question, Topic
from .outline import build_lesson_outline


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
    topic = get_object_or_404(Topic.objects.prefetch_related("questions"), pk=pk)
    questions = topic.questions.all()
    return render(
        request,
        "quizzes/question_list.html",
        {"topic": topic, "questions": questions},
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
