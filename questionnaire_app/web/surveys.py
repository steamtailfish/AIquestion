"""Teacher authoring and participant survey-completion routes."""

from flask import Flask, abort, g, redirect, render_template, request, session, url_for

from questionnaire_app.persistence.database import open_database_session
from questionnaire_app.security import role_required
from questionnaire_app.services.exceptions import DuplicateSubmissionError, ValidationError
from questionnaire_app.services.surveys import (
    add_question,
    create_survey,
    delete_question,
    delete_survey,
    find_survey,
    has_submitted_survey,
    list_surveys,
    submit_survey_answers,
    survey_has_responses,
)


def register_survey_routes(application: Flask) -> None:
    """Register routes for survey dashboards, editing, preview, and completion."""

    @application.route("/teacher_index")
    @role_required("teacher")
    def teacher_dashboard():
        database_session = open_database_session()
        try:
            return render_template("surveys/teacher_dashboard.html", surveys=list_surveys(database_session))
        finally:
            database_session.close()

    @application.route("/student_index")
    @role_required("student")
    def student_dashboard():
        database_session = open_database_session()
        try:
            return render_template("surveys/student_dashboard.html", surveys=list_surveys(database_session))
        finally:
            database_session.close()

    @application.route("/create_survey", methods=["GET", "POST"])
    @role_required("teacher")
    def create_survey_page():
        if request.method == "POST":
            database_session = open_database_session()
            try:
                survey = create_survey(
                    database_session,
                    request.form.get("title", ""),
                    request.form.get("description"),
                )
            except ValidationError as error:
                abort(400, str(error))
            finally:
                database_session.close()
            return redirect(url_for("manage_questions", survey_id=survey.id))
        return render_template("surveys/create_survey.html")

    @application.route("/add_question/<int:survey_id>", methods=["GET", "POST"])
    @role_required("teacher")
    def manage_questions(survey_id: int):
        database_session = open_database_session()
        try:
            survey = find_survey(database_session, survey_id)
            if survey is None:
                abort(404)
            is_locked = survey_has_responses(database_session, survey_id)
            if request.method == "POST":
                try:
                    add_question(
                        database_session,
                        survey_id,
                        request.form.get("content", ""),
                        request.form.get("question_type", ""),
                        request.form.get("choices"),
                    )
                except ValidationError as error:
                    abort(400, str(error))
                return redirect(
                    url_for("manage_questions", survey_id=survey_id, _anchor="add-question")
                )
            return render_template("surveys/manage_questions.html", survey=survey, is_locked=is_locked)
        finally:
            database_session.close()

    @application.post("/delete_question/<int:question_id>")
    @role_required("teacher")
    def delete_question_page(question_id: int):
        database_session = open_database_session()
        try:
            try:
                survey_id = delete_question(database_session, question_id)
            except ValidationError as error:
                abort(400, str(error))
            if survey_id is None:
                abort(404)
            return redirect(
                url_for("manage_questions", survey_id=survey_id, _anchor="add-question")
            )
        finally:
            database_session.close()

    @application.route("/survey/<int:survey_id>", methods=["GET", "POST"])
    @role_required("student")
    def complete_survey(survey_id: int):
        student = g.current_user.student
        if student is None:
            abort(403, "该学生账户尚未关联学生资料，请联系教师。")
        database_session = open_database_session()
        try:
            survey = find_survey(database_session, survey_id)
            if survey is None:
                abort(404)
            if has_submitted_survey(database_session, student.id, survey_id):
                return render_template("surveys/already_submitted.html", survey=survey)
            if request.method == "POST":
                submitted_answers = {
                    question.id: request.form.get(f"answer_{question.id}")
                    for question in survey.questions
                }
                try:
                    submit_survey_answers(database_session, student.id, survey, submitted_answers)
                except DuplicateSubmissionError:
                    return render_template("surveys/already_submitted.html", survey=survey), 409
                except ValidationError as error:
                    abort(400, str(error))
                session["last_submission_survey_id"] = survey.id
                return redirect(url_for("submission_complete"))
            return render_template("surveys/complete_survey.html", survey=survey)
        finally:
            database_session.close()

    @application.route("/thank_you")
    @role_required("student")
    def submission_complete():
        if "last_submission_survey_id" not in session:
            return redirect(url_for("student_dashboard"))
        return render_template("surveys/submission_complete.html")

    @application.route("/confirm_delete_survey/<int:survey_id>", methods=["GET", "POST"])
    @role_required("teacher")
    def delete_survey_confirmation(survey_id: int):
        database_session = open_database_session()
        try:
            survey = find_survey(database_session, survey_id)
            if survey is None:
                abort(404)
            if request.method == "POST":
                delete_survey(database_session, survey)
                return redirect(url_for("teacher_dashboard"))
            return render_template("surveys/delete_survey_confirmation.html", survey=survey)
        finally:
            database_session.close()

    @application.route("/preview_survey/<int:survey_id>")
    @role_required("teacher")
    def survey_preview(survey_id: int):
        database_session = open_database_session()
        try:
            survey = find_survey(database_session, survey_id)
            if survey is None:
                abort(404)
            return render_template("surveys/survey_preview.html", survey=survey)
        finally:
            database_session.close()
