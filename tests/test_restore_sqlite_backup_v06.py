import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path


def make_database(path: Path, value: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.execute("CREATE TABLE IF NOT EXISTS recovery_test (value TEXT NOT NULL)")
        connection.execute("DELETE FROM recovery_test")
        connection.execute("INSERT INTO recovery_test(value) VALUES (?)", (value,))
        connection.commit()
    finally:
        connection.close()


def read_value(path: Path) -> str:
    connection = sqlite3.connect(path)
    try:
        return connection.execute("SELECT value FROM recovery_test").fetchone()[0]
    finally:
        connection.close()


def run_restore(project: Path, backup: Path):
    env = os.environ.copy()
    env.pop("DATABASE_URL", None)
    return subprocess.run(
        [sys.executable, str(project / "restore_sqlite_backup.py"), str(backup)],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_restore_uses_flask_instance_path_and_keeps_safety_snapshot(tmp_path):
    project = tmp_path / "project"
    instance = project / "instance"
    backups = instance / "backups"
    backups.mkdir(parents=True)
    shutil.copy2(Path(__file__).resolve().parents[1] / "restore_sqlite_backup.py", project / "restore_sqlite_backup.py")
    (project / ".env").write_text("DATABASE_URL=sqlite:///daily_philosopher.db\n", encoding="utf-8")

    active_db = instance / "daily_philosopher.db"
    backup = backups / "tdp_backup_test.sqlite3"
    make_database(active_db, "existing")
    make_database(backup, "recovered")

    result = run_restore(project, backup)
    assert result.returncode == 0, result.stdout + result.stderr
    assert read_value(active_db) == "recovered"
    assert list(instance.glob("daily_philosopher.db.before-restore-*"))


def test_invalid_backup_is_rejected_without_changing_database(tmp_path):
    project = tmp_path / "project"
    instance = project / "instance"
    backups = instance / "backups"
    backups.mkdir(parents=True)
    shutil.copy2(Path(__file__).resolve().parents[1] / "restore_sqlite_backup.py", project / "restore_sqlite_backup.py")
    (project / ".env").write_text("DATABASE_URL=sqlite:///daily_philosopher.db\n", encoding="utf-8")

    active_db = instance / "daily_philosopher.db"
    invalid_backup = backups / "tdp_backup_invalid.sqlite3"
    make_database(active_db, "keep-this")
    invalid_backup.write_text("not a database", encoding="utf-8")

    result = run_restore(project, invalid_backup)
    assert result.returncode != 0
    assert read_value(active_db) == "keep-this"
