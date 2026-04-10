"""
FurCare Pro — Auth Utilities
Password hashing: werkzeug.security (Flask's own dependency — always compatible)
  Uses PBKDF2-SHA256 with 600,000 iterations — same security level as bcrypt
  No C extensions — pure Python — works on Python 3.8 to 3.14+

CSRF protection: Python stdlib secrets module — no Flask-WTF needed

Session helpers: Plain Flask session — no Flask-Login needed
"""
import secrets
from functools import wraps
from flask import session, redirect, url_for, flash, request, abort
from werkzeug.security import generate_password_hash, check_password_hash


# ── Password Hashing ───────────────────────────────────────────────────────

def hash_password(plain_text: str) -> str:
    """
    Hash a plain-text password using PBKDF2-SHA256.
    werkzeug.security is Flask's own dependency — always installed with Flask.
    Returns a safe hash string like:
      pbkdf2:sha256:600000$salt$hash
    """
    return generate_password_hash(plain_text)


def verify_password(plain_text: str, hashed: str) -> bool:
    """Return True if plain_text matches the stored hash."""
    return check_password_hash(hashed, plain_text)


# ── Session Helpers ────────────────────────────────────────────────────────

def login_session(user: dict) -> None:
    """Store user info in Flask session after successful login."""
    session["user_id"]    = user["id"]
    session["user_name"]  = user["name"]
    session["user_email"] = user["email"]
    session["role"]       = user["role"]
    session.permanent     = True    # respect PERMANENT_SESSION_LIFETIME


def logout_session() -> None:
    """Clear all session data."""
    session.clear()


def current_user_id() -> int | None:
    return session.get("user_id")


def current_role() -> str:
    return session.get("role", "")


def is_logged_in() -> bool:
    return "user_id" in session


# ── CSRF Protection ────────────────────────────────────────────────────────
# Uses Python's secrets module — no Flask-WTF, no external packages

def generate_csrf_token() -> str:
    """Generate a CSRF token and store it in the session."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def validate_csrf_token() -> bool:
    """
    Validate the CSRF token from the form against the session token.
    Call this in POST route handlers.
    """
    from flask import current_app
    if not current_app.config.get("WTF_CSRF_ENABLED", True):
        return True   # disabled in testing
    form_token    = request.form.get("csrf_token", "")
    session_token = session.get("csrf_token", "")
    if not form_token or not session_token:
        return False
    # secrets.compare_digest prevents timing attacks
    return secrets.compare_digest(form_token, session_token)


# ── Access Control Decorators ──────────────────────────────────────────────

def login_required(f):
    """Redirect to login if user is not in session."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not is_logged_in():
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login", next=request.path))
        return f(*args, **kwargs)
    return decorated


def owner_required(f):
    """Allow only authenticated users with role='owner'."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not is_logged_in():
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        if current_role() != "owner":
            flash("This page is for Pet Owners only.", "error")
            return redirect(url_for("dashboard.index"))
        return f(*args, **kwargs)
    return decorated


def caretaker_required(f):
    """Allow only authenticated users with role='caretaker'."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not is_logged_in():
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        if current_role() != "caretaker":
            flash("This page is for Caretakers only.", "error")
            return redirect(url_for("dashboard.index"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Allow only the configured admin account."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not is_logged_in():
            flash("Please log in to continue.", "error")
            return redirect(url_for("auth.login"))
        from flask import current_app
        if session.get("user_email") != current_app.config["ADMIN_EMAIL"]:
            flash("Admin access only.", "error")
            return redirect(url_for("dashboard.index"))
        return f(*args, **kwargs)
    return decorated
