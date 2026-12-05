# QuizForge — AI Quiz Maker for teachers

Type a topic and its key facts, and QuizForge builds the quiz: multiple-choice,
fill-in-the-blank, true or false, and Python code-output questions. It marks
student answers automatically, tracks progress, and even suggests how hard a
question is with a small scikit-learn model trained on your own question bank.

Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

## What it does

- **Topics and facts** — a teacher creates a topic and lists its key facts:
  a term, its definition, an example sentence, and a difficulty.
- **Question generation (rule-based)** — from a topic's facts:
  - **MCQ**: "What is *term*?" (definitions as options) and "Which term
    means: *definition*?" (terms as options). Distractors come from other
    facts in the same topic, so they are plausible and on-topic.
  - **Fill in the blank**: the term is blanked out of its example sentence.
  - **True or false**: a fact's own definition is true; the same definition
    attached to another fact's term is false.
  - A topic needs at least 4 facts before anything can be generated.
- **Code-output questions** — for Python topics, the teacher enters a short
  snippet, its correct output and three wrong outputs. The app never runs
  code: no `exec`, no `eval`, no subprocess.
- **Lesson outlines** — objectives, key points, a practice set and a summary,
  built from the topic's facts. Printable.
- **Quizzes** — the teacher picks a topic, how many questions, a difficulty
  mix (any / easy / medium / hard / balanced) and a time limit. Questions are
  shuffled and stored in order.
- **Taking a quiz** — all questions on one page with a JavaScript countdown
  timer that auto-submits when time runs out.
- **Auto-marking** — MCQ, blank and true/false are marked exactly against the
  stored answer; code-output answers are compared stripped and case-sensitive.
  Every attempt stores answers, score and time taken.
- **Difficulty classifier** — TF-IDF + Logistic Regression (scikit-learn, no
  torch) trained on the question bank's labelled questions. It only *suggests*
  a difficulty; the teacher can override it. Train it with
  `python manage.py train_classifier`.
- **Quality checks** — the question bank flags weak questions: the correct
  option is by far the longest, two options are identical, "all of the above"
  or "none of the above" appears, or no correct answer is stored. Warnings,
  not blocks.
- **Progress and dashboards** — students see attempt history, average score
  per topic and best score per quiz. Teachers see per-quiz averages,
  completion counts and the hardest questions (lowest success rate first).
- **Export** — a print-friendly quiz page and CSV export of a quiz's results.
- **Practice programs** — teacher-written programs with a prompt and a
  solution that stays hidden until the student reveals it.

## Stack

- Python 3.12, Django 5.1, SQLite by default (Postgres via `DATABASE_URL`)
- Bootstrap 5 for the pages
- scikit-learn for the difficulty classifier (TF-IDF + Logistic Regression)

## Install

Requires Python 3.11 or newer.

```bash
git clone https://github.com/AwaisSabit/quizforge-django.git
cd quizforge-django
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then set a real secret key
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Then open http://127.0.0.1:8000.

Demo logins (dev only, password `DemoPass123!`):

- Teacher: `demo-teacher`
- Student: `demo-student`

The seed creates a Python topic, **Loops**, with 8 facts, 40 generated
questions, a 10-question quiz and 3 practice programs.

## Useful commands

```bash
python manage.py seed_demo            # demo users, Loops topic, quiz, programs
python manage.py train_classifier     # train the difficulty classifier, print accuracy
python manage.py test                 # run the test suite
python scripts/smoke_test.py          # system check + full quiz journey
python scripts/security_review.py     # production security review
```

## Configuration

All settings come from environment variables (see `.env.example`):

- `QUIZFORGE_SECRET_KEY` — set a long random value in production
- `QUIZFORGE_DEBUG` — `1` for development, `0` in production
- `QUIZFORGE_ALLOWED_HOSTS` — comma-separated hostnames
- `QUIZFORGE_DATABASE_URL` — optional Postgres URL, e.g.
  `postgres://user:password@localhost:5432/quizforge`

## Honest limits

- **Generation is rule-based, not AI.** Questions come from facts the teacher
  supplies. There is no large language model and no internet call.
- **The classifier is small.** It is trained on your local question bank. On
  the demo bank of 40 questions it scores about 70% held-out accuracy — the
  `train_classifier` command always prints the real number. Treat its
  suggestion as a hint, not a verdict.
- **Code is never executed.** Code-output questions are answered from stored
  outputs. A wrong output that happens to match the real output is the
  teacher's mistake, not the app's.
- **The face of the app is a demo, not production.** No HTTPS, no rate
  limiting, no email verification. Run `scripts/security_review.py` before
  deploying, and set real environment values.

## Version 1.0.0

See [RELEASE_NOTES.md](RELEASE_NOTES.md).
