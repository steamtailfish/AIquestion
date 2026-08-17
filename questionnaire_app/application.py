"""Flask application factory and administrator-only CLI commands."""

import click
from flask import Flask

from questionnaire_app.configuration.settings import ApplicationSettings
from questionnaire_app.persistence.database import create_database_schema, open_database_session
from questionnaire_app.security import register_security
from questionnaire_app.services.accounts import create_teacher_account, reset_teacher_password
from questionnaire_app.services.exceptions import ValidationError
from questionnaire_app.web import register_application_routes


def create_application() -> Flask:
    """Build the configured Flask application and register every capability."""
    application = Flask(__name__, template_folder="templates")
    application.config.from_object(ApplicationSettings)
    ApplicationSettings.validate()
    create_database_schema()
    register_security(application)
    register_application_routes(application)
    _register_administrator_commands(application)
    return application


def _register_administrator_commands(application: Flask) -> None:
    """Register trusted, out-of-band teacher-account maintenance commands."""

    @application.cli.command("create-teacher")
    @click.option("--name", prompt="教师姓名")
    @click.option("--email", prompt="教师邮箱")
    @click.option("--password", prompt="教师密码", hide_input=True, confirmation_prompt=True)
    def create_teacher_command(name: str, email: str, password: str) -> None:
        database_session = open_database_session()
        try:
            teacher = create_teacher_account(database_session, name, email, password)
        except ValidationError as error:
            raise click.ClickException(str(error)) from error
        finally:
            database_session.close()
        click.echo(f"已创建教师账户：{teacher.email}")

    @application.cli.command("reset-teacher-password")
    @click.option("--email", prompt="教师邮箱")
    @click.option("--password", prompt="新教师密码", hide_input=True, confirmation_prompt=True)
    def reset_teacher_password_command(email: str, password: str) -> None:
        database_session = open_database_session()
        try:
            teacher = reset_teacher_password(database_session, email, password)
        except ValidationError as error:
            raise click.ClickException(str(error)) from error
        finally:
            database_session.close()
        click.echo(f"已更新教师账户密码：{teacher.email}")
