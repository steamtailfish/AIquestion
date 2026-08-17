"""Authenticated account-profile and password-management routes."""

from flask import Flask, g, redirect, render_template, request, session, url_for

from questionnaire_app.persistence.database import open_database_session
from questionnaire_app.security import login_required
from questionnaire_app.services.accounts import (
    change_user_password,
    find_user_by_id,
    update_user_profile,
)
from questionnaire_app.services.exceptions import ValidationError


def register_account_routes(application: Flask) -> None:
    """Register the personal-centre flows shared by teachers and participants."""

    @application.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile_page():
        database_session = open_database_session()
        try:
            account = find_user_by_id(database_session, g.current_user.id)
            if account is None:
                session.clear()
                return redirect(url_for("sign_in"))
            if request.method == "POST":
                try:
                    update_user_profile(
                        database_session,
                        account.id,
                        request.form.get("email", ""),
                        request.form.get("phone"),
                        request.form.get("school"),
                        request.form.get("birthday"),
                        request.form.get("student_number"),
                        request.form.get("region"),
                    )
                except ValidationError as error:
                    return render_template(
                        "accounts/profile.html",
                        account=account,
                        profile_error=str(error),
                    ), 400
                session["profile_updated"] = True
                return redirect(url_for("profile_page"))
            return render_template(
                "accounts/profile.html",
                account=account,
                profile_updated=session.pop("profile_updated", False),
                password_updated=session.pop("password_updated", False),
            )
        finally:
            database_session.close()

    @application.route("/change-password", methods=["GET", "POST"])
    @login_required
    def change_password_page():
        database_session = open_database_session()
        try:
            account = find_user_by_id(database_session, g.current_user.id)
            if account is None:
                session.clear()
                return redirect(url_for("sign_in"))
            if request.method == "POST":
                try:
                    change_user_password(
                        database_session,
                        account.id,
                        request.form.get("current_password", ""),
                        request.form.get("new_password", ""),
                        request.form.get("confirm_password", ""),
                    )
                except ValidationError as error:
                    return render_template(
                        "accounts/change_password.html",
                        account=account,
                        password_error=str(error),
                    ), 400
                session["password_updated"] = True
                return redirect(url_for("profile_page"))
            return render_template("accounts/change_password.html", account=account)
        finally:
            database_session.close()
