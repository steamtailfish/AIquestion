"""SQLite persistence setup and conservative, version-independent upgrades."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from questionnaire_app.configuration.settings import DATABASE_CONNECTION_URL, DATABASE_FILE
from questionnaire_app.domain.models import Base


database_engine = create_engine(
    DATABASE_CONNECTION_URL,
    connect_args={"check_same_thread": False},
)


@event.listens_for(database_engine, "connect")
def _configure_sqlite_connection(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute("PRAGMA busy_timeout = 5000")
    cursor.close()


DatabaseSessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=database_engine)


def create_database_schema() -> None:
    """Create the current schema and add only safe columns/indexes to legacy data."""
    DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=database_engine)
    with database_engine.begin() as connection:
        user_columns = _table_columns(connection, "users")
        _add_missing_columns(
            connection,
            "users",
            user_columns,
            {
                "name": "VARCHAR(50)",
                "email": "VARCHAR(100)",
                "phone": "VARCHAR(20)",
                "school": "VARCHAR(100)",
                "birthday": "DATE",
                "student_number": "VARCHAR(50)",
                "region": "VARCHAR(100)",
                "password_hash": "VARCHAR(255)",
                "role": "VARCHAR(20)",
                "created_at": "DATETIME",
            },
        )
        connection.exec_driver_sql(
            "UPDATE users SET name = email "
            "WHERE (name IS NULL OR TRIM(name) = '') AND email IS NOT NULL"
        )
        connection.exec_driver_sql("UPDATE users SET role = 'teacher' WHERE role IN ('老师', '教师')")
        connection.exec_driver_sql("UPDATE users SET role = 'student' WHERE role = '学生'")
        _ensure_unique_index(
            connection,
            table_name="users",
            column_name="email",
            index_name="uq_users_email",
            conflict_message="无法启用账户邮箱唯一约束：发现重复邮箱。请先人工核对 users 表。",
        )
        _clear_empty_text_values(connection, "users", "phone")
        _ensure_unique_index(
            connection,
            table_name="users",
            column_name="phone",
            index_name="uq_users_phone",
            conflict_message="无法启用账户手机号唯一约束：发现重复手机号。请先人工核对 users 表。",
        )
        _clear_empty_text_values(connection, "users", "student_number")
        _ensure_unique_index(
            connection,
            table_name="users",
            column_name="student_number",
            index_name="uq_users_student_number",
            conflict_message="无法启用学号/工号唯一约束：发现重复记录。请先人工核对 users 表。",
        )

        student_columns = _table_columns(connection, "students")
        if "user_id" not in student_columns:
            connection.exec_driver_sql(
                "ALTER TABLE students ADD COLUMN user_id INTEGER REFERENCES users(id)"
            )

        report_columns = _table_columns(connection, "analysis_reports")
        _add_missing_columns(
            connection,
            "analysis_reports",
            report_columns,
            {
                "survey_id": "INTEGER",
                "answer_count": "INTEGER",
                "content": "TEXT",
                "generated_at": "DATETIME",
            },
        )
        _ensure_unique_index(
            connection,
            table_name="analysis_reports",
            column_name="survey_id",
            index_name="uq_analysis_reports_survey_id",
            conflict_message=(
                "无法启用分析报告唯一约束：发现同一问卷有多份缓存报告。请先人工核对并处理数据。"
            ),
        )

        analysis_usage_columns = _table_columns(connection, "analysis_usage")
        _add_missing_columns(
            connection,
            "analysis_usage",
            analysis_usage_columns,
            {"last_requested_at": "DATETIME"},
        )
        connection.exec_driver_sql(
            "UPDATE analysis_usage SET last_requested_at = '1970-01-01 00:00:00' "
            "WHERE last_requested_at IS NULL"
        )

        _ensure_unique_index(
            connection,
            table_name="answers",
            column_name="student_id, question_id",
            index_name="uq_answers_student_question",
            conflict_message=(
                "无法启用答卷唯一约束：发现重复的 student_id/question_id 记录。请先人工核对并处理数据。"
            ),
            group_columns="student_id, question_id",
        )
        connection.exec_driver_sql(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_students_user_id ON students (user_id)"
        )


def _table_columns(connection, table_name: str) -> set[str]:
    return {row[1] for row in connection.exec_driver_sql(f"PRAGMA table_info({table_name})")}


def _add_missing_columns(
    connection,
    table_name: str,
    existing_columns: set[str],
    required_columns: dict[str, str],
) -> None:
    for column_name, column_definition in required_columns.items():
        if column_name not in existing_columns:
            connection.exec_driver_sql(
                f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}"
            )


def _clear_empty_text_values(connection, table_name: str, column_name: str) -> None:
    connection.exec_driver_sql(
        f"UPDATE {table_name} SET {column_name} = NULL "
        f"WHERE {column_name} IS NOT NULL AND TRIM({column_name}) = ''"
    )


def _ensure_unique_index(
    connection,
    *,
    table_name: str,
    column_name: str,
    index_name: str,
    conflict_message: str,
    group_columns: str | None = None,
) -> None:
    grouped_columns = group_columns or column_name
    duplicate_row = connection.exec_driver_sql(
        f"SELECT {grouped_columns} FROM {table_name} "
        f"WHERE {column_name.split(',')[0]} IS NOT NULL "
        f"GROUP BY {grouped_columns} HAVING COUNT(*) > 1 LIMIT 1"
    ).first()
    if duplicate_row is not None:
        raise RuntimeError(conflict_message)
    connection.exec_driver_sql(
        f"CREATE UNIQUE INDEX IF NOT EXISTS {index_name} ON {table_name} ({column_name})"
    )


def open_database_session() -> Session:
    """Create a database session for one request or service operation."""
    return DatabaseSessionFactory()
