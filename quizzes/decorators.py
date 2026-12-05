"""Small access helpers for the quizzes app."""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from functools import wraps


def teacher_required(view_func):
    """Only logged-in users with the teacher role may use this view."""

    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.profile.is_teacher:
            raise PermissionDenied("Only teachers can do that.")
        return view_func(request, *args, **kwargs)

    return _wrapped
