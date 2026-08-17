"""Survey authoring, submission, and response-query operations."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from questionnaire_app.domain.models import AnalysisReport, Answer, Question, Survey
from questionnaire_app.services.exceptions import DuplicateSubmissionError, ValidationError


VALID_QUESTION_TYPES = {"选择题", "问答题"}
MAX_SURVEY_TITLE_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 5_000
MAX_QUESTION_LENGTH = 2_000
MAX_CHOICE_LENGTH = 200
MAX_CHOICES_LENGTH = 2_000
MAX_ANSWER_LENGTH = 5_000


def _required_text(value: str | None, field_name: str, maximum_length: int) -> str:
    cleaned_value = (value or "").strip()
    if not cleaned_value:
        raise ValidationError(f"{field_name}不能为空。")
    if len(cleaned_value) > maximum_length:
        raise ValidationError(f"{field_name}不能超过 {maximum_length} 个字符。")
    return cleaned_value


def _parse_choices(choices: str | None) -> tuple[str, ...]:
    parsed_choices = tuple(choice.strip() for choice in (choices or "").split(",") if choice.strip())
    if len(parsed_choices) < 2:
        raise ValidationError("选择题至少需要两个非空选项。")
    if len(set(parsed_choices)) != len(parsed_choices):
        raise ValidationError("选择题选项不能重复。")
    if any(len(choice) > MAX_CHOICE_LENGTH for choice in parsed_choices):
        raise ValidationError(f"每个选项不能超过 {MAX_CHOICE_LENGTH} 个字符。")
    return parsed_choices


def create_survey(
    database_session: Session,
    title: str,
    description: str | None,
) -> Survey:
    normalized_title = _required_text(title, "问卷标题", MAX_SURVEY_TITLE_LENGTH)
    normalized_description = (description or "").strip()
    if len(normalized_description) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError(f"问卷描述不能超过 {MAX_DESCRIPTION_LENGTH} 个字符。")

    survey = Survey(title=normalized_title, description=normalized_description or None)
    database_session.add(survey)
    database_session.commit()
    database_session.refresh(survey)
    return survey


def add_question(
    database_session: Session,
    survey_id: int,
    content: str,
    question_type: str,
    choices: str | None = None,
) -> Question:
    normalized_content = _required_text(content, "问题内容", MAX_QUESTION_LENGTH)
    if question_type not in VALID_QUESTION_TYPES:
        raise ValidationError("不支持的问题类型。")
    if survey_has_responses(database_session, survey_id):
        raise ValidationError("该问卷已收到答卷，不能再修改题目。请新建一份问卷。")

    normalized_choices: str | None = None
    if question_type == "选择题":
        raw_choices = _required_text(choices, "选择题选项", MAX_CHOICES_LENGTH)
        normalized_choices = ",".join(_parse_choices(raw_choices))

    question = Question(
        survey_id=survey_id,
        content=normalized_content,
        question_type=question_type,
        choices=normalized_choices,
    )
    database_session.add(question)
    database_session.execute(delete(AnalysisReport).where(AnalysisReport.survey_id == survey_id))
    database_session.commit()
    database_session.refresh(question)
    return question


def delete_question(database_session: Session, question_id: int) -> int | None:
    """Delete an unanswered question and return its parent survey identifier."""
    question = database_session.get(Question, question_id)
    if question is None:
        return None
    if survey_has_responses(database_session, question.survey_id):
        raise ValidationError("该问卷已收到答卷，不能删除题目。请新建一份问卷。")

    survey_id = question.survey_id
    database_session.delete(question)
    database_session.execute(delete(AnalysisReport).where(AnalysisReport.survey_id == survey_id))
    database_session.commit()
    return survey_id


def survey_has_responses(database_session: Session, survey_id: int) -> bool:
    """Return whether a survey has received at least one persisted answer."""
    return database_session.scalar(
        select(Answer.id)
        .join(Answer.question)
        .where(Question.survey_id == survey_id)
        .limit(1)
    ) is not None


def find_survey(database_session: Session, survey_id: int) -> Survey | None:
    return database_session.scalar(
        select(Survey).where(Survey.id == survey_id).options(selectinload(Survey.questions))
    )


def list_surveys(database_session: Session) -> list[Survey]:
    statement = select(Survey).order_by(Survey.id.desc()).options(selectinload(Survey.questions))
    return list(database_session.scalars(statement))


def has_submitted_survey(
    database_session: Session,
    student_id: int,
    survey_id: int,
) -> bool:
    return database_session.scalar(
        select(Answer.id)
        .join(Answer.question)
        .where(Answer.student_id == student_id, Question.survey_id == survey_id)
        .limit(1)
    ) is not None


def submit_survey_answers(
    database_session: Session,
    student_id: int,
    survey: Survey,
    submitted_answers: dict[int, str | None],
) -> list[Answer]:
    """Validate a complete survey and persist every answer in one transaction."""
    if not survey.questions:
        raise ValidationError("该问卷尚未包含问题，不能提交。")
    if has_submitted_survey(database_session, student_id, survey.id):
        raise DuplicateSubmissionError("您已提交过该问卷。")

    expected_question_ids = {question.id for question in survey.questions}
    if set(submitted_answers) != expected_question_ids:
        raise ValidationError("答卷字段不完整，请刷新页面后重新填写。")

    answers: list[Answer] = []
    for question in survey.questions:
        answer_content = _required_text(
            submitted_answers[question.id],
            f"第 {question.id} 题答案",
            MAX_ANSWER_LENGTH,
        )
        if question.question_type == "选择题":
            if answer_content not in _parse_choices(question.choices):
                raise ValidationError("选择题答案无效，请从给定选项中选择。")
        elif question.question_type != "问答题":
            raise ValidationError("问卷包含不支持的问题类型。")
        answers.append(
            Answer(student_id=student_id, question_id=question.id, content=answer_content)
        )

    database_session.add_all(answers)
    try:
        database_session.commit()
    except IntegrityError as error:
        database_session.rollback()
        raise DuplicateSubmissionError("该问卷刚刚被提交，请勿重复提交。") from error
    return answers


def delete_survey(database_session: Session, survey: Survey) -> None:
    """Delete a survey and its questions, answers, and cached report."""
    database_session.delete(survey)
    database_session.commit()


def list_survey_answers(database_session: Session, survey_id: int) -> list[Answer]:
    statement = (
        select(Answer)
        .join(Answer.question)
        .where(Question.survey_id == survey_id)
        .options(selectinload(Answer.student), selectinload(Answer.question))
        .order_by(Answer.student_id, Answer.question_id)
    )
    return list(database_session.scalars(statement))
