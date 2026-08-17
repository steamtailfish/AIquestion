"""Persistent AI-analysis cache and per-account rate-limit operations."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from questionnaire_app.domain.models import AnalysisReport, AnalysisUsage
from questionnaire_app.services.exceptions import AnalysisRateLimitError


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def get_cached_analysis(
    database_session: Session,
    survey_id: int,
    answer_count: int,
) -> str | None:
    report = database_session.scalar(
        select(AnalysisReport).where(AnalysisReport.survey_id == survey_id)
    )
    if report is None or report.answer_count != answer_count:
        return None
    return report.content


def save_analysis_report(
    database_session: Session,
    survey_id: int,
    answer_count: int,
    content: str,
) -> None:
    report = database_session.scalar(
        select(AnalysisReport).where(AnalysisReport.survey_id == survey_id)
    )
    if report is None:
        database_session.add(
            AnalysisReport(survey_id=survey_id, answer_count=answer_count, content=content)
        )
    else:
        report.answer_count = answer_count
        report.content = content
        report.generated_at = _utcnow()
    try:
        database_session.commit()
    except IntegrityError:
        database_session.rollback()
        report = database_session.scalar(
            select(AnalysisReport).where(AnalysisReport.survey_id == survey_id)
        )
        if report is None:
            raise
        report.answer_count = answer_count
        report.content = content
        report.generated_at = _utcnow()
        database_session.commit()


def enforce_analysis_cooldown(
    database_session: Session,
    user_id: int,
    cooldown_seconds: int,
) -> None:
    """Persistently limit expensive non-cached analysis requests per teacher."""
    now = _utcnow()
    usage = database_session.get(AnalysisUsage, user_id)
    if usage is not None:
        elapsed_seconds = (now - usage.last_requested_at).total_seconds()
        if elapsed_seconds < cooldown_seconds:
            remaining_seconds = max(1, int(cooldown_seconds - elapsed_seconds))
            raise AnalysisRateLimitError(f"请在 {remaining_seconds} 秒后再请求新的 AI 分析。")
        usage.last_requested_at = now
    else:
        database_session.add(AnalysisUsage(user_id=user_id, last_requested_at=now))
    database_session.commit()
