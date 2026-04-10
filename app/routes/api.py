"""FurCare Pro — REST API v1. Pure Python, no external deps."""
from flask import Blueprint, request, session
from app.database import get_db
from app.utils.auth import (hash_password, verify_password, login_session,
                             logout_session, is_logged_in, current_role)
from app.utils.helpers import api_success, api_error, parse_date
from app.services.booking_service import BookingService
from datetime import date

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


@api_bp.route("/health")
def health():
    return api_success({"status":"ok","version":"1.0","python":"3.14 compatible"})


@api_bp.route("/auth/signup", methods=["POST"])
def api_signup():
    d = request.get_json(silent=True) or {}
    name, email = d.get("name","").strip(), d.get("email","").strip().lower()
    password, role = d.get("password",""), d.get("role","owner")
    if not name or not email or not password: return api_error("name, email, password required", 400)
    if len(password) < 6: return api_error("Password must be 6+ characters", 400)
    if role not in ("owner","caretaker"): return api_error("Invalid role", 400)
    db = get_db()
    if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
        return api_error("Email already registered", 409)
    cur = db.execute("INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)",
                     (name, email, hash_password(password), role))
    db.commit()
    user = db.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
    return api_success({"id":user["id"],"name":user["name"],"email":user["email"],"role":user["role"]},
                       "Account created", 201)


@api_bp.route("/auth/login", methods=["POST"])
def api_login():
    d = request.get_json(silent=True) or {}
    email, password = d.get("email","").strip().lower(), d.get("password","")
    if not email or not password: return api_error("email and password required", 400)
    db   = get_db()
    user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not user or not verify_password(password, user["password"]):
        return api_error("Invalid email or password", 401)
    login_session(dict(user))
    return api_success({"id":user["id"],"name":user["name"],"email":user["email"],"role":user["role"]})


@api_bp.route("/auth/logout", methods=["POST"])
def api_logout():
    logout_session()
    return api_success(message="Logged out")


@api_bp.route("/users/me")
def api_me():
    if not is_logged_in(): return api_error("Not authenticated", 401)
    db   = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    if not user: return api_error("User not found", 404)
    unread = db.execute("SELECT COUNT(*) FROM messages WHERE receiver_id=? AND is_read=0",
                        (session["user_id"],)).fetchone()[0]
    notifs = db.execute("SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0",
                        (session["user_id"],)).fetchone()[0]
    return api_success({
        "id":user["id"],"name":user["name"],"email":user["email"],
        "role":user["role"],"city":user["city"],"phone":user["phone"],
        "unread_messages":unread,"unread_notifications":notifs
    })


@api_bp.route("/bookings", methods=["GET"])
def api_bookings():
    if not is_logged_in(): return api_error("Not authenticated", 401)
    uid    = session["user_id"]
    status = request.args.get("status","all")
    db     = get_db()
    if current_role() == "owner":
        sql, params = "SELECT * FROM bookings WHERE owner_id=?", [uid]
    else:
        sql, params = "SELECT * FROM bookings WHERE caretaker_id=?", [uid]
    if status != "all":
        sql += " AND status=?"
        params.append(status)
    rows = db.execute(sql, params).fetchall()
    return api_success([dict(r) for r in rows])


@api_bp.route("/bookings", methods=["POST"])
def api_create_booking():
    if not is_logged_in() or current_role() != "owner":
        return api_error("Owner login required", 403)
    d            = request.get_json(silent=True) or {}
    caretaker_id = d.get("caretaker_id")
    pet_id       = d.get("pet_id")
    start_date   = parse_date(d.get("start_date",""))
    end_date     = parse_date(d.get("end_date",""))
    if not all([caretaker_id, pet_id, start_date, end_date]):
        return api_error("caretaker_id, pet_id, start_date, end_date required", 400)
    if start_date < date.today(): return api_error("start_date cannot be in the past", 400)
    if end_date < start_date:    return api_error("end_date must be after start_date", 400)
    db = get_db()
    ct = db.execute("SELECT cp.price_per_day FROM caretaker_profiles cp WHERE user_id=?",
                    (caretaker_id,)).fetchone()
    if not ct: return api_error("Caretaker not found", 404)
    booking_id = BookingService.create(db, session["user_id"], caretaker_id,
                                       pet_id, start_date, end_date,
                                       ct["price_per_day"], d.get("notes",""))
    return api_success({"booking_id": booking_id}, "Booking request sent", 201)


@api_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
def api_cancel_booking(booking_id):
    if not is_logged_in(): return api_error("Not authenticated", 401)
    db      = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
    if not booking: return api_error("Booking not found", 404)
    if BookingService.cancel(db, booking, session["user_id"], current_role()):
        return api_success(message="Booking cancelled")
    return api_error("Cannot cancel this booking", 400)


@api_bp.route("/messages/<int:other_id>", methods=["GET"])
def api_messages(other_id):
    if not is_logged_in(): return api_error("Not authenticated", 401)
    uid  = session["user_id"]
    db   = get_db()
    msgs = db.execute("""
        SELECT * FROM messages
        WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)
        ORDER BY sent_at ASC
    """, (uid,other_id,other_id,uid)).fetchall()
    return api_success([dict(m) for m in msgs])


@api_bp.route("/messages/<int:other_id>", methods=["POST"])
def api_send_message(other_id):
    if not is_logged_in(): return api_error("Not authenticated", 401)
    d = request.get_json(silent=True) or {}
    content = d.get("content","").strip()
    if not content: return api_error("content is required", 400)
    db = get_db()
    db.execute("INSERT INTO messages (sender_id,receiver_id,content) VALUES (?,?,?)",
               (session["user_id"], other_id, content))
    db.commit()
    return api_success(message="Message sent", status=201)


@api_bp.route("/caretakers")
def api_caretakers():
    q = request.args.get("q","").strip().lower()
    db = get_db()
    sql = """
        SELECT u.id,u.name,u.city,u.bio,
               cp.specialty,cp.experience_yrs,cp.price_per_day,cp.available,cp.pet_types,
               COALESCE(AVG(r.rating),0) AS avg_rating, COUNT(r.id) AS review_count
        FROM users u JOIN caretaker_profiles cp ON cp.user_id=u.id
        LEFT JOIN reviews r ON r.caretaker_id=u.id
        WHERE u.role='caretaker'
    """
    params = []
    if q:
        sql += " AND (LOWER(u.name) LIKE ? OR LOWER(u.city) LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    sql += " GROUP BY u.id ORDER BY avg_rating DESC"
    rows = db.execute(sql, params).fetchall()
    return api_success([dict(r) for r in rows])


@api_bp.route("/stats")
def api_stats():
    if not is_logged_in(): return api_error("Not authenticated", 401)
    uid = session["user_id"]
    db  = get_db()
    return api_success({
        "unread_messages":      db.execute("SELECT COUNT(*) FROM messages WHERE receiver_id=? AND is_read=0", (uid,)).fetchone()[0],
        "unread_notifications": db.execute("SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0", (uid,)).fetchone()[0],
    })


@api_bp.route("/earnings")
def api_earnings():
    if not is_logged_in() or current_role() != "caretaker":
        return api_error("Caretaker login required", 403)
    db   = get_db()
    rows = db.execute("""
        SELECT strftime('%Y-%m', start_date) AS month, SUM(total_price) AS total
        FROM bookings WHERE caretaker_id=? AND status='completed'
        GROUP BY month ORDER BY month ASC
    """, (session["user_id"],)).fetchall()
    return api_success({"labels":[r["month"] for r in rows],
                        "data":[round(r["total"],2) for r in rows]})
