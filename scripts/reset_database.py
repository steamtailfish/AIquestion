"""Permanently remove the SQLite database selected by the current configuration.

Usage: ``python scripts/reset_database.py --confirm``
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
if str(PROJECT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIRECTORY))

from questionnaire_app.configuration.settings import DATABASE_FILE


def reset_database(database_file: Path) -> list[Path]:
    """Delete one explicit SQLite database file and its SQLite sidecar files."""
    target = database_file.expanduser().resolve()
    if target.exists() and target.is_dir():
        raise RuntimeError(f"数据库路径指向目录，已拒绝删除：{target}")

    removed_files: list[Path] = []
    for candidate in (
        target,
        Path(f"{target}-wal"),
        Path(f"{target}-shm"),
        Path(f"{target}-journal"),
    ):
        if candidate.is_file():
            candidate.unlink()
            removed_files.append(candidate)
    return removed_files


def main() -> None:
    parser = argparse.ArgumentParser(
        description="永久删除当前配置所指向的 SQLite 数据库。"
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="确认永久删除数据库及其 SQLite 辅助文件。",
    )
    arguments = parser.parse_args()
    target = DATABASE_FILE.expanduser().resolve()
    if not arguments.confirm:
        parser.error(
            f"此操作会永久删除当前数据库：{target}\n"
            "请先停止 Flask 服务，再使用 --confirm 明确确认。"
        )

    removed_files = reset_database(target)
    if removed_files:
        print("已永久删除以下数据库文件：")
        for removed_file in removed_files:
            print(f"  {removed_file}")
    else:
        print(f"当前数据库不存在，无需删除：{target}")
    print("下次启动应用时会自动创建空数据库结构。")


if __name__ == "__main__":
    main()
