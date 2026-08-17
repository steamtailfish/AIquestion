"""HTTP presentation layer, organised by visitor workflow."""

from flask import Flask

from questionnaire_app.web.accounts import register_account_routes
from questionnaire_app.web.analysis import register_analysis_routes
from questionnaire_app.web.auth import register_auth_routes
from questionnaire_app.web.errors import register_error_handlers
from questionnaire_app.web.surveys import register_survey_routes


def register_application_routes(application: Flask) -> None:
    """Attach all handlers while preserving the established endpoint names."""
    register_error_handlers(application)
    register_auth_routes(application)
    register_account_routes(application)
    register_survey_routes(application)
    register_analysis_routes(application)

