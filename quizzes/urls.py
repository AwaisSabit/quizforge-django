"""URLs for the quizzes app."""

from django.urls import path

from . import views

urlpatterns = [
    path("topics/", views.topic_list, name="topic_list"),
    path("topics/new/", views.topic_create, name="topic_create"),
    path("topics/<int:pk>/", views.topic_detail, name="topic_detail"),
    path("topics/<int:pk>/facts/new/", views.fact_add, name="fact_add"),
    path("topics/<int:pk>/questions/", views.question_list, name="question_list"),
    path("topics/<int:pk>/questions/new/", views.question_add, name="question_add"),
    path("topics/<int:pk>/questions/code/", views.question_add_code, name="question_add_code"),
    path("topics/<int:pk>/generate/", views.generate_questions, name="generate_questions"),
    path("topics/<int:pk>/outline/", views.lesson_outline, name="lesson_outline"),
    path("", views.quiz_list, name="quiz_list"),
    path("new/", views.quiz_create, name="quiz_create"),
    path("progress/", views.my_progress, name="my_progress"),
    path("teacher/", views.teacher_dashboard, name="teacher_dashboard"),
    path("<int:pk>/", views.quiz_detail, name="quiz_detail"),
    path("<int:pk>/print/", views.quiz_print, name="quiz_print"),
    path("<int:pk>/export.csv", views.quiz_export_csv, name="quiz_export_csv"),
    path("<int:pk>/take/", views.take_quiz, name="take_quiz"),
    path("attempts/<int:pk>/", views.attempt_result, name="attempt_result"),
    path("practice/", views.practice_list, name="practice_list"),
    path("practice/new/", views.practice_add, name="practice_add"),
    path("practice/<int:pk>/", views.practice_detail, name="practice_detail"),
]
