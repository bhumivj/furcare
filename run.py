"""
FurCare Pro — Entry Point
Python 3.14 compatible. Only Flask + python-dotenv needed.

Run locally:   python run.py
Production:    gunicorn "run:app" --workers 2 --bind 0.0.0.0:$PORT
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000,
            debug=app.config.get("DEBUG", False))
