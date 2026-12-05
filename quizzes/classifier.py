"""Difficulty classifier: a small scikit-learn model (no torch).

TF-IDF over the question text plus Logistic Regression, trained on the
question bank's labelled questions. The model only SUGGESTS a difficulty
for a new question — the teacher always has the final say.

The trained model is cached in memory and retrained when the bank grows.
"""

from collections import Counter

from .models import Question

_MODEL_CACHE = {"model": None, "vectorizer": None, "trained_on": 0}
MIN_LABELLED = 6


def labelled_questions():
    """(question text, difficulty) pairs from the bank."""
    return list(
        Question.objects.exclude(question_text="")
        .values_list("question_text", "difficulty")
        .order_by("id")
    )


def train_model(data=None):
    """Train TF-IDF + Logistic Regression on labelled questions.

    Returns (model, vectorizer, report) where report has the held-out
    accuracy and the train/test/total counts. Raises ValueError when
    there is not enough labelled data to train on.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score
    from sklearn.model_selection import train_test_split

    data = data if data is not None else labelled_questions()
    if len(data) < MIN_LABELLED:
        raise ValueError(
            f"Need at least {MIN_LABELLED} labelled questions to train, "
            f"found {len(data)}."
        )
    texts, labels = zip(*data)
    if len(set(labels)) < 2:
        raise ValueError("Need at least two difficulty levels to train.")

    counts = Counter(labels)
    can_stratify = all(count >= 2 for count in counts.values())
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=500)
    features = vectorizer.fit_transform(texts)
    split_kwargs = {"test_size": 0.25, "random_state": 42}
    if can_stratify:
        split_kwargs["stratify"] = labels
    x_train, x_test, y_train, y_test = train_test_split(
        features, labels, **split_kwargs
    )
    model = LogisticRegression(max_iter=1000)
    model.fit(x_train, y_train)
    accuracy = accuracy_score(y_test, model.predict(x_test))
    report = {
        "accuracy": round(float(accuracy), 4),
        "train": len(y_train),
        "test": len(y_test),
        "total": len(data),
        "levels": sorted(set(labels)),
    }
    return model, vectorizer, report


def get_model():
    """Return a trained (model, vectorizer), retraining when the bank grew."""
    data = labelled_questions()
    if len(data) != _MODEL_CACHE["trained_on"] or _MODEL_CACHE["model"] is None:
        model, vectorizer, _ = train_model(data)
        _MODEL_CACHE.update(
            {"model": model, "vectorizer": vectorizer, "trained_on": len(data)}
        )
    return _MODEL_CACHE["model"], _MODEL_CACHE["vectorizer"]


def suggest_difficulty(question_text):
    """Suggest easy/medium/hard for a question text, or None if untrained."""
    try:
        model, vectorizer = get_model()
    except ValueError:
        return None
    return str(model.predict(vectorizer.transform([question_text]))[0])


def save_model(path):
    """Train on the full bank and save model + vectorizer to a file."""
    import joblib

    model, vectorizer, report = train_model()
    joblib.dump({"model": model, "vectorizer": vectorizer}, path)
    return report


def load_model(path):
    """Load a saved model + vectorizer into the cache."""
    import joblib

    saved = joblib.load(path)
    _MODEL_CACHE.update(
        {
            "model": saved["model"],
            "vectorizer": saved["vectorizer"],
            "trained_on": len(labelled_questions()),
        }
    )
    return _MODEL_CACHE["model"], _MODEL_CACHE["vectorizer"]
