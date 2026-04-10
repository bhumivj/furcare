"""
FurCare Pro — Database Layer
Uses Python's built-in sqlite3 module.
Works on Python 3.8 through 3.14+ — no external packages needed.

Why sqlite3 instead of SQLAlchemy?
  SQLAlchemy and Flask-SQLAlchemy have C extension dependencies
  (greenlet, cffi) that break on Python 3.13 / 3.14.
  sqlite3 is part of Python's standard library and is always
  compatible regardless of Python version.
"""
import sqlite3
import os
from flask import g, current_app


def get_db():
    """
    Return a database connection for the current request context.
    Flask's 'g' object ensures one connection per request — efficient.
    """
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row      # dict-like column access: row["name"]
        g.db.execute("PRAGMA foreign_keys = ON")  # enforce FK constraints
    return g.db


def close_db(e=None):
    """Close the DB connection at the end of each request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    """Create all tables if they don't exist. Called once at startup."""
    db_path = app.config["DATABASE_PATH"]
    # Ensure the directory exists
    os.makedirs(os.path.dirname(db_path) if os.path.dirname(db_path) else ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    c = conn.cursor()

    # ── users ────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            email      TEXT    NOT NULL UNIQUE,
            password   TEXT    NOT NULL,
            role       TEXT    NOT NULL DEFAULT 'owner',
            phone      TEXT    DEFAULT '',
            city       TEXT    DEFAULT '',
            bio        TEXT    DEFAULT '',
            created_at TEXT    DEFAULT (date('now'))
        )
    """)

    # ── caretaker_profiles ──────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS caretaker_profiles (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id        INTEGER NOT NULL UNIQUE,
            specialty      TEXT    DEFAULT 'All Pets',
            experience_yrs INTEGER DEFAULT 1,
            price_per_day  REAL    DEFAULT 299.0,
            available      INTEGER DEFAULT 1,
            pet_types      TEXT    DEFAULT 'Dogs,Cats',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # ── pets ────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS pets (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name    TEXT    NOT NULL,
            type    TEXT    NOT NULL,
            age     INTEGER NOT NULL,
            breed   TEXT    DEFAULT '',
            notes   TEXT    DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # ── bookings ────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id        INTEGER NOT NULL,
            caretaker_id    INTEGER NOT NULL,
            pet_id          INTEGER NOT NULL,
            start_date      TEXT    NOT NULL,
            end_date        TEXT    NOT NULL,
            total_price     REAL    DEFAULT 0,
            status          TEXT    DEFAULT 'pending',
            owner_notes     TEXT    DEFAULT '',
            caretaker_notes TEXT    DEFAULT '',
            created_at      TEXT    DEFAULT (date('now')),
            FOREIGN KEY (owner_id)     REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (caretaker_id) REFERENCES users(id),
            FOREIGN KEY (pet_id)       REFERENCES pets(id)  ON DELETE CASCADE
        )
    """)

    # ── messages ────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id   INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            content     TEXT    NOT NULL,
            is_read     INTEGER DEFAULT 0,
            sent_at     TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (sender_id)   REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # ── reviews ─────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id   INTEGER NOT NULL UNIQUE,
            owner_id     INTEGER NOT NULL,
            caretaker_id INTEGER NOT NULL,
            rating       INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            comment      TEXT    DEFAULT '',
            created_at   TEXT    DEFAULT (date('now')),
            FOREIGN KEY (booking_id)   REFERENCES bookings(id) ON DELETE CASCADE,
            FOREIGN KEY (owner_id)     REFERENCES users(id)    ON DELETE CASCADE,
            FOREIGN KEY (caretaker_id) REFERENCES users(id)
        )
    """)

    # ── notifications ────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            title      TEXT    NOT NULL,
            message    TEXT    NOT NULL,
            icon       TEXT    DEFAULT '🔔',
            is_read    INTEGER DEFAULT 0,
            link       TEXT    DEFAULT '',
            created_at TEXT    DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # ── blocked_dates ────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS blocked_dates (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            caretaker_id INTEGER NOT NULL,
            date         TEXT    NOT NULL,
            reason       TEXT    DEFAULT '',
            UNIQUE(caretaker_id, date),
            FOREIGN KEY (caretaker_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()
