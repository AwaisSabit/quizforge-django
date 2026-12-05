"""Views for topics and facts."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import teacher_required
from .forms import FactForm, TopicForm
from .models import Topic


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
