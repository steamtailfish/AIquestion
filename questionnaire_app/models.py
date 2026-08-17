"""Compatibility imports for domain entities.

Use :mod:`questionnaire_app.domain.models` in new code.
"""

from questionnaire_app.domain.models import (
    AnalysisReport,
    AnalysisUsage,
    Answer,
    Base,
    Question,
    Student,
    Survey,
    User,
)

__all__ = [
    "AnalysisReport",
    "AnalysisUsage",
    "Answer",
    "Base",
    "Question",
    "Student",
    "Survey",
    "User",
]
