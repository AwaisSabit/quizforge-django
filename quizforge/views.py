"""Views for the QuizForge project itself."""

from django.shortcuts import render


def home(request):
    """Home page: what QuizForge is and where to start."""
    return render(request, "home.html")
