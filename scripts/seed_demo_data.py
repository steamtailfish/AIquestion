"""Create idempotent local data for demonstrating the questionnaire system.

Run from the project root with ``python scripts/seed_demo_data.py``.  The
script is deliberately additive: it never clears or overwrites existing data.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path


PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
if str(PROJECT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIRECTORY))

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from questionnaire_app import create_application
from questionnaire_app.domain.models import Student, Survey, User
from questionnaire_app.persistence.database import open_database_session
from questionnaire_app.services.accounts import create_teacher_account, register_student_account
from questionnaire_app.services.surveys import (
    add_question,
    create_survey,
    find_survey,
    has_submitted_survey,
    submit_survey_answers,
)


DEMO_PASSWORD = "DemoPassword!2026"
DEMO_TEACHER_EMAIL = "demo.teacher@aiquestion.local"
DEMO_PARTICIPANT_EMAIL_PREFIX = "demo.participant"
DEMO_PARTICIPANT_COUNT = 12


@dataclass(frozen=True)
class QuestionDefinition:
    content: str
    question_type: str
    choices: str | None = None


@dataclass(frozen=True)
class SurveyDefinition:
    title: str
    description: str
    questions: tuple[QuestionDefinition, ...]


DEMO_SURVEYS = (
    SurveyDefinition(
        title="【演示】课程学习体验调研",
        description="用于展示课程学习体验、选择题统计和 AI 教学建议。",
        questions=(
            QuestionDefinition("你认为本课程的学习节奏如何？", "选择题", "偏快,合适,偏慢"),
            QuestionDefinition("课程资料对理解知识点的帮助程度如何？", "选择题", "很有帮助,比较有帮助,需要改进"),
            QuestionDefinition("你最希望课程增加哪些学习支持？", "问答题"),
            QuestionDefinition("请分享一次让你印象深刻的课堂体验。", "问答题"),
        ),
    ),
    SurveyDefinition(
        title="【演示】校园服务满意度调研",
        description="用于展示多维度服务反馈和改进建议。",
        questions=(
            QuestionDefinition("你对校园图书馆服务的总体评价是？", "选择题", "满意,一般,需要改进"),
            QuestionDefinition("你对线上办事流程的体验是？", "选择题", "便捷,可以接受,不够清晰"),
            QuestionDefinition("目前最希望优先改善哪一项校园服务？", "问答题"),
            QuestionDefinition("你认为学校可以如何更好地收集学生意见？", "问答题"),
        ),
    ),
    SurveyDefinition(
        title="【演示】职业发展支持需求调研",
        description="用于展示职业规划、实践机会和个性化支持需求。",
        questions=(
            QuestionDefinition("你目前对职业方向的了解程度如何？", "选择题", "很清楚,有初步想法,还不明确"),
            QuestionDefinition("你更希望获得哪类职业发展支持？", "选择题", "行业分享,实习机会,一对一咨询"),
            QuestionDefinition("请描述你当前最关心的职业发展问题。", "问答题"),
            QuestionDefinition("你希望学校在未来半年提供哪些活动？", "问答题"),
        ),
    ),
)


@dataclass
class SeedSummary:
    created_teacher: bool = False
    created_participants: int = 0
    created_surveys: int = 0
    created_questions: int = 0
    created_submissions: int = 0
    created_answers: int = 0


def _find_user_by_email(database_session: Session, email: str) -> User | None:
    return database_session.scalar(
        select(User).where(User.email == email).options(selectinload(User.student))
    )


def _get_or_create_teacher(database_session: Session, summary: SeedSummary) -> User:
    teacher = _find_user_by_email(database_session, DEMO_TEACHER_EMAIL)
    if teacher is None:
        summary.created_teacher = True
        return create_teacher_account(
            database_session,
            "演示教师",
            DEMO_TEACHER_EMAIL,
            DEMO_PASSWORD,
        )
    if teacher.role != "teacher":
        raise RuntimeError(f"演示教师邮箱已被非教师账户占用：{DEMO_TEACHER_EMAIL}")
    return teacher


def _get_or_create_participants(database_session: Session, summary: SeedSummary) -> list[Student]:
    participants: list[Student] = []
    for index in range(1, DEMO_PARTICIPANT_COUNT + 1):
        email = f"{DEMO_PARTICIPANT_EMAIL_PREFIX}{index:02d}@aiquestion.local"
        user = _find_user_by_email(database_session, email)
        if user is None:
            phone = f"139{index:08d}"
            user = register_student_account(
                database_session,
                f"演示参与者 {index:02d}",
                email,
                DEMO_PASSWORD,
                phone,
            )
            summary.created_participants += 1
        if user.role != "student" or user.student is None:
            raise RuntimeError(f"演示参与者邮箱无法关联参与者资料：{email}")
        participants.append(user.student)
    return participants


def _get_or_create_survey(
    database_session: Session,
    definition: SurveyDefinition,
    summary: SeedSummary,
) -> Survey:
    survey = database_session.scalar(select(Survey).where(Survey.title == definition.title))
    if survey is None:
        survey = create_survey(database_session, definition.title, definition.description)
        summary.created_surveys += 1

    survey = find_survey(database_session, survey.id)
    if survey is None:
        raise RuntimeError(f"无法重新读取演示问卷：{definition.title}")
    existing_questions = {question.content for question in survey.questions}
    missing_questions = [
        question for question in definition.questions if question.content not in existing_questions
    ]
    if missing_questions and survey.questions and any(
        has_submitted_survey(database_session, student_id, survey.id)
        for student_id in database_session.scalars(select(Student.id)).all()
    ):
        raise RuntimeError(
            f"演示问卷“{definition.title}”已有答卷但题目不完整；"
            "为保护历史数据，脚本不会修改已作答问卷。"
        )
    for question in missing_questions:
        add_question(
            database_session,
            survey.id,
            question.content,
            question.question_type,
            question.choices,
        )
        summary.created_questions += 1
    refreshed_survey = find_survey(database_session, survey.id)
    if refreshed_survey is None:
        raise RuntimeError(f"无法读取演示问卷题目：{definition.title}")
    return refreshed_survey


def _sample_free_text(question_content: str, participant_index: int) -> str:
    responses = (
        "希望增加更多贴近实际场景的案例，并在课后提供简短练习帮助巩固。",
        "我更关注能够快速获得反馈的渠道，建议明确咨询入口和处理进度。",
        "希望活动安排更早发布，并提供线上回放或资料，方便按自己的节奏参与。",
        "建议增加与高年级同学或行业从业者交流的机会，了解真实经验。",
    )
    return f"参与者 {participant_index:02d}：{responses[participant_index % len(responses)]}（关于：{question_content}）"


def _answers_for_participant(survey: Survey, participant_index: int) -> dict[int, str]:
    answers: dict[int, str] = {}
    for question_number, question in enumerate(survey.questions, start=1):
        if question.question_type == "选择题":
            choices = [choice.strip() for choice in (question.choices or "").split(",") if choice.strip()]
            if not choices:
                raise RuntimeError(f"演示选择题缺少选项：{question.content}")
            answers[question.id] = choices[(participant_index + question_number) % len(choices)]
        else:
            answers[question.id] = _sample_free_text(question.content, participant_index)
    return answers


def seed_demo_data(database_session: Session) -> SeedSummary:
    """Create all missing demo records without changing existing records."""
    summary = SeedSummary()
    _get_or_create_teacher(database_session, summary)
    participants = _get_or_create_participants(database_session, summary)
    surveys = [_get_or_create_survey(database_session, definition, summary) for definition in DEMO_SURVEYS]

    for participant_index, participant in enumerate(participants, start=1):
        for survey in surveys:
            if has_submitted_survey(database_session, participant.id, survey.id):
                continue
            answers = submit_survey_answers(
                database_session,
                participant.id,
                survey,
                _answers_for_participant(survey, participant_index),
            )
            summary.created_submissions += 1
            summary.created_answers += len(answers)
    return summary


def main() -> None:
    """Initialize the application, seed the configured database, and print access details."""
    create_application()
    database_session = open_database_session()
    try:
        summary = seed_demo_data(database_session)
    finally:
        database_session.close()

    print("演示数据准备完成（重复运行不会删除或覆盖已有数据）。")
    print(f"新增教师账户：{1 if summary.created_teacher else 0}")
    print(f"新增参与者账户：{summary.created_participants}")
    print(f"新增问卷：{summary.created_surveys}；新增题目：{summary.created_questions}")
    print(f"新增答卷：{summary.created_submissions}；新增回答：{summary.created_answers}")
    print("\n演示教师：")
    print(f"  邮箱：{DEMO_TEACHER_EMAIL}")
    print(f"  密码：{DEMO_PASSWORD}")
    print("\n演示参与者：")
    print(f"  邮箱示例：{DEMO_PARTICIPANT_EMAIL_PREFIX}01@aiquestion.local")
    print("  手机号示例：13900000001")
    print(f"  密码：{DEMO_PASSWORD}")
    print("\n注意：以上是仅限本地演示的公开测试密码，请勿用于生产环境。")


if __name__ == "__main__":
    main()
