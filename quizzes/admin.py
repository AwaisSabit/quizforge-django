"""Admin for the quizzes app."""

from django.contrib import admin

from .models import Attempt, Fact, PracticeProgram, Question, Quiz, QuizQuestion, Topic


class FactInline(admin.TabularInline):
    model = Fact
    extra = 0


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name", "subject", "created_by", "created_at")
    list_filter = ("subject",)
    search_fields = ("name", "subject")
    inlines = [FactInline]


@admin.register(Fact)
class FactAdmin(admin.ModelAdmin):
    list_display = ("term", "topic", "difficulty")
    list_filter = ("difficulty", "topic")
    search_fields = ("term", "definition")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("question_text", "topic", "question_type", "difficulty", "source")
    list_filter = ("question_type", "difficulty", "source", "topic")
    search_fields = ("question_text",)


class QuizQuestionInline(admin.TabularInline):
    model = QuizQuestion
    extra = 0


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "time_limit_minutes", "created_by", "created_at")
    list_filter = ("topic",)
    search_fields = ("title",)
    inlines = [QuizQuestionInline]


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("quiz", "student", "score", "total_questions", "submitted_at")
    list_filter = ("quiz",)
    search_fields = ("student__username",)


@admin.register(PracticeProgram)
class PracticeProgramAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "difficulty", "created_by")
    list_filter = ("difficulty", "topic")
    search_fields = ("title", "prompt")
