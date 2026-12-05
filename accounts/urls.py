"""URLs for the accounts app."""

from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.QuizForgeLoginView.as_view(), name="login"),
    path("logout/", views.QuizForgeLogoutView.as_view(), name="logout"),
]
