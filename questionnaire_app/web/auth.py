"""Public entry, sign-in, sign-out, and participant-registration routes."""

from flask import Flask, g, redirect, render_template, request, session, url_for

from questionnaire_app.persistence.database import open_database_session
from questionnaire_app.security import login_required
from questionnaire_app.services.accounts import authenticate_user, register_student_account
from questionnaire_app.services.exceptions import ValidationError


def register_auth_routes(application: Flask) -> None:
    """Register routes used before an account reaches a role-specific workspace."""

    @application.route("/")
    def home():
        current_user = getattr(g, "current_user", None)
        if current_user is None:
            return redirect(url_for("sign_in"))
        if current_user.role == "teacher":
            return redirect(url_for("teacher_dashboard"))
        return redirect(url_for("student_dashboard"))

    @application.route("/login", methods=["GET", "POST"])
    def sign_in():
        if getattr(g, "current_user", None) is not None:
            return redirect(url_for("home"))
        if request.method == "POST":
            database_session = open_database_session()
            try:
                user = authenticate_user(
                    database_session,
                    request.form.get("identifier", ""),
                    request.form.get("password", ""),
                )
            finally:
                database_session.close()
            if user is None:
                return (
                    render_template(
                        "auth/sign_in.html",
                        login_error="账号或密码不正确，请检查后重试。",
                    ),
                    401,
                )
            session.clear()
            session["user_id"] = user.id
            return redirect(
                url_for("teacher_dashboard" if user.role == "teacher" else "student_dashboard")
            )
        return render_template("auth/sign_in.html")

    @application.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("sign_in"))

    @application.route("/register", methods=["GET", "POST"])
    def register_student_page():
        if getattr(g, "current_user", None) is not None:
            return redirect(url_for("home"))
        if request.method == "POST":
            database_session = open_database_session()
            try:
                student_account = register_student_account(
                    database_session,
                    request.form.get("name", ""),
                    request.form.get("email", ""),
                    request.form.get("password", ""),
                    request.form.get("phone"),
                )
            except ValidationError as error:
                return (
                    render_template(
                        "auth/register_student.html",
                        register_error=str(error),
                        submitted_name=request.form.get("name", "").strip(),
                        submitted_email=request.form.get("email", "").strip(),
                        submitted_phone=request.form.get("phone", "").strip(),
                    ),
                    400,
                )
            finally:
                database_session.close()
            return render_template("auth/student_registered.html", student_account=student_account)
        return render_template("auth/register_student.html")
