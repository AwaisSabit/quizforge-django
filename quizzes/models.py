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


class Question(models.Model):
    """One question in the bank, written by a teacher or generated from facts.

    How answers are stored:
    - MCQ and fill-in-the-blank: ``options`` holds the choices, and
      ``correct_answer`` holds the exact text of the right option.
    - True/false: ``options`` is ["True", "False"] and ``correct_answer``
      is "True" or "False".
    - Code-output: ``code`` holds the snippet, ``options`` holds four
      possible outputs, and ``correct_answer`` holds the real output.
    """

    TYPE_MCQ = "mcq"
    TYPE_BLANK = "blank"
    TYPE_TRUE_FALSE = "tf"
    TYPE_CODE = "code"
    TYPE_CHOICES = [
        (TYPE_MCQ, "Multiple choice"),
        (TYPE_BLANK, "Fill in the blank"),
        (TYPE_TRUE_FALSE, "True or false"),
        (TYPE_CODE, "Code output"),
    ]

    SOURCE_BANK = "bank"
    SOURCE_GENERATED = "generated"
    SOURCE_CHOICES = [
        (SOURCE_BANK, "Teacher-written"),
        (SOURCE_GENERATED, "Generated"),
    ]

    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="questions"
    )
    question_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    question_text = models.TextField()
    code = models.TextField(blank=True, help_text="Code snippet, for code-output questions.")
    options = models.JSONField(default=list, blank=True)
    correct_answer = models.TextField()
    difficulty = models.CharField(
        max_length=10, choices=DIFFICULTY_CHOICES, default="medium"
    )
    source = models.CharField(
        max_length=10, choices=SOURCE_CHOICES, default=SOURCE_BANK
    )
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="questions"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_question_type_display()}: {self.question_text[:60]}"

    def check_answer(self, given):
        """True when the given answer matches the stored correct answer.

        Comparison is stripped of surrounding whitespace. Code-output
        answers are case-sensitive, because code output is.
        """
        if given is None:
            return False
        return str(given).strip() == str(self.correct_answer).strip()

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.correct_answer not in self.options and self.options:
            raise ValidationError(
                "The correct answer must be one of the options."
            )


class Quiz(models.Model):
    """A quiz assembled from a topic's question bank."""

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="quizzes")
    title = models.CharField(max_length=200)
    time_limit_minutes = models.PositiveIntegerField(default=30)
    questions = models.ManyToManyField(
        Question, through="QuizQuestion", related_name="quizzes"
    )
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="quizzes"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def question_count(self):
        return self.questions.count()


class QuizQuestion(models.Model):
    """One question inside a quiz, kept in a fixed order."""

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]
        unique_together = [("quiz", "question")]

    def __str__(self):
        return f"{self.quiz.title} — Q{self.order + 1}"


class Attempt(models.Model):
    """One student's run through a quiz."""

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="attempts"
    )
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.PositiveIntegerField(null=True, blank=True)
    total_questions = models.PositiveIntegerField(default=0)
    time_taken_seconds = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.student.username} — {self.quiz.title}"

    def percentage(self):
        if not self.total_questions:
            return 0
        return round(100 * (self.score or 0) / self.total_questions)


class AttemptAnswer(models.Model):
    """One answer inside an attempt."""

    attempt = models.ForeignKey(
        Attempt, on_delete=models.CASCADE, related_name="answers"
    )
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    given_answer = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)

    class Meta:
        unique_together = [("attempt", "question")]

    def __str__(self):
        return f"{self.attempt} — {self.question.question_text[:40]}"


class PracticeProgram(models.Model):
    """A practice program: a prompt to solve, with the solution hidden.

    Students try it first and reveal the solution after attempting.
    """

    topic = models.ForeignKey(
        Topic, on_delete=models.CASCADE, related_name="practice_programs"
    )
    title = models.CharField(max_length=200)
    prompt = models.TextField()
    solution_code = models.TextField()
    difficulty = models.CharField(
        max_length=10, choices=DIFFICULTY_CHOICES, default="medium"
    )
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="practice_programs"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
