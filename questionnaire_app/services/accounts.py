"""Account registration, authentication, profile, and password operations."""

from __future__ import annotations

import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from werkzeug.security import check_password_hash, generate_password_hash

from questionnaire_app.domain.models import Student, User
from questionnaire_app.services.exceptions import ValidationError


_EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_MAINLAND_CHINA_PHONE_PATTERN = re.compile(r"^1[3-9]\d{9}$")


def _required_text(value: str | None, field_name: str, maximum_length: int) -> str:
    cleaned_value = (value or "").strip()
    if not cleaned_value:
        raise ValidationError(f"{field_name}不能为空。")
    if len(cleaned_value) > maximum_length:
        raise ValidationError(f"{field_name}不能超过 {maximum_length} 个字符。")
    return cleaned_value


def _optional_text(value: str | None, field_name: str, maximum_length: int) -> str | None:
    normalized_value = (value or "").strip()
    if not normalized_value:
        return None
    if len(normalized_value) > maximum_length:
        raise ValidationError(f"{field_name}不能超过 {maximum_length} 个字符。")
    return normalized_value


def _validate_password(password: str | None) -> str:
    if not isinstance(password, str) or len(password) < 12:
        raise ValidationError("密码至少需要 12 个字符。")
    if password.isspace():
        raise ValidationError("密码不能只包含空白字符。")
    return password


def _commit_or_raise_validation_error(database_session: Session, message: str) -> None:
    try:
        database_session.commit()
    except IntegrityError as error:
        database_session.rollback()
        raise ValidationError(message) from error


def normalize_email(email: str | None) -> str:
    """Normalize and validate an email address used for authentication."""
    normalized_email = (email or "").strip().casefold()
    if len(normalized_email) > 100 or not _EMAIL_PATTERN.fullmatch(normalized_email):
        raise ValidationError("请输入有效的邮箱地址。")
    return normalized_email


def normalize_phone(phone: str | None) -> str | None:
    """Normalize an optional mainland-China mobile number for unique lookup."""
    normalized_phone = re.sub(r"[\s-]+", "", (phone or "").strip())
    if not normalized_phone:
        return None
    if normalized_phone.startswith("+86"):
        normalized_phone = normalized_phone[3:]
    elif normalized_phone.startswith("0086"):
        normalized_phone = normalized_phone[4:]
    elif normalized_phone.startswith("86") and len(normalized_phone) == 13:
        normalized_phone = normalized_phone[2:]
    if not _MAINLAND_CHINA_PHONE_PATTERN.fullmatch(normalized_phone):
        raise ValidationError("请输入有效的 11 位中国大陆手机号。")
    return normalized_phone


def normalize_birthday(birthday: str | None) -> date | None:
    """Validate an optional ISO date from the account profile form."""
    normalized_birthday = (birthday or "").strip()
    if not normalized_birthday:
        return None
    try:
        parsed_birthday = date.fromisoformat(normalized_birthday)
    except ValueError as error:
        raise ValidationError("请输入有效的生日日期。") from error
    if parsed_birthday > date.today():
        raise ValidationError("生日不能晚于今天。")
    return parsed_birthday


def find_user_by_id(database_session: Session, user_id: int) -> User | None:
    """Load an account and its optional participant profile for a request."""
    return database_session.scalar(
        select(User).where(User.id == user_id).options(selectinload(User.student))
    )


def authenticate_user(database_session: Session, identifier: str, password: str) -> User | None:
    """Authenticate by a normalized email address or optional mobile number."""
    try:
        normalized_email = normalize_email(identifier)
    except ValidationError:
        normalized_email = None

    normalized_phone: str | None = None
    if normalized_email is None:
        try:
            normalized_phone = normalize_phone(identifier)
        except ValidationError:
            return None

    statement = select(User).options(selectinload(User.student))
    if normalized_email is not None:
        statement = statement.where(User.email == normalized_email)
    else:
        statement = statement.where(User.phone == normalized_phone)
    user = database_session.scalar(statement)
    if user is None or not user.password_hash:
        return None
    try:
        return user if check_password_hash(user.password_hash, password) else None
    except (TypeError, ValueError):
        return None


def create_teacher_account(
    database_session: Session,
    name: str,
    email: str,
    password: str,
) -> User:
    """Provision a teacher from the trusted administrator CLI only."""
    normalized_name = _required_text(name, "姓名", 50)
    normalized_email = normalize_email(email)
    validated_password = _validate_password(password)
    if database_session.scalar(select(User.id).where(User.email == normalized_email)) is not None:
        raise ValidationError("该邮箱已经有账户。")

    user = User(
        name=normalized_name,
        email=normalized_email,
        password_hash=generate_password_hash(validated_password),
        role="teacher",
    )
    database_session.add(user)
    _commit_or_raise_validation_error(database_session, "该邮箱已经有账户。")
    database_session.refresh(user)
    return user


def reset_teacher_password(
    database_session: Session,
    email: str,
    password: str,
) -> User:
    """Recover a legacy teacher account through the trusted administrator CLI."""
    normalized_email = normalize_email(email)
    validated_password = _validate_password(password)
    user = database_session.scalar(select(User).where(User.email == normalized_email))
    if user is None:
        raise ValidationError("未找到该教师账户；请使用 create-teacher 创建新账户。")
    if user.role != "teacher":
        raise ValidationError("只能重置教师账户的密码。")

    user.password_hash = generate_password_hash(validated_password)
    _commit_or_raise_validation_error(database_session, "无法更新教师密码。")
    database_session.refresh(user)
    return user


def register_student_account(
    database_session: Session,
    name: str,
    email: str,
    password: str,
    phone: str | None = None,
) -> User:
    """Create a public participant account without claiming historical answers."""
    normalized_name = _required_text(name, "姓名", 50)
    normalized_email = normalize_email(email)
    normalized_phone = normalize_phone(phone)
    validated_password = _validate_password(password)
    if database_session.scalar(select(User.id).where(User.email == normalized_email)) is not None:
        raise ValidationError("该邮箱已经有账户。")
    if normalized_phone is not None and database_session.scalar(
        select(User.id).where(User.phone == normalized_phone)
    ) is not None:
        raise ValidationError("该手机号已经有账户。")

    student = database_session.scalar(select(Student).where(Student.email == normalized_email))
    if student is not None:
        raise ValidationError(
            "该邮箱已存在于历史答卷中。为保护既有答卷，不能通过普通注册关联；"
            "请使用新邮箱，或在部署邮箱验证/单点登录后完成账户恢复。"
        )

    user = User(
        name=normalized_name,
        email=normalized_email,
        phone=normalized_phone,
        password_hash=generate_password_hash(validated_password),
        role="student",
    )
    database_session.add(user)
    database_session.add(Student(name=normalized_name, email=normalized_email, user=user))
    _commit_or_raise_validation_error(database_session, "该邮箱已经有账户或学生资料。")
    database_session.refresh(user)
    return user


def update_user_profile(
    database_session: Session,
    user_id: int,
    email: str,
    phone: str | None,
    school: str | None,
    birthday: str | None,
    student_number: str | None,
    region: str | None,
) -> User:
    """Update optional contact and profile data for the signed-in account."""
    user = find_user_by_id(database_session, user_id)
    if user is None:
        raise ValidationError("当前账户不存在，请重新登录。")

    normalized_email = normalize_email(email)
    normalized_phone = normalize_phone(phone)
    normalized_school = _optional_text(school, "学校", 100)
    normalized_birthday = normalize_birthday(birthday)
    normalized_student_number = _optional_text(student_number, "学号/工号", 50)
    normalized_region = _optional_text(region, "地区", 100)
    if not any(
        (
            normalized_email != user.email,
            normalized_phone != user.phone,
            normalized_school != user.school,
            normalized_birthday != user.birthday,
            normalized_student_number != user.student_number,
            normalized_region != user.region,
        )
    ):
        raise ValidationError("没有检测到需要保存的修改。")

    if database_session.scalar(
        select(User.id).where(User.email == normalized_email, User.id != user.id)
    ) is not None:
        raise ValidationError("该邮箱已被其他账户使用。")
    if normalized_phone is not None and database_session.scalar(
        select(User.id).where(User.phone == normalized_phone, User.id != user.id)
    ) is not None:
        raise ValidationError("该手机号已被其他账户使用。")
    if normalized_student_number is not None and database_session.scalar(
        select(User.id).where(
            User.student_number == normalized_student_number,
            User.id != user.id,
        )
    ) is not None:
        raise ValidationError("该学号/工号已被其他账户使用。")
    if normalized_email != user.email and user.student is not None and database_session.scalar(
        select(Student.id).where(
            Student.email == normalized_email,
            Student.id != user.student.id,
        )
    ) is not None:
        raise ValidationError("该邮箱已关联其他历史答卷，不能用于当前账户。")

    user.email = normalized_email
    user.phone = normalized_phone
    user.school = normalized_school
    user.birthday = normalized_birthday
    user.student_number = normalized_student_number
    user.region = normalized_region
    if user.student is not None:
        user.student.email = normalized_email
    _commit_or_raise_validation_error(database_session, "账户信息与其他记录冲突，未能保存。")
    database_session.refresh(user)
    return user


def change_user_password(
    database_session: Session,
    user_id: int,
    current_password: str,
    new_password: str,
    confirm_password: str,
) -> None:
    """Change a password only after proving control of the current one."""
    user = database_session.get(User, user_id)
    if user is None:
        raise ValidationError("当前账户不存在，请重新登录。")
    try:
        password_is_valid = bool(user.password_hash) and check_password_hash(
            user.password_hash,
            current_password,
        )
    except (TypeError, ValueError):
        password_is_valid = False
    if not password_is_valid:
        raise ValidationError("原密码不正确。")
    if new_password != confirm_password:
        raise ValidationError("两次输入的新密码不一致。")
    if new_password == current_password:
        raise ValidationError("新密码不能与原密码相同。")
    user.password_hash = generate_password_hash(_validate_password(new_password))
    _commit_or_raise_validation_error(database_session, "无法更新登录密码。")
