"""Regression coverage for the additive local demonstration-data script."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]


class DemoSeedScriptTests(unittest.TestCase):
    def test_seed_script_creates_demo_records_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_file = Path(temporary_directory) / "demo.db"
            environment = os.environ.copy()
            environment["AIQUESTION_DATABASE"] = str(database_file)
            environment["AIQUESTION_SECRET_KEY"] = "test-secret-at-least-thirty-two-characters-long"
            environment.pop("DEEPSEEK_API_KEY", None)
            command = [sys.executable, "scripts/seed_demo_data.py"]

            first_run = subprocess.run(
                command,
                cwd=PROJECT_DIRECTORY,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual(first_run.returncode, 0, first_run.stderr)
            self.assertIn("新增教师账户：1", first_run.stdout)
            self.assertIn("新增参与者账户：12", first_run.stdout)
            self.assertIn("新增答卷：36；新增回答：144", first_run.stdout)

            connection = sqlite3.connect(database_file)
            try:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 13)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM students").fetchone()[0], 12)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM surveys").fetchone()[0], 3)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM questions").fetchone()[0], 12)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM answers").fetchone()[0], 144)
            finally:
                connection.close()

            second_run = subprocess.run(
                command,
                cwd=PROJECT_DIRECTORY,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual(second_run.returncode, 0, second_run.stderr)
            self.assertIn("新增教师账户：0", second_run.stdout)
            self.assertIn("新增参与者账户：0", second_run.stdout)
            self.assertIn("新增答卷：0；新增回答：0", second_run.stdout)

            connection = sqlite3.connect(database_file)
            try:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 13)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM surveys").fetchone()[0], 3)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM answers").fetchone()[0], 144)
            finally:
                connection.close()

    def test_reset_script_requires_confirmation_and_removes_only_selected_database(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_file = Path(temporary_directory) / "reset-demo.db"
            sqlite3.connect(database_file).close()
            sidecar_files = [
                Path(f"{database_file}-wal"),
                Path(f"{database_file}-shm"),
                Path(f"{database_file}-journal"),
            ]
            for sidecar_file in sidecar_files:
                sidecar_file.write_text("temporary", encoding="utf-8")

            environment = os.environ.copy()
            environment["AIQUESTION_DATABASE"] = str(database_file)
            reset_command = [sys.executable, "scripts/reset_database.py"]
            unconfirmed_run = subprocess.run(
                reset_command,
                cwd=PROJECT_DIRECTORY,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertNotEqual(unconfirmed_run.returncode, 0)
            self.assertTrue(database_file.exists())

            confirmed_run = subprocess.run(
                [*reset_command, "--confirm"],
                cwd=PROJECT_DIRECTORY,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
            self.assertEqual(confirmed_run.returncode, 0, confirmed_run.stderr)
            self.assertIn("已永久删除以下数据库文件", confirmed_run.stdout)
            self.assertFalse(database_file.exists())
            self.assertTrue(all(not sidecar_file.exists() for sidecar_file in sidecar_files))

if __name__ == "__main__":
    unittest.main()
