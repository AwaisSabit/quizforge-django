"""Train the difficulty classifier and report its held-out accuracy."""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from quizzes.classifier import save_model


class Command(BaseCommand):
    help = "Train the difficulty classifier on the question bank."

    def handle(self, *args, **options):
        model_path = Path(settings.BASE_DIR) / "models" / "quizforge_classifier.joblib"
        model_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            report = save_model(model_path)
        except ValueError as exc:
            raise CommandError(str(exc))
        self.stdout.write(
            f"Trained on {report['total']} labelled questions "
            f"({report['train']} train / {report['test']} held out)."
        )
        self.stdout.write(
            f"Held-out accuracy: {report['accuracy']:.2%} "
            f"(levels: {', '.join(report['levels'])})."
        )
        self.stdout.write(f"Model saved to {model_path}.")
