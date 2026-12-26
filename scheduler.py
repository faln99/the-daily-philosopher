"""Worker penjadwal terpisah. Jalankan dengan: python scheduler.py"""
import os
import time
from datetime import datetime

from app import create_app, application_timezone, app_setting, local_today
from app.extensions import db
from app.models import AppSetting, DailyPhilosophy, GenerationLog
from app.research import DailyResearchEngine

app = create_app()


def due_now(now, scheduled):
    try:
        hour, minute = [int(part) for part in scheduled.split(":", 1)]
        return (now.hour, now.minute) >= (hour, minute)
    except (ValueError, AttributeError):
        return (now.hour, now.minute) >= (5, 30)


def main():
    print("The Daily Philosopher scheduler berjalan. Tekan Ctrl+C untuk berhenti.")
    attempted_today = None
    last_attempt_at = 0.0
    backup_attempted_today = None
    last_backup_attempt_at = 0.0
    while True:
        try:
            with app.app_context():
                tz = application_timezone()
                now = datetime.now(tz)
                target = now.date()
                scheduled = app_setting("daily_generation_time", "05:30")
                backup_enabled = os.getenv("DATABASE_BACKUP_ENABLED", "true").strip().lower() in {"1", "true", "yes", "on"}
                backup_time = os.getenv("DATABASE_BACKUP_TIME", "02:30")
                last_backup_setting = AppSetting.query.filter_by(key="last_database_backup_date").first()
                already_backed_up = bool(last_backup_setting and last_backup_setting.value == target.isoformat())
                backup_retry_due = time.time() - last_backup_attempt_at >= 1800
                if backup_enabled and not already_backed_up and due_now(now, backup_time) and (backup_attempted_today != target or backup_retry_due):
                    print(f"[{now.isoformat()}] Memulai backup database otomatis.")
                    try:
                        from app.maintenance import create_database_backup
                        result = create_database_backup(app)
                        setting = last_backup_setting or AppSetting(key="last_database_backup_date", value=target.isoformat())
                        setting.value = target.isoformat()
                        db.session.add(setting)
                        db.session.commit()
                        print(f"Backup database berhasil: {result['filename']} ({result['size_bytes']} byte).")
                    except Exception as backup_exc:
                        db.session.rollback()
                        print(f"Backup database gagal: {backup_exc}")
                    backup_attempted_today = target
                    last_backup_attempt_at = time.time()
                entry = DailyPhilosophy.query.filter_by(publication_date=target).first()
                retry_due = time.time() - last_attempt_at >= 1800
                if not entry and due_now(now, scheduled) and (attempted_today != target or retry_due):
                    print(f"[{now.isoformat()}] Mulai riset untuk {target.isoformat()}.")
                    result = DailyResearchEngine().publish_for_date(target)
                    attempted_today = target
                    last_attempt_at = time.time()
                    if result:
                        print(f"Konten {target.isoformat()} diterbitkan: {result.philosopher.name}.")
                    else:
                        log = GenerationLog.query.filter_by(target_date=target).order_by(GenerationLog.created_at.desc()).first()
                        print("Konten belum diterbitkan:", log.message if log else "tidak ada rincian")
        except KeyboardInterrupt:
            print("Scheduler dihentikan.")
            return
        except Exception as exc:
            print(f"Kesalahan scheduler: {exc}")
        time.sleep(30)


if __name__ == "__main__":
    main()
