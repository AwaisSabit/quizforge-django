# QuizForge — Release notes, version 1.0.0

## What is new

QuizForge 1.0.0 is the first release. A teacher types a topic and its key
facts, and the app generates quizzes, builds lesson outlines, marks student
answers automatically, and suggests how hard a question is.

### Included in 1.0.0

- Topics with facts (term, definition, example, difficulty)
- Rule-based question generation: MCQ (definition and term-recall),
  fill-in-the-blank, and true/false — distractors from the same topic
- Teacher-written code-output questions for Python topics (code is never run)
- Lesson outline generator with objectives, key points, practice set, summary
- Quiz assembly with question count, difficulty mix and time limit
- Quiz-taking pages with a countdown timer and auto-submit
- Auto-marking with scores, per-question feedback and retry
- Difficulty classifier (TF-IDF + Logistic Regression, scikit-learn) with a
  `train_classifier` command and a real accuracy report
- Rule-based quality checks for weak questions
- Student progress tracking and history
- Teacher dashboard with per-quiz averages and hardest questions
- Printable quiz pages and CSV export of results
- Practice program sets with hidden solutions
- Demo data seed (`seed_demo`) with a Loops topic, a quiz and programs

### Numbers

- 25 commits, all in plain English
- 43 tests passing (run with `python manage.py test`)
- Difficulty classifier on the demo bank (40 labelled questions, 30 train /
  10 held out): 70.00% held-out accuracy — printed by `train_classifier`

### Honest limits

- Generation is rule-based from teacher-supplied facts; there is no large
  language model.
- The classifier is small and its accuracy is whatever the bank supports.
- Code is never executed by the app.
- This is a demo, not production: set real environment values and run
  `scripts/security_review.py` before deploying.
