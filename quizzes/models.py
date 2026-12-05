"""Models for topics, facts and the question bank."""

from django.contrib.auth.models import User
from django.db import models

DIFFICULTY_CHOICES = [
    ("easy", "Easy"),
    ("medium", "Medium"),
    ("hard", "Hard"),
]


class Topic(models.Model):
    """A subject area a teacher wants to quiz students on."""

    name = models.CharField(max_length=200)
    subject = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    source_text = models.TextField(
        blank=True,
        help_text="Optional source text the topic is based on.",
    )
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="topics"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class Fact(models.Model):
    """One key fact inside a topic: a term, what it means, and an example."""

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="facts")
    term = models.CharField(max_length=200)
    definition = models.TextField()
    example = models.TextField(
        blank=True,
        help_text="An example sentence that uses the term.",
    )
    difficulty = models.CharField(
        max_length=10, choices=DIFFICULTY_CHOICES, default="medium"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["term"]

    def __str__(self):
        return f"{self.term} ({self.topic.name})"
