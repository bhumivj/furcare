"""FurCare Pro — Profile, Notifications, Availability, Earnings."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.database import get_db
from app.utils.auth import (login_required, caretaker_required,
                             validate_csrf_token, verify_password, hash_password,
                             logout_session)
from app.utils.helpers import parse_date
from datetime import date

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/profile", methods=["GET","POST"])
@login_required
def edit():
    uid = session["user_id"]
    db  = get_db()
    if request.method == "POST":
        if not validate_csrf_token():
            flash("Invalid request.", "error")
            return redirect(url_for("profile.edit"))
        name  = request.form.get("name","").strip()
        phone = request.form.get("phone","").strip()
        city  = request.form.get("city","").strip()
        bio   = request.form.get("bio","").strip()
        if not name:
            flash("Name cannot be empty.", "error")
        else:
            db.execute("UPDATE users SET name=?,phone=?,city=?,bio=? WHERE id=?",
                       (name,phone,city,bio,uid))
            if session["role"] == "caretaker":
                specialty = request.form.get("specialty","").strip()
                pet_types = ",".join(request.form.getlist("pet_types") or ["Dogs"])
                available = 1 if request.form.get("available") else 0
                try:    exp   = int(request.form.get("experience_yrs",1))
                except: exp   = 1
                try:    price = float(request.form.get("price_per_day",299))
                except: price = 299.0
                db.execute("""
                    UPDATE caretaker_profiles
                    SET specialty=?,experience_yrs=?,price_per_day=?,pet_types=?,available=?
                    WHERE user_id=?
                """, (specialty,exp,price,pet_types,available,uid))
            db.commit()
            session["user_name"] = name
            flash("Profile updated!", "success")
    user    = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    profile = db.execute("SELECT * FROM caretaker_profiles WHERE user_id=?", (uid,)).fetchone()               if session["role"] == "caretaker" else None
    return render_template("profile/edit.html", user=user, ct_profile=profile)


@profile_bp.route("/change-password", methods=["GET","POST"])
@login_required
def change_password():
    if request.method == "POST":
        if not validate_csrf_token():
            flash("Invalid request.", "error")
            return redirect(url_for("profile.change_password"))
        cur_pw = request.form.get("current_password","")
        new_pw = request.form.get("new_password","")
        conf   = request.form.get("confirm_password","")
        db     = get_db()
        user   = db.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
        if not verify_password(cur_pw, user["password"]):
            flash("Current password is incorrect.", "error")
        elif new_pw != conf:
            flash("New passwords do not match.", "error")
        elif len(new_pw) < 6:
            flash("Password must be 6+ characters.", "error")
        else:
            db.execute("UPDATE users SET password=? WHERE id=?",
                       (hash_password(new_pw), session["user_id"]))
            db.commit()
            logout_session()
            flash("Password changed! Please log in again.", "success")
            return redirect(url_for("auth.login"))
    return render_template("profile/change_password.html")


@profile_bp.route("/notifications")
@login_required
def notifications():
    uid = session["user_id"]
    db  = get_db()
    notifs = db.execute(
        "SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 50",
        (uid,)
    ).fetchall()
    db.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (uid,))
    db.commit()
    return render_template("profile/notifications.html", notifs=notifs)


@profile_bp.route("/availability", methods=["GET","POST"])
@caretaker_required
def availability():
    uid = session["user_id"]
    db  = get_db()
    if request.method == "POST":
        action   = request.form.get("action")
        date_str = request.form.get("date","").strip()
        reason   = request.form.get("reason","").strip()
        d = parse_date(date_str)
        if not d:
            flash("Invalid date.", "error")
        elif action == "block":
            try:
                db.execute("INSERT OR IGNORE INTO blocked_dates (caretaker_id,date,reason) VALUES (?,?,?)",
                           (uid, d.isoformat(), reason))
                db.commit()
                flash(f"{date_str} blocked.", "success")
            except Exception:
                flash("Already blocked.", "error")
        elif action == "unblock":
            db.execute("DELETE FROM blocked_dates WHERE caretaker_id=? AND date=?",
                       (uid, d.isoformat()))
            db.commit()
            flash(f"{date_str} unblocked.", "success")
    blocked = db.execute(
        "SELECT * FROM blocked_dates WHERE caretaker_id=? ORDER BY date ASC", (uid,)
    ).fetchall()
    return render_template("profile/availability.html", blocked=blocked, today=date.today().isoformat())


@profile_bp.route("/earnings")
@caretaker_required
def earnings():
    uid = session["user_id"]
    db  = get_db()
    monthly = db.execute("""
        SELECT strftime('%Y-%m', start_date) AS month,
               COUNT(*) AS jobs,
               SUM(total_price) AS total
        FROM bookings WHERE caretaker_id=? AND status='completed'
        GROUP BY month ORDER BY month ASC
    """, (uid,)).fetchall()
    totals = db.execute("""
        SELECT COUNT(*) AS total_jobs,
               COALESCE(SUM(total_price),0) AS total_earned,
               COALESCE(AVG(total_price),0) AS avg_per_booking
        FROM bookings WHERE caretaker_id=? AND status='completed'
    """, (uid,)).fetchone()
    recent = db.execute("""
        SELECT b.*, u.name AS owner_name, p.name AS pet_name
        FROM bookings b
        JOIN users u ON b.owner_id=u.id
        JOIN pets  p ON b.pet_id=p.id
        WHERE b.caretaker_id=? AND b.status='completed'
        ORDER BY b.end_date DESC LIMIT 10
    """, (uid,)).fetchall()
    return render_template("profile/earnings.html",
        monthly=monthly, totals=totals, recent=recent)
