"""Forms for topics and facts."""

from django import forms

from .models import Fact, Topic


class TopicForm(forms.ModelForm):
    class Meta:
        model = Topic
        fields = ["name", "subject", "description", "source_text"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "source_text": forms.Textarea(attrs={"rows": 5}),
        }


class FactForm(forms.ModelForm):
    class Meta:
        model = Fact
        fields = ["term", "definition", "example", "difficulty"]
        widgets = {
            "definition": forms.Textarea(attrs={"rows": 3}),
            "example": forms.Textarea(attrs={"rows": 2}),
        }
