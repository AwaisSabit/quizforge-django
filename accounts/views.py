"""Views for registration, login and logout."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render

from .forms import RegistrationForm


def register(request):
    """Create an account, pick a role, and log straight in."""
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to QuizForge, {user.username}!")
            return redirect("home")
    else:
        form = RegistrationForm()
    return render(request, "accounts/register.html", {"form": form})


class QuizForgeLoginView(LoginView):
    template_name = "accounts/login.html"


class QuizForgeLogoutView(LogoutView):
    pass
