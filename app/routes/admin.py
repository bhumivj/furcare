"""FurCare Pro — Admin Routes."""
from flask import Blueprint, render_template, redirect, url_for, flash
from app.database import get_db
from app.utils.auth import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def panel():
    db = get_db()
    stats = {
        "total_users":    db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "total_owners":   db.execute("SELECT COUNT(*) FROM users WHERE role='owner'").fetchone()[0],
        "total_ct":       db.execute("SELECT COUNT(*) FROM users WHERE role='caretaker'").fetchone()[0],
        "total_pets":     db.execute("SELECT COUNT(*) FROM pets").fetchone()[0],
        "total_bookings": db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "pending":        db.execute("SELECT COUNT(*) FROM bookings WHERE status='pending'").fetchone()[0],
        "completed":      db.execute("SELECT COUNT(*) FROM bookings WHERE status='completed'").fetchone()[0],
        "total_revenue":  db.execute("SELECT COALESCE(SUM(total_price),0) FROM bookings WHERE status='completed'").fetchone()[0],
        "total_reviews":  db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0],
        "total_messages": db.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
    }
    users    = db.execute("SELECT * FROM users ORDER BY created_at DESC LIMIT 30").fetchall()
    bookings = db.execute("""
        SELECT b.*, ou.name AS owner_name, cu.name AS ct_name
        FROM bookings b
        JOIN users ou ON ou.id=b.owner_id
        JOIN users cu ON cu.id=b.caretaker_id
        ORDER BY b.created_at DESC LIMIT 20
    """).fetchall()
    return render_template("admin/panel.html", stats=stats, users=users, bookings=bookings)


@admin_bp.route("/remove-user/<int:user_id>", methods=["POST"])
@admin_required
def remove_user(user_id):
    from flask import current_app, session
    db = get_db()
    user = db.execute("SELECT email FROM users WHERE id=?", (user_id,)).fetchone()
    if user and user["email"] == current_app.config["ADMIN_EMAIL"]:
        flash("Cannot remove admin account.", "error")
    elif user:
        db.execute("DELETE FROM users WHERE id=?", (user_id,))
        db.commit()
        flash("User removed.", "success")
    return redirect(url_for("admin.panel"))
