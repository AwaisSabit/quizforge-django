"""Forms for topics and facts."""

from django import forms

from .models import Fact, Question, Topic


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


class QuestionForm(forms.ModelForm):
    """A teacher writes one question for the bank.

    Options are entered one per line; the correct answer must match one
    of the option lines exactly.
    """

    options_text = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}),
        label="Options (one per line)",
        help_text="For true/false questions, use two lines: True and False.",
    )

    class Meta:
        model = Question
        fields = [
            "question_type",
            "question_text",
            "code",
            "options_text",
            "correct_answer",
            "difficulty",
        ]
        widgets = {
            "question_text": forms.Textarea(attrs={"rows": 3}),
            "code": forms.Textarea(attrs={"rows": 5}),
        }

    def clean(self):
        cleaned = super().clean()
        raw = cleaned.get("options_text", "")
        options = [line.strip() for line in raw.splitlines() if line.strip()]
        cleaned["options"] = options
        correct = cleaned.get("correct_answer", "").strip()
        if options and correct not in options:
            self.add_error(
                "correct_answer",
                "The correct answer must match one of the options exactly.",
            )
        return cleaned

    def save(self, commit=True):
        question = super().save(commit=False)
        question.options = self.cleaned_data["options"]
        if commit:
            question.save()
        return question
