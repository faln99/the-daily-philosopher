import os
import re
import hmac
import time
from urllib.parse import urlparse, urljoin

from flask import Blueprint, current_app, flash, make_response, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user

from .extensions import db
from .models import AuthThrottle, User


auth_bp = Blueprint("auth", __name__)


THROTTLE_WINDOW_SECONDS = 15 * 60
PAIR_LIMIT = 5
IP_LIMIT = 30


def _throttle_hash(scope, value):
    secret = str(current_app.config.get("SECRET_KEY", "")).encode("utf-8")
    message = f"{scope}:{value}".encode("utf-8")
    return hmac.new(secret, message, "sha256").hexdigest()


def _login_throttle_keys(email, ip):
    normalized_ip = (ip or "unknown")[:100]
    normalized_email = (email or "").strip().lower()[:255]
    return {
        "pair": _throttle_hash("pair", normalized_ip + "\0" + normalized_email),
        "ip": _throttle_hash("ip", normalized_ip),
    }


def _active_block(keys, now=None):
    now = now or time.time()
    rows = AuthThrottle.query.filter(AuthThrottle.key_hash.in_(list(keys.values()))).all()
    blocked = [row.blocked_until for row in rows if row.blocked_until and row.blocked_until > now]
    return max(blocked) if blocked else None


def _record_login_failure(keys, now=None):
    now = now or time.time()
    limits = {"pair": PAIR_LIMIT, "ip": IP_LIMIT}
    for scope, key_hash in keys.items():
        row = AuthThrottle.query.filter_by(key_hash=key_hash).first()
        if row is None:
            row = AuthThrottle(key_hash=key_hash, attempts=0, window_started_at=now, updated_at=now)
            db.session.add(row)
        if now - float(row.window_started_at or now) > THROTTLE_WINDOW_SECONDS:
            row.attempts = 0
            row.window_started_at = now
            row.blocked_until = None
        row.attempts = int(row.attempts or 0) + 1
        row.updated_at = now
        if row.attempts >= limits[scope]:
            row.blocked_until = now + THROTTLE_WINDOW_SECONDS
    # Keep the throttle table bounded. These rows contain only keyed hashes.
    AuthThrottle.query.filter(AuthThrottle.updated_at < now - (7 * 86400)).delete(synchronize_session=False)
    db.session.commit()


def _clear_login_throttle(keys):
    AuthThrottle.query.filter(AuthThrottle.key_hash.in_(list(keys.values()))).delete(synchronize_session=False)
    db.session.commit()


def _safe_next(target):
    if not target:
        return None
    ref = urlparse(urljoin(request.host_url, target))
    base = urlparse(request.host_url)
    if ref.scheme in {"http", "https"} and ref.netloc == base.netloc:
        return target
    return None


@auth_bp.route("/masuk", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        keys = _login_throttle_keys(email, request.remote_addr)
        blocked_until = _active_block(keys)
        if blocked_until:
            retry_after = max(1, int(blocked_until - time.time()))
            flash("Terlalu banyak percobaan masuk. Silakan coba kembali setelah masa pembatasan berakhir.", "error")
            response = make_response(render_template("auth.html", mode="login", page_title="Masuk"), 429)
            response.headers["Retry-After"] = str(retry_after)
            return response
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            _clear_login_throttle(keys)
            session.clear()
            login_user(user, remember=True)
            session.permanent = True
            return redirect(_safe_next(request.args.get("next")) or url_for("home"))
        _record_login_failure(keys)
        flash("Email atau kata sandi tidak cocok.", "error")
    return render_template("auth.html", mode="login", page_title="Masuk")


@auth_bp.route("/daftar", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("home"))
    if os.getenv("ALLOW_REGISTRATION", "true").lower() != "true":
        flash("Pendaftaran akun sedang dinonaktifkan.", "error")
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            flash("Format email tidak valid.", "error")
        elif len(password) < 12:
            flash("Kata sandi minimal 12 karakter.", "error")
        elif password != confirm:
            flash("Konfirmasi kata sandi tidak sama.", "error")
        elif User.query.filter_by(email=email).first():
            flash("Email sudah terdaftar.", "error")
        else:
            user = User(email=email, role="user")
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            session.clear()
            login_user(user, remember=True)
            session.permanent = True
            return redirect(url_for("home"))
    return render_template("auth.html", mode="register", page_title="Buat akun")


@auth_bp.post("/keluar")
def logout():
    # Flask-Login sets session["_remember"] = "clear" when a remembered
    # login must be revoked. Do not call session.clear() here: that would
    # remove the marker before Flask-Login's after_request handler can
    # expire the remember cookie, causing the user to be logged in again.
    logout_user()
    session.pop("csrf_token", None)
    return redirect(url_for("auth.login"))
