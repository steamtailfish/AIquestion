"""Compatibility imports for application configuration.

Use :mod:`questionnaire_app.configuration.settings` in new code.
"""

from questionnaire_app.configuration.settings import (
    ApplicationSettings,
    CONFIGURATION_FILE,
    DATABASE_CONNECTION_URL,
    DATABASE_FILE,
    PROJECT_DIRECTORY,
)

__all__ = [
    "ApplicationSettings",
    "CONFIGURATION_FILE",
    "DATABASE_CONNECTION_URL",
    "DATABASE_FILE",
    "PROJECT_DIRECTORY",
]
