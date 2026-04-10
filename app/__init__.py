"""
FurCare Pro — Application Factory
Python 3.14 compatible. Only Flask + python-dotenv required.
No SQLAlchemy, no bcrypt, no Flask-WTF, no Flask-Login.
"""
import os
from flask import Flask, session, g
from app.config import get_config
from app.database import init_db, close_db, get_db


def create_app(config_class=None):
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_class or get_config())

    # Register DB teardown
    app.teardown_appcontext(close_db)

    # Jinja2 helpers
    from app.utils.auth import generate_csrf_token, is_logged_in, current_role
    from app.utils.helpers import pet_emoji

    app.jinja_env.globals["csrf_token"]    = generate_csrf_token
    app.jinja_env.globals["is_logged_in"]  = is_logged_in
    app.jinja_env.filters["pet_emoji"]     = pet_emoji
    app.jinja_env.filters["enumerate"]     = enumerate

    @app.template_filter("currency")
    def currency_filter(value):
        try:    return f"\u20b9{int(value):,}"
        except: return "\u20b90"

    # Context processor — inject globals into every template
    @app.context_processor
    def inject_globals():
        from datetime import date
        unread = notif_count = 0
        if "user_id" in session:
            try:
                db = get_db()
                unread = db.execute(
                    "SELECT COUNT(*) FROM messages WHERE receiver_id=? AND is_read=0",
                    (session["user_id"],)
                ).fetchone()[0]
                notif_count = db.execute(
                    "SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0",
                    (session["user_id"],)
                ).fetchone()[0]
            except Exception:
                pass
        return {
            "today":         date.today().isoformat(),
            "unread":        unread,
            "notif_count":   notif_count,
            "current_role":  session.get("role", ""),
            "current_user":  {
                "id":    session.get("user_id"),
                "name":  session.get("user_name", ""),
                "email": session.get("user_email", ""),
                "role":  session.get("role", ""),
            } if "user_id" in session else None,
        }

    # Register blueprints
    from app.routes.public    import public_bp
    from app.routes.auth      import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.pets      import pets_bp
    from app.routes.bookings  import bookings_bp
    from app.routes.messages  import messages_bp
    from app.routes.caretakers import caretakers_bp
    from app.routes.profile   import profile_bp
    from app.routes.admin     import admin_bp
    from app.routes.api       import api_bp

    for bp in [public_bp, auth_bp, dashboard_bp, pets_bp, bookings_bp,
               messages_bp, caretakers_bp, profile_bp, admin_bp, api_bp]:
        app.register_blueprint(bp)

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        from flask import render_template
        return render_template("errors/500.html"), 500

    @app.errorhandler(403)
    def forbidden(e):
        from flask import render_template
        return render_template("errors/403.html"), 403

    # Init DB + seed admin
    with app.app_context():
        init_db(app)
        _seed_admin(app)

    return app


def _seed_admin(app):
    """Auto-create admin account on first run using direct sqlite3 connection."""
    import sqlite3
    from app.utils.auth import hash_password
    admin_email = app.config["ADMIN_EMAIL"]
    admin_pass  = app.config["ADMIN_PASSWORD"]
    db_path     = app.config["DATABASE_PATH"]
    if db_path == ":memory:":
        return   # skip for in-memory test DB
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        if not conn.execute("SELECT id FROM users WHERE email=?", (admin_email,)).fetchone():
            conn.execute(
                "INSERT INTO users (name,email,password,role,city) VALUES (?,?,?,?,?)",
                ("Admin", admin_email, hash_password(admin_pass), "owner", "HQ")
            )
            conn.commit()
            app.logger.info(f"[FurCare] Admin created: {admin_email}")
        conn.close()
    except Exception as e:
        app.logger.warning(f"[FurCare] Admin seed skipped: {e}")
