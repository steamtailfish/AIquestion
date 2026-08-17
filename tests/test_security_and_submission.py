"""Integration tests for account boundaries and answer integrity."""

from __future__ import annotations

import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from uuid import uuid4

from sqlalchemy import text

class SecurityAndSubmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary_directory = tempfile.TemporaryDirectory()
        os.environ["AIQUESTION_DATABASE"] = str(
            Path(cls.temporary_directory.name) / "questionnaire-test.db"
        )
        os.environ["AIQUESTION_SECRET_KEY"] = "test-secret-at-least-thirty-two-characters-long"
        os.environ.pop("DEEPSEEK_API_KEY", None)

        from questionnaire_app import create_application
        from questionnaire_app.database import database_engine, open_database_session
        from questionnaire_app.survey_service import (
            ValidationError,
            add_question,
            authenticate_user,
            create_survey,
            create_teacher_account,
            delete_question,
            find_survey,
            register_student_account,
            reset_teacher_password,
            submit_survey_answers,
        )

        cls.database_engine = database_engine
        cls.open_database_session = staticmethod(open_database_session)
        cls.ValidationError = ValidationError
        cls.add_question = staticmethod(add_question)
        cls.authenticate_user = staticmethod(authenticate_user)
        cls.create_teacher_account = staticmethod(create_teacher_account)
        cls.delete_question = staticmethod(delete_question)
        cls.register_student_account = staticmethod(register_student_account)
        cls.create_survey = staticmethod(create_survey)
        cls.find_survey = staticmethod(find_survey)
        cls.reset_teacher_password = staticmethod(reset_teacher_password)
        cls.submit_survey_answers = staticmethod(submit_survey_answers)
        cls.app = create_application()
        cls.app.config["TESTING"] = True

        database_session = cls.open_database_session()
        try:
            create_teacher_account(
                database_session,
                "Test Teacher",
                "teacher@example.test",
                "a-safe-test-password",
            )
        finally:
            database_session.close()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.database_engine.dispose()
        cls.temporary_directory.cleanup()

    def _csrf_token(self, client, path: str) -> str:
        response = client.get(path)
        self.assertEqual(response.status_code, 200)
        with client.session_transaction() as state:
            return state["_csrf_token"]

    def _login(self, client, identifier: str, password: str) -> None:
        token = self._csrf_token(client, "/login")
        response = client.post(
            "/login",
            data={"csrf_token": token, "identifier": identifier, "password": password},
        )
        self.assertEqual(response.status_code, 302)

    def test_anonymous_requests_cannot_reach_teacher_routes(self) -> None:
        client = self.app.test_client()
        self.assertEqual(client.get("/create_survey").status_code, 302)
        self.assertEqual(client.get("/teacher_index").status_code, 302)
        self.assertEqual(client.post("/create_survey").status_code, 400)

    def test_student_can_self_register_but_cannot_access_teacher_data(self) -> None:
        client = self.app.test_client()
        token = self._csrf_token(client, "/register")
        email = f"student-{uuid4().hex}@example.test"
        phone = f"139{uuid4().int % 100_000_000:08d}"
        response = client.post(
            "/register",
            data={
                "csrf_token": token,
                "name": "Test Student",
                "email": email,
                "phone": phone,
                "password": "another-safe-password",
            },
        )
        self.assertEqual(response.status_code, 200)

        student_client = self.app.test_client()
        self._login(student_client, phone, "another-safe-password")
        self.assertEqual(student_client.get("/teacher_index").status_code, 403)
        self.assertEqual(student_client.get("/view_student_answers/1").status_code, 403)

    def test_login_failure_is_rendered_as_a_dialog(self) -> None:
        client = self.app.test_client()
        token = self._csrf_token(client, "/login")
        response = client.post(
            "/login",
            data={
                "csrf_token": token,
                "identifier": "teacher@example.test",
                "password": "not-the-right-password",
            },
        )
        self.assertEqual(response.status_code, 401)
        page = response.get_data(as_text=True)
        self.assertIn('id="login_error_dialog"', page)
        self.assertIn("账号或密码不正确", page)

    def test_registration_conflicts_are_explained_in_a_dialog(self) -> None:
        existing_email = f"existing-{uuid4().hex}@example.test"
        existing_phone = f"138{uuid4().int % 100_000_000:08d}"
        database_session = self.open_database_session()
        try:
            self.register_student_account(
                database_session,
                "Existing Student",
                existing_email,
                "an-existing-safe-password",
                existing_phone,
            )
        finally:
            database_session.close()

        client = self.app.test_client()
        token = self._csrf_token(client, "/register")
        response = client.post(
            "/register",
            data={
                "csrf_token": token,
                "name": "Phone Conflict",
                "email": f"new-{uuid4().hex}@example.test",
                "phone": existing_phone,
                "password": "another-safe-password",
            },
        )
        self.assertEqual(response.status_code, 400)
        page = response.get_data(as_text=True)
        self.assertIn('id="account_conflict_dialog"', page)
        self.assertIn("该手机号已经有账户", page)

        token = self._csrf_token(client, "/register")
        response = client.post(
            "/register",
            data={
                "csrf_token": token,
                "name": "Email Conflict",
                "email": existing_email,
                "phone": f"137{uuid4().int % 100_000_000:08d}",
                "password": "another-safe-password",
            },
        )
        self.assertEqual(response.status_code, 400)
        page = response.get_data(as_text=True)
        self.assertIn('id="account_conflict_dialog"', page)
        self.assertIn("该邮箱已经有账户", page)

    def test_profile_updates_contact_details_and_password_separately(self) -> None:
        identifier = uuid4().hex
        old_email = f"profile-{identifier}@example.test"
        old_phone = f"136{uuid4().int % 100_000_000:08d}"
        new_email = f"updated-{identifier}@example.test"
        new_phone = f"135{uuid4().int % 100_000_000:08d}"
        school = "Questionnaire University"
        birthday = "2001-09-12"
        student_number = f"S{uuid4().int % 100_000_000:08d}"
        region = "上海市 · 浦东新区"
        old_password = "an-old-profile-password"
        new_password = "a-new-profile-password"
        database_session = self.open_database_session()
        try:
            account = self.register_student_account(
                database_session,
                "Profile Student",
                old_email,
                old_password,
                old_phone,
            )
            account_id = account.id
        finally:
            database_session.close()

        client = self.app.test_client()
        self._login(client, old_email, old_password)
        token = self._csrf_token(client, "/profile")
        response = client.post(
            "/profile",
            data={
                "csrf_token": token,
                "email": new_email,
                "phone": new_phone,
                "school": school,
                "birthday": birthday,
                "student_number": student_number,
                "region": region,
            },
        )
        self.assertEqual(response.status_code, 302)

        database_session = self.open_database_session()
        try:
            row = database_session.execute(
                text(
                    "SELECT users.email, users.phone, users.school, users.birthday, "
                    "users.student_number, users.region, students.email "
                    "FROM users JOIN students ON students.user_id = users.id "
                    "WHERE users.id = :account_id"
                ),
                {"account_id": account_id},
            ).one()
        finally:
            database_session.close()
        self.assertEqual(
            tuple(row),
            (new_email, new_phone, school, birthday, student_number, region, new_email),
        )

        token = self._csrf_token(client, "/change-password")
        response = client.post(
            "/change-password",
            data={
                "csrf_token": token,
                "current_password": old_password,
                "new_password": new_password,
                "confirm_password": new_password,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/profile", response.headers["Location"])

        old_client = self.app.test_client()
        token = self._csrf_token(old_client, "/login")
        response = old_client.post(
            "/login",
            data={"csrf_token": token, "identifier": old_email, "password": old_password},
        )
        self.assertEqual(response.status_code, 401)
        self.assertIn('id="login_error_dialog"', response.get_data(as_text=True))

        email_client = self.app.test_client()
        self._login(email_client, new_email, new_password)
        phone_client = self.app.test_client()
        self._login(phone_client, new_phone, new_password)

    def test_profile_conflicts_render_an_explanatory_dialog(self) -> None:
        identifier = uuid4().hex
        email = f"profile-conflict-{identifier}@example.test"
        password = "a-profile-conflict-password"
        database_session = self.open_database_session()
        try:
            self.register_student_account(
                database_session,
                "Profile Conflict",
                email,
                password,
                f"134{uuid4().int % 100_000_000:08d}",
            )
        finally:
            database_session.close()

        client = self.app.test_client()
        self._login(client, email, password)
        token = self._csrf_token(client, "/profile")
        response = client.post(
            "/profile",
            data={
                "csrf_token": token,
                "email": "teacher@example.test",
                "phone": "",
                "school": "",
                "birthday": "",
                "student_number": "",
                "region": "",
            },
        )
        self.assertEqual(response.status_code, 400)
        page = response.get_data(as_text=True)
        self.assertIn('id="account_conflict_dialog"', page)
        self.assertIn("该邮箱已被其他账户使用", page)

    def test_change_password_requires_current_password_and_confirmation(self) -> None:
        identifier = uuid4().hex
        email = f"password-{identifier}@example.test"
        old_password = "a-password-page-old-password"
        database_session = self.open_database_session()
        try:
            self.register_student_account(
                database_session,
                "Password Student",
                email,
                old_password,
            )
        finally:
            database_session.close()

        client = self.app.test_client()
        self._login(client, email, old_password)
        self.assertIn("确认新密码", client.get("/change-password").get_data(as_text=True))
        token = self._csrf_token(client, "/change-password")
        response = client.post(
            "/change-password",
            data={
                "csrf_token": token,
                "current_password": old_password,
                "new_password": "a-different-password",
                "confirm_password": "not-the-same-password",
            },
        )
        self.assertEqual(response.status_code, 400)
        page = response.get_data(as_text=True)
        self.assertIn('id="password_error_dialog"', page)
        self.assertIn("两次输入的新密码不一致", page)

    def test_complete_survey_is_atomic_and_single_submit(self) -> None:
        identifier = uuid4().hex
        database_session = self.open_database_session()
        try:
            survey = self.create_survey(database_session, f"Survey {identifier}", "Description")
            survey_id = survey.id
            selection_question = self.add_question(
                database_session,
                survey.id,
                "Pick one",
                "选择题",
                "Yes,No",
            )
            selection_question_id = selection_question.id
            free_text_question = self.add_question(
                database_session,
                survey.id,
                "Explain",
                "问答题",
            )
            free_text_question_id = free_text_question.id
            email = f"respondent-{identifier}@example.test"
            self.register_student_account(
                database_session,
                "Respondent",
                email,
                "a-third-safe-password",
            )
        finally:
            database_session.close()

        client = self.app.test_client()
        self._login(client, email, "a-third-safe-password")
        token = self._csrf_token(client, f"/survey/{survey_id}")
        response = client.post(
            f"/survey/{survey_id}",
            data={
                "csrf_token": token,
                f"answer_{selection_question_id}": "Yes",
                f"answer_{free_text_question_id}": "Useful lesson",
            },
        )
        self.assertEqual(response.status_code, 302)

        response = client.post(
            f"/survey/{survey_id}",
            data={"csrf_token": token},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("已提交过", response.get_data(as_text=True))

        database_session = self.open_database_session()
        try:
            answer_count = database_session.execute(
                text("SELECT COUNT(*) FROM answers WHERE question_id IN (:first, :second)"),
                {"first": selection_question_id, "second": free_text_question_id},
            ).scalar_one()
        finally:
            database_session.close()
        self.assertEqual(answer_count, 2)

    def test_invalid_multiple_choice_definition_is_rejected(self) -> None:
        database_session = self.open_database_session()
        try:
            survey = self.create_survey(database_session, f"Invalid {uuid4().hex}", "Description")
            with self.assertRaises(self.ValidationError):
                self.add_question(
                    database_session,
                    survey.id,
                    "Broken question",
                    "选择题",
                    "Only one choice",
                )
        finally:
            database_session.close()

    def test_questions_cannot_change_after_a_response_is_received(self) -> None:
        identifier = uuid4().hex
        database_session = self.open_database_session()
        try:
            survey = self.create_survey(database_session, f"Locked {identifier}", "Description")
            survey_id = survey.id
            question = self.add_question(
                database_session,
                survey_id,
                "Initial question",
                "问答题",
            )
            account = self.register_student_account(
                database_session,
                "Locked Respondent",
                f"locked-{identifier}@example.test",
                "a-sixth-safe-password",
            )
            survey = self.find_survey(database_session, survey_id)
            self.assertIsNotNone(survey)
            self.assertIsNotNone(account.student)
            self.submit_survey_answers(
                database_session,
                account.student.id,
                survey,
                {question.id: "Completed before edits"},
            )

            with self.assertRaises(self.ValidationError):
                self.add_question(
                    database_session,
                    survey_id,
                    "Late question",
                    "问答题",
                )
            with self.assertRaises(self.ValidationError):
                self.delete_question(database_session, question.id)
        finally:
            database_session.close()

        teacher_client = self.app.test_client()
        self._login(teacher_client, "teacher@example.test", "a-safe-test-password")
        response = teacher_client.get(f"/add_question/{survey_id}")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn("题目已锁定", page)
        self.assertNotIn('id="question_type"', page)

    def test_teacher_can_delete_an_unanswered_question(self) -> None:
        database_session = self.open_database_session()
        try:
            survey = self.create_survey(database_session, f"Delete {uuid4().hex}", "Description")
            question = self.add_question(
                database_session,
                survey.id,
                "Temporary question",
                "问答题",
            )
            survey_id = survey.id
            question_id = question.id
        finally:
            database_session.close()

        teacher_client = self.app.test_client()
        self._login(teacher_client, "teacher@example.test", "a-safe-test-password")
        token = self._csrf_token(teacher_client, f"/add_question/{survey_id}")
        response = teacher_client.post(
            f"/delete_question/{question_id}",
            data={"csrf_token": token},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(f"/add_question/{survey_id}", response.headers["Location"])

        database_session = self.open_database_session()
        try:
            from questionnaire_app.models import Question

            self.assertIsNone(database_session.get(Question, question_id))
        finally:
            database_session.close()

    def test_legacy_teacher_password_can_be_set_by_administrator(self) -> None:
        identifier = uuid4().hex
        email = f"teacher-reset-{identifier}@example.test"
        database_session = self.open_database_session()
        try:
            self.create_teacher_account(
                database_session,
                "Reset Teacher",
                email,
                "original-safe-password",
            )
            teacher = self.reset_teacher_password(
                database_session,
                email,
                "replacement-safe-password",
            )
            self.assertEqual(teacher.email, email)
            self.assertIsNotNone(
                self.authenticate_user(
                    database_session,
                    email,
                    "replacement-safe-password",
                )
            )
        finally:
            database_session.close()

    def test_analysis_uses_a_snapshot_before_closing_the_database_session(self) -> None:
        """The AI call must not lazy-load answer relations after session close."""
        identifier = uuid4().hex
        database_session = self.open_database_session()
        try:
            survey = self.create_survey(database_session, f"Analysis {identifier}", "Description")
            survey_id = survey.id
            question = self.add_question(
                database_session,
                survey_id,
                "What should improve?",
                "问答题",
            )
            account = self.register_student_account(
                database_session,
                "Analysis Student",
                f"analysis-{identifier}@example.test",
                "a-seventh-safe-password",
            )
            survey = self.find_survey(database_session, survey_id)
            self.assertIsNotNone(survey)
            self.assertIsNotNone(account.student)
            self.submit_survey_answers(
                database_session,
                account.student.id,
                survey,
                {question.id: "More worked examples"},
            )
        finally:
            database_session.close()

        class FakeCompletions:
            def create(self, **_kwargs):
                return types.SimpleNamespace(
                    choices=[
                        types.SimpleNamespace(
                            message=types.SimpleNamespace(
                                content=(
                                    '{"overview":"整体反馈积极，但示例讲解仍可加强。",'
                                    '"highlights":["多数参与者认可课程节奏。"],'
                                    '"strengths":["互动环节获得积极反馈。"],'
                                    '"challenges":[{"title":"示例不足",'
                                    '"evidence":"多份答卷希望增加例题。",'
                                    '"impact":"可能影响知识迁移。"}],'
                                    '"recommendations":[{"priority":"高",'
                                    '"action":"每节课加入一个完整例题",'
                                    '"rationale":"回应重复出现的学习需求。"}],'
                                    '"student_support":[{"need":"理解抽象概念",'
                                    '"suggestion":"提供课后微练习和答疑。"}]}'
                                )
                            )
                        )
                    ]
                )

        class FakeOpenAI:
            def __init__(self, **_kwargs):
                self.chat = types.SimpleNamespace(completions=FakeCompletions())

        previous_openai = sys.modules.get("openai")
        fake_openai = types.ModuleType("openai")
        fake_openai.OpenAI = FakeOpenAI
        sys.modules["openai"] = fake_openai
        previous_api_key = self.app.config["DEEPSEEK_API_KEY"]
        self.app.config["DEEPSEEK_API_KEY"] = "test-token"
        try:
            teacher_client = self.app.test_client()
            self._login(teacher_client, "teacher@example.test", "a-safe-test-password")
            analysis_page = teacher_client.get(f"/view_student_answers/{survey_id}")
            self.assertIn("AI Thinking", analysis_page.get_data(as_text=True))
            token = self._csrf_token(teacher_client, f"/view_student_answers/{survey_id}")
            response = teacher_client.post(
                f"/analyze_survey/{survey_id}",
                data={"csrf_token": token},
            )
            self.assertEqual(response.status_code, 200)
            report_page = response.get_data(as_text=True)
            self.assertIn("整体反馈积极，但示例讲解仍可加强", report_page)
            self.assertIn("关键发现", report_page)
            self.assertIn("优先行动清单", report_page)
            self.assertIn("学生支持建议", report_page)
        finally:
            self.app.config["DEEPSEEK_API_KEY"] = previous_api_key
            if previous_openai is None:
                del sys.modules["openai"]
            else:
                sys.modules["openai"] = previous_openai

    def test_navigation_pages_and_error_page_render(self) -> None:
        identifier = uuid4().hex
        database_session = self.open_database_session()
        try:
            survey = self.create_survey(database_session, f"Navigation {identifier}", "Description")
            survey_id = survey.id
            self.add_question(
                database_session,
                survey_id,
                "Pick one",
                "选择题",
                "Yes,No",
            )
        finally:
            database_session.close()

        teacher_client = self.app.test_client()
        self._login(teacher_client, "teacher@example.test", "a-safe-test-password")
        for route, expected_text in (
            ("/teacher_index", "管理你的问卷调研"),
            (f"/add_question/{survey_id}", "返回教师中心"),
            (f"/preview_survey/{survey_id}", "返回题目编辑"),
            (f"/view_student_answers/{survey_id}", "返回教师中心"),
            (f"/confirm_delete_survey/{survey_id}", "取消并返回"),
        ):
            response = teacher_client.get(route)
            self.assertEqual(response.status_code, 200)
            self.assertIn(expected_text, response.get_data(as_text=True))

        editor_page = teacher_client.get(f"/add_question/{survey_id}").get_data(as_text=True)
        self.assertIn("＋ 添加一个选项", editor_page)
        self.assertNotIn("请用英文逗号分隔", editor_page)
        self.assertIn("question-delete-button", editor_page)

        response = teacher_client.get("/page-that-does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertIn("返回上一页", response.get_data(as_text=True))
        self.assertIn("没有找到你要访问的页面或问卷", response.get_data(as_text=True))

        email = f"navigation-student-{identifier}@example.test"
        database_session = self.open_database_session()
        try:
            self.register_student_account(
                database_session,
                "Navigation Student",
                email,
                "a-fifth-safe-password",
            )
        finally:
            database_session.close()
        student_client = self.app.test_client()
        self._login(student_client, email, "a-fifth-safe-password")
        response = student_client.get("/student_index")
        self.assertEqual(response.status_code, 200)
        self.assertIn("选择一份问卷开始参与", response.get_data(as_text=True))
        response = student_client.get(f"/survey/{survey_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("返回问卷广场", response.get_data(as_text=True))

    def test_public_registration_cannot_claim_a_legacy_student_profile(self) -> None:
        from questionnaire_app.models import Student

        email = f"legacy-{uuid4().hex}@example.test"
        database_session = self.open_database_session()
        try:
            database_session.add(Student(name="Legacy", email=email))
            database_session.commit()
            with self.assertRaises(self.ValidationError):
                self.register_student_account(
                    database_session,
                    "Impostor",
                    email,
                    "a-fourth-safe-password",
                )
        finally:
            database_session.close()


if __name__ == "__main__":
    unittest.main()
