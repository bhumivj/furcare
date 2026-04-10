"""FurCare Pro — Dashboard Routes."""
from flask import Blueprint, render_template, redirect, url_for, session
from app.database import get_db
from app.utils.auth import login_required, owner_required, caretaker_required
from datetime import date

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    return redirect(
        url_for("dashboard.caretaker") if session.get("role") == "caretaker"
        else url_for("dashboard.owner")
    )


@dashboard_bp.route("/owner/dashboard")
@owner_required
def owner():
    uid   = session["user_id"]
    today = date.today().isoformat()
    db    = get_db()
    pets  = db.execute("SELECT * FROM pets WHERE user_id=?", (uid,)).fetchall()
    bookings = db.execute("""
        SELECT b.*, u.name AS caretaker_name, p.name AS pet_name,
               p.type AS pet_type,
               (SELECT COUNT(*) FROM reviews WHERE booking_id=b.id) AS has_review
        FROM bookings b
        JOIN users u ON b.caretaker_id=u.id
        JOIN pets  p ON b.pet_id=p.id
        WHERE b.owner_id=? ORDER BY b.start_date DESC
    """, (uid,)).fetchall()
    upcoming = sum(1 for b in bookings
                   if b["start_date"] >= today and b["status"] != "cancelled")
    return render_template("dashboard/owner.html",
        pets=pets, bookings=bookings, upcoming=upcoming,
        past=sum(1 for b in bookings if b["status"]=="completed"),
        today=today)


@dashboard_bp.route("/caretaker/dashboard")
@caretaker_required
def caretaker():
    uid   = session["user_id"]
    today = date.today().isoformat()
    db    = get_db()
    bookings = db.execute("""
        SELECT b.*, u.name AS owner_name, p.name AS pet_name,
               p.type AS pet_type, p.breed
        FROM bookings b
        JOIN users u ON b.owner_id=u.id
        JOIN pets  p ON b.pet_id=p.id
        WHERE b.caretaker_id=? ORDER BY b.start_date ASC
    """, (uid,)).fetchall()
    total_earned   = sum(b["total_price"] for b in bookings if b["status"]=="completed")
    pending_count  = sum(1 for b in bookings if b["status"]=="pending")
    upcoming_count = sum(1 for b in bookings if b["status"]=="confirmed" and b["start_date"]>=today)
    avg_r = db.execute(
        "SELECT AVG(rating) FROM reviews WHERE caretaker_id=?", (uid,)
    ).fetchone()[0]
    avg_rating = round(avg_r, 1) if avg_r else 0
    review_count = db.execute(
        "SELECT COUNT(*) FROM reviews WHERE caretaker_id=?", (uid,)
    ).fetchone()[0]
    reviews = db.execute("""
        SELECT r.*, u.name AS owner_name FROM reviews r
        JOIN users u ON r.owner_id=u.id
        WHERE r.caretaker_id=? ORDER BY r.created_at DESC LIMIT 5
    """, (uid,)).fetchall()
    return render_template("dashboard/caretaker.html",
        bookings=bookings, total_earned=total_earned,
        pending_count=pending_count, upcoming_count=upcoming_count,
        avg_rating=avg_rating, review_count=review_count,
        reviews=reviews, today=today)
