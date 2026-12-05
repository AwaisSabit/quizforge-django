"""Admin for the quizzes app."""

from django.contrib import admin

from .models import Fact, Topic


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
