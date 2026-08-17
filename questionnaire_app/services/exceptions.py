"""Shared domain exceptions used by service-layer operations."""


class ValidationError(ValueError):
    """A user-correctable validation failure."""


class DuplicateSubmissionError(ValidationError):
    """The student has already submitted a survey."""


class AnalysisRateLimitError(ValidationError):
    """A teacher requested an uncached analysis too recently."""

