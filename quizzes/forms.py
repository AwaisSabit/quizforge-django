"""Forms for topics and facts."""

from django import forms

from .models import Fact, PracticeProgram, Question, Topic
from .services import DIFFICULTY_MIX_CHOICES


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


class CodeQuestionForm(forms.Form):
    """A teacher writes a Python code-output question.

    The snippet is never executed by the app — the teacher supplies the
    correct output and three wrong outputs, and students pick one.
    """

    question_text = forms.CharField(
        label="Question",
        initial="What does this code print?",
        widget=forms.Textarea(attrs={"rows": 2}),
    )
    code = forms.CharField(
        label="Python code",
        widget=forms.Textarea(attrs={"rows": 6, "class": "font-monospace"}),
    )
    correct_output = forms.CharField(
        label="Correct output",
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Exactly what the code prints.",
    )
    wrong_output_1 = forms.CharField(label="Wrong output 1", widget=forms.Textarea(attrs={"rows": 2}))
    wrong_output_2 = forms.CharField(label="Wrong output 2", widget=forms.Textarea(attrs={"rows": 2}))
    wrong_output_3 = forms.CharField(label="Wrong output 3", widget=forms.Textarea(attrs={"rows": 2}))
    difficulty = forms.ChoiceField(choices=Question._meta.get_field("difficulty").choices)

    def build_question(self, topic, created_by):
        """Return an unsaved code-output Question with shuffled options."""
        import random

        options = [
            self.cleaned_data["correct_output"].strip(),
            self.cleaned_data["wrong_output_1"].strip(),
            self.cleaned_data["wrong_output_2"].strip(),
            self.cleaned_data["wrong_output_3"].strip(),
        ]
        random.shuffle(options)
        return Question(
            topic=topic,
            question_type=Question.TYPE_CODE,
            question_text=self.cleaned_data["question_text"].strip(),
            code=self.cleaned_data["code"],
            options=options,
            correct_answer=self.cleaned_data["correct_output"].strip(),
            difficulty=self.cleaned_data["difficulty"],
            source=Question.SOURCE_BANK,
            created_by=created_by,
        )


class QuizForm(forms.Form):
    """Assemble a quiz: pick a topic, size, difficulty mix and time limit."""

    title = forms.CharField(max_length=200)
    topic = forms.ModelChoiceField(queryset=Topic.objects.all())
    question_count = forms.IntegerField(min_value=1, max_value=50, initial=10)
    difficulty_mix = forms.ChoiceField(choices=DIFFICULTY_MIX_CHOICES, initial="any")
    time_limit_minutes = forms.IntegerField(
        min_value=1, max_value=180, initial=30, label="Time limit (minutes)"
    )


class PracticeProgramForm(forms.ModelForm):
    class Meta:
        model = PracticeProgram
        fields = ["topic", "title", "prompt", "solution_code", "difficulty"]
        widgets = {
            "prompt": forms.Textarea(attrs={"rows": 3}),
            "solution_code": forms.Textarea(
                attrs={"rows": 8, "class": "font-monospace"}
            ),
        }
