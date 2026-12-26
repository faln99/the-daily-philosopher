"""Database backup and integrity helpers for The Daily Philosopher.

SQLite uses the online backup API so a live database is copied consistently.
PostgreSQL requires pg_dump and pg_restore to be installed on the host.
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import make_url

from .extensions import db


def _restrict_permissions(path: Path, *, directory: bool = False) -> None:
    # Backups can contain all user and editorial data. Restrict local POSIX
    # permissions; Windows access remains governed by the directory ACL.
    if os.name != "nt":
        try:
            path.chmod(0o700 if directory else 0o600)
        except OSError:
            pass


def backup_directory(app) -> Path:
    configured = os.getenv("DATABASE_BACKUP_DIR", "").strip()
    path = Path(configured).expanduser() if configured else Path(app.instance_path) / "backups"
    if not path.is_absolute():
        path = Path(app.instance_path) / path
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = path.resolve()
    _restrict_permissions(path, directory=True)
    return path


def _timestamp_name(prefix: str, suffix: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return f"tdp_{prefix}_{stamp}.{suffix}"


def _sqlite_backup(app) -> Path:
    engine = db.engine
    if engine.dialect.name != "sqlite":
        raise RuntimeError("Koneksi aktif bukan SQLite.")
    raw = engine.raw_connection()
    source = getattr(raw, "driver_connection", None) or getattr(raw, "connection", raw)
    target_path = backup_directory(app) / _timestamp_name("backup", "sqlite3")
    target = None
    try:
        target = sqlite3.connect(str(target_path))
        source.backup(target, pages=256, sleep=0.05)
        check = target.execute("PRAGMA quick_check").fetchone()
        if not check or check[0] != "ok":
            raise RuntimeError(f"Pemeriksaan SQLite pada salinan gagal: {check[0] if check else 'tidak ada hasil'}")
        target.commit()
        _restrict_permissions(target_path)
    except Exception:
        if target_path.exists():
            target_path.unlink(missing_ok=True)
        raise
    finally:
        if target is not None:
            target.close()
        raw.close()
    return target_path


def _postgres_backup(app) -> Path:
    url = make_url(app.config["SQLALCHEMY_DATABASE_URI"])
    pg_dump = shutil.which(os.getenv("PG_DUMP_PATH", "pg_dump"))
    pg_restore = shutil.which(os.getenv("PG_RESTORE_PATH", "pg_restore"))
    if not pg_dump or not pg_restore:
        raise RuntimeError("Backup PostgreSQL memerlukan pg_dump dan pg_restore yang tersedia di PATH. Pasang PostgreSQL command-line tools atau tetapkan PG_DUMP_PATH dan PG_RESTORE_PATH.")

    output = backup_directory(app) / _timestamp_name("backup", "dump")
    env = os.environ.copy()
    if url.password:
        env["PGPASSWORD"] = url.password
    query = dict(url.query or {})
    if query.get("sslmode"):
        env["PGSSLMODE"] = str(query["sslmode"])
    args = [pg_dump, "--format=custom", "--no-owner", "--no-privileges", "--file", str(output)]
    if url.host:
        args += ["--host", url.host]
    if url.port:
        args += ["--port", str(url.port)]
    if url.username:
        args += ["--username", url.username]
    if url.database:
        args += ["--dbname", url.database]
    try:
        result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=1800, check=False)
        if result.returncode != 0:
            raise RuntimeError((result.stderr or result.stdout or "pg_dump gagal.")[-1600:])
        verify = subprocess.run([pg_restore, "--list", str(output)], env=env, capture_output=True, text=True, timeout=120, check=False)
        if verify.returncode != 0:
            raise RuntimeError((verify.stderr or "pg_restore tidak dapat membaca backup.")[-1200:])
        _restrict_permissions(output)
    except Exception:
        output.unlink(missing_ok=True)
        raise
    return output


def backup_retention() -> int:
    try:
        configured = int(os.getenv("DATABASE_BACKUP_RETENTION", "14"))
    except (TypeError, ValueError):
        configured = 14
    return max(2, min(60, configured))


def create_database_backup(app) -> dict:
    """Create and validate a backup; returns safe metadata (never credentials)."""
    dialect = db.engine.dialect.name
    if dialect == "sqlite":
        path = _sqlite_backup(app)
        kind = "SQLite online backup"
    elif dialect == "postgresql":
        path = _postgres_backup(app)
        kind = "PostgreSQL custom dump"
    else:
        raise RuntimeError(f"Dialect database {dialect!r} belum didukung untuk backup otomatis.")
    retention = backup_retention()
    prune_old_backups(app, keep=retention)
    stat = path.stat()
    return {"filename": path.name, "size_bytes": stat.st_size, "created_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(), "kind": kind}


def prune_old_backups(app, keep: int | None = None) -> int:
    directory = backup_directory(app)
    keep = keep or backup_retention()
    files = sorted(
        (p for p in directory.iterdir() if p.is_file() and not p.is_symlink() and p.name.startswith("tdp_backup_") and p.suffix in {".sqlite3", ".dump"}),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    removed = 0
    for path in files[keep:]:
        path.unlink(missing_ok=True)
        removed += 1
    return removed


def list_database_backups(app, limit: int = 20) -> list[dict]:
    directory = backup_directory(app)
    files = sorted(
        (p for p in directory.iterdir() if p.is_file() and not p.is_symlink() and p.name.startswith("tdp_backup_") and p.suffix in {".sqlite3", ".dump"}),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )[:max(1, min(50, limit))]
    return [{"filename": p.name, "size_bytes": p.stat().st_size,
             "created_at": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(),
             "kind": "SQLite online backup" if p.suffix == ".sqlite3" else "PostgreSQL custom dump"} for p in files]


def verify_database_connection() -> dict:
    dialect = db.engine.dialect.name
    if dialect == "sqlite":
        result = db.session.execute(text("PRAGMA quick_check")).scalar()
        ok = result == "ok"
        return {"ok": ok, "dialect": dialect, "check": result or "no result"}
    db.session.execute(text("SELECT 1"))
    return {"ok": True, "dialect": dialect, "check": "SELECT 1"}
