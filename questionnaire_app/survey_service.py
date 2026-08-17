"""Compatibility facade for the former single service module.

New application code imports focused modules from :mod:`questionnaire_app.services`.
This facade preserves the original import path for local extensions and existing
deployments while they migrate incrementally.
"""

from questionnaire_app.services.accounts import (
    authenticate_user,
    change_user_password,
    create_teacher_account,
    find_user_by_id,
    normalize_birthday,
    normalize_email,
    normalize_phone,
    register_student_account,
    reset_teacher_password,
    update_user_profile,
)
from questionnaire_app.services.analysis_cache import (
    enforce_analysis_cooldown,
    get_cached_analysis,
    save_analysis_report,
)
from questionnaire_app.services.exceptions import (
    AnalysisRateLimitError,
    DuplicateSubmissionError,
    ValidationError,
)
from questionnaire_app.services.surveys import (
    add_question,
    create_survey,
    delete_question,
    delete_survey,
    find_survey,
    has_submitted_survey,
    list_survey_answers,
    list_surveys,
    submit_survey_answers,
    survey_has_responses,
)

__all__ = [
    "AnalysisRateLimitError",
    "DuplicateSubmissionError",
    "ValidationError",
    "add_question",
    "authenticate_user",
    "change_user_password",
    "create_survey",
    "create_teacher_account",
    "delete_question",
    "delete_survey",
    "enforce_analysis_cooldown",
    "find_survey",
    "find_user_by_id",
    "get_cached_analysis",
    "has_submitted_survey",
    "list_survey_answers",
    "list_surveys",
    "normalize_birthday",
    "normalize_email",
    "normalize_phone",
    "register_student_account",
    "reset_teacher_password",
    "save_analysis_report",
    "submit_survey_answers",
    "survey_has_responses",
    "update_user_profile",
]
