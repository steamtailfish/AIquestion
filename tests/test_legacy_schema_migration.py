"""Regression coverage for upgrading databases created by earlier app builds."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]


class LegacySchemaMigrationTests(unittest.TestCase):
    def test_legacy_users_table_is_upgraded_before_registration(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_file = Path(temporary_directory) / "legacy.db"
            connection = sqlite3.connect(database_file)
            try:
                # This is the shape that caused the reported registration crash:
                # it predates password hashes and account creation timestamps.
                connection.execute(
                    """
                    CREATE TABLE users (
                        id INTEGER NOT NULL PRIMARY KEY,
                        name VARCHAR(50) NOT NULL,
                        email VARCHAR(100) NOT NULL UNIQUE,
                        role VARCHAR(50) NOT NULL
                    )
                    """
                )
                connection.execute(
                    "INSERT INTO users (name, email, role) VALUES (?, ?, ?)",
                    ("Legacy Teacher", "legacy@example.test", "教师"),
                )
                connection.execute(
                    """
                    CREATE TABLE analysis_reports (
                        id INTEGER NOT NULL PRIMARY KEY,
                        survey_id INTEGER NOT NULL,
                        content TEXT NOT NULL
                    )
                    """
                )
                connection.commit()
            finally:
                connection.close()

            environment = os.environ.copy()
            environment["AIQUESTION_DATABASE"] = str(database_file)
            environment["AIQUESTION_SECRET_KEY"] = "test-secret-at-least-thirty-two-characters-long"
            startup_code = """
from questionnaire_app import create_application
from questionnaire_app.database import open_database_session
from questionnaire_app.survey_service import register_student_account

create_application()
database_session = open_database_session()
try:
    account = register_student_account(
        database_session,
        'New Student',
        'new.student@example.test',
        'a-safe-test-password',
    )
    print(account.email)
finally:
    database_session.close()
"""
            result = subprocess.run(
                [sys.executable, "-c", startup_code],
                cwd=PROJECT_DIRECTORY,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("new.student@example.test", result.stdout)

            connection = sqlite3.connect(database_file)
            try:
                user_columns = {
                    row[1] for row in connection.execute("PRAGMA table_info(users)")
                }
                self.assertTrue(
                    {
                        "name",
                        "password_hash",
                        "phone",
                        "school",
                        "birthday",
                        "student_number",
                        "region",
                        "role",
                        "created_at",
                    }
                    <= user_columns
                )
                user_indexes = {
                    row[1] for row in connection.execute("PRAGMA index_list(users)")
                }
                self.assertIn("uq_users_phone", user_indexes)
                self.assertIn("uq_users_student_number", user_indexes)
                report_columns = {
                    row[1] for row in connection.execute("PRAGMA table_info(analysis_reports)")
                }
                self.assertTrue(
                    {"survey_id", "answer_count", "content", "generated_at"} <= report_columns
                )
                report_indexes = {
                    row[1] for row in connection.execute("PRAGMA index_list(analysis_reports)")
                }
                self.assertIn("uq_analysis_reports_survey_id", report_indexes)
                role = connection.execute(
                    "SELECT role FROM users WHERE email = 'legacy@example.test'"
                ).fetchone()[0]
                self.assertEqual(role, "teacher")
            finally:
                connection.close()


if __name__ == "__main__":
    unittest.main()
