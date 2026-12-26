"""Offline SQLite recovery helper. Stop both web and scheduler before use.

Usage: .venv\\Scripts\\python.exe restore_sqlite_backup.py instance\\backups\\tdp_backup_....sqlite3
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def _quick_check(path: Path) -> str:
    connection = sqlite3.connect(str(path), timeout=30)
    try:
        result = connection.execute("PRAGMA quick_check").fetchone()
        return str(result[0]) if result else "no result"
    finally:
        connection.close()


def main() -> int:
    if len(sys.argv) != 2:
        print("Penggunaan: python restore_sqlite_backup.py <file-backup.sqlite3>")
        return 2
    backup = Path(sys.argv[1]).expanduser().resolve()
    if not backup.is_file() or backup.suffix.lower() != ".sqlite3" or not backup.name.startswith("tdp_backup_"):
        print("File harus berupa backup SQLite The Daily Philosopher dengan nama tdp_backup_*.sqlite3.")
        return 2
    raw_url = os.getenv("DATABASE_URL", "")
    if not raw_url:
        print("DATABASE_URL tidak ditemukan di .env.")
        return 2
    url = make_url(raw_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        print("Skrip ini hanya memulihkan database SQLite berbasis file. Untuk PostgreSQL, gunakan pg_restore sesuai README.")
        return 2
    if url.database.startswith("file:"):
        print("SQLite URI khusus (file:) belum didukung oleh skrip pemulihan ini.")
        return 2
    database = Path(url.database)
    if not database.is_absolute():
        # Flask-SQLAlchemy resolves sqlite:///relative.db against the Flask
        # instance directory, not the project root.
        database = (ROOT / "instance" / database).resolve()
    else:
        database = database.resolve()
    if backup == database:
        print("File backup tidak boleh sama dengan file database aktif.")
        return 2

    try:
        result = _quick_check(backup)
        if result != "ok":
            print(f"Backup tidak lolos pemeriksaan: {result}")
            return 1
    except sqlite3.Error as exc:
        print(f"Backup tidak dapat dibaca: {exc}")
        return 1

    database.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    safety_copy = database.with_name(f"{database.name}.before-restore-{stamp}")
    temp_restore = database.with_name(f"{database.name}.restore-tmp")
    try:
        if database.exists():
            current_db = sqlite3.connect(str(database), timeout=30)
            safety_db = sqlite3.connect(str(safety_copy), timeout=30)
            try:
                current_db.backup(safety_db, pages=256, sleep=0.05)
                prior_check = safety_db.execute("PRAGMA quick_check").fetchone()
                if not prior_check or prior_check[0] != "ok":
                    raise RuntimeError("Salinan keamanan database lama tidak lolos quick_check.")
            finally:
                safety_db.close()
                current_db.close()
            if os.name != "nt":
                safety_copy.chmod(0o600)
        shutil.copy2(backup, temp_restore)
        if os.name != "nt":
            temp_restore.chmod(0o600)
        result = _quick_check(temp_restore)
        if result != "ok":
            raise RuntimeError("Salinan sementara tidak lolos PRAGMA quick_check.")
        # The application must be stopped, so replacing the main file is atomic.
        for suffix in ("-wal", "-shm"):
            Path(str(database) + suffix).unlink(missing_ok=True)
        temp_restore.replace(database)
    except Exception as exc:
        temp_restore.unlink(missing_ok=True)
        print(f"Pemulihan gagal: {exc}")
        if safety_copy.exists():
            print(f"Salinan database sebelum pemulihan tetap tersedia: {safety_copy}")
        return 1

    print("Pemulihan SQLite berhasil.")
    print(f"Database: {database}")
    print(f"Sumber backup: {backup}")
    if safety_copy.exists():
        print(f"Salinan database sebelum pemulihan: {safety_copy}")
    print("Jalankan run.bat setelah memeriksa folder database.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
