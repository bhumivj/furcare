# 🐾 FurCare Pro — Python 3.14 Compatible

**Full-stack Pet Care Booking System**
Works on Python 3.8, 3.9, 3.10, 3.11, 3.12, 3.13, and **3.14+**

## Why This is Python 3.14 Compatible

| Old Package (Breaks 3.13+) | Replacement Used |
|---|---|
| Flask-SQLAlchemy + SQLAlchemy | Python stdlib `sqlite3` |
| Flask-Migrate (Alembic) | Removed — not needed |
| bcrypt (C extension) | `werkzeug.security` (PBKDF2-SHA256) |
| Flask-WTF (C dep chain) | Python stdlib `secrets` module |
| Flask-Login | Plain Flask `session` dict |

## Quick Start

```bash
# 1. Extract ZIP → open furcare_py314 folder in VS Code

# 2. Create virtual environment
python -m venv venv

# 3. Activate
venv\\Scripts\\activate        # Windows
source venv/bin/activate    # Mac/Linux

# 4. Install (only 2 packages!)
pip install -r requirements.txt

# 5. Setup .env
cp .env.example .env
# Edit .env — change SECRET_KEY to anything random

# 6. Run
python run.py

# 7. Load demo data (new terminal)
python seed_demo.py

# 8. Open browser
# http://127.0.0.1:5000
```

## Demo Credentials
| Role | Email | Password |
|---|---|---|
| Pet Owner | owner@demo.com | demo123 |
| Caretaker | care@demo.com | demo123 |
| Admin | admin@furcare.com | Admin@1234 |

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.8–3.14+ |
| Framework | Flask 3.0+ |
| Database | sqlite3 (Python stdlib) |
| Password | werkzeug.security PBKDF2-SHA256 |
| CSRF | Python secrets module |
| Auth | Flask session (built-in) |
| Templates | Jinja2 (Flask built-in) |
| Production | Gunicorn |

## pip packages required: **2** (Flask + python-dotenv)
