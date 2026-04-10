"""FurCare Pro — Shared Helper Utilities. Pure Python stdlib only."""
import os
import uuid
from datetime import date, datetime
from flask import jsonify, current_app


def days_between(start: date, end: date) -> int:
    return max((end - start).days, 1)


def parse_date(date_str: str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def allowed_file(filename: str) -> bool:
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"png","jpg","jpeg","gif","webp"})
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


def save_uploaded_file(file_obj, subfolder: str = "pets") -> str | None:
    if not file_obj or file_obj.filename == "":
        return None
    if not allowed_file(file_obj.filename):
        return None
    ext        = file_obj.filename.rsplit(".", 1)[1].lower()
    filename   = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = os.path.join(current_app.root_path, "static", "uploads", subfolder)
    os.makedirs(upload_dir, exist_ok=True)
    file_obj.save(os.path.join(upload_dir, filename))
    return f"uploads/{subfolder}/{filename}"


def delete_file(relative_path: str) -> None:
    if not relative_path:
        return
    abs_path = os.path.join(current_app.root_path, "static", relative_path)
    if os.path.isfile(abs_path):
        os.remove(abs_path)


def api_success(data=None, message: str = "Success", status: int = 200):
    return jsonify({"status": "success", "message": message, "data": data}), status


def api_error(message: str = "An error occurred", status: int = 400, errors=None):
    payload = {"status": "error", "message": message}
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status


def create_notification(db, user_id: int, title: str,
                        message: str, icon: str = "🔔", link: str = "") -> None:
    db.execute(
        "INSERT INTO notifications (user_id,title,message,icon,link) VALUES (?,?,?,?,?)",
        (user_id, title, message, icon, link)
    )


def pet_emoji(pet_type: str) -> str:
    return {
        "dog": "🐶", "cat": "🐱", "bird": "🐦",
        "rabbit": "🐰", "fish": "🐟",
    }.get(pet_type.lower(), "🐾")
