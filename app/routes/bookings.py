"""FurCare Pro — Booking Routes."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.database import get_db
from app.utils.auth import (login_required, owner_required,
                             caretaker_required, validate_csrf_token)
from app.utils.helpers import parse_date, days_between
from app.services.booking_service import BookingService
from datetime import date

bookings_bp = Blueprint("bookings", __name__, url_prefix="/booking")


@bookings_bp.route("/book/<int:caretaker_id>", methods=["GET","POST"])
@owner_required
def book(caretaker_id):
    db  = get_db()
    ct  = db.execute("""
        SELECT u.*, cp.price_per_day, cp.specialty, cp.pet_types, cp.available
        FROM users u JOIN caretaker_profiles cp ON cp.user_id=u.id
        WHERE u.id=? AND u.role='caretaker'
    """, (caretaker_id,)).fetchone()
    if not ct:
        flash("Caretaker not found.", "error")
        return redirect(url_for("caretakers.browse"))
    pets = db.execute("SELECT * FROM pets WHERE user_id=?", (session["user_id"],)).fetchall()
    if request.method == "POST":
        if not validate_csrf_token():
            flash("Invalid request.", "error")
            return redirect(url_for("bookings.book", caretaker_id=caretaker_id))
        pet_id     = request.form.get("pet_id", type=int)
        start_date = parse_date(request.form.get("start_date",""))
        end_date   = parse_date(request.form.get("end_date",""))
        notes      = request.form.get("notes","").strip()
        errors = []
        if not pet_id or not start_date or not end_date:
            errors.append("All fields are required.")
        elif start_date < date.today():
            errors.append("Start date cannot be in the past.")
        elif end_date < start_date:
            errors.append("End date must be after start date.")
        if errors:
            for e in errors: flash(e, "error")
            return render_template("bookings/book.html", caretaker=ct, pets=pets)
        BookingService.create(db, session["user_id"], caretaker_id,
                              pet_id, start_date, end_date,
                              ct["price_per_day"], notes)
        flash(f"Booking request sent to {ct['name']}! 🐾", "success")
        return redirect(url_for("dashboard.owner"))
    return render_template("bookings/book.html", caretaker=ct, pets=pets)


@bookings_bp.route("/<int:booking_id>/confirm", methods=["POST"])
@caretaker_required
def confirm(booking_id):
    db      = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
    if BookingService.confirm(db, booking, session["user_id"]):
        flash("Booking confirmed! Owner notified.", "success")
    else:
        flash("Cannot confirm this booking.", "error")
    return redirect(url_for("dashboard.caretaker"))


@bookings_bp.route("/<int:booking_id>/complete", methods=["POST"])
@caretaker_required
def complete(booking_id):
    db      = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
    if BookingService.complete(db, booking, session["user_id"]):
        flash("Booking marked as completed.", "success")
    else:
        flash("Cannot complete this booking.", "error")
    return redirect(url_for("dashboard.caretaker"))


@bookings_bp.route("/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel(booking_id):
    db      = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
    if BookingService.cancel(db, booking, session["user_id"], session["role"]):
        flash("Booking cancelled.", "success")
    else:
        flash("Cannot cancel this booking.", "error")
    target = "dashboard.caretaker" if session["role"]=="caretaker" else "dashboard.owner"
    return redirect(url_for(target))


@bookings_bp.route("/<int:booking_id>/receipt")
@login_required
def receipt(booking_id):
    db = get_db()
    b  = db.execute("""
        SELECT b.*,
               ou.name AS owner_name, ou.email AS owner_email, ou.phone AS owner_phone,
               cu.name AS ct_name,    cu.email AS ct_email,    cu.phone AS ct_phone, cu.city AS ct_city,
               p.name  AS pet_name,   p.type   AS pet_type,   p.breed  AS pet_breed,
               cp.specialty, cp.price_per_day
        FROM bookings b
        JOIN users ou ON ou.id=b.owner_id
        JOIN users cu ON cu.id=b.caretaker_id
        JOIN pets  p  ON p.id=b.pet_id
        JOIN caretaker_profiles cp ON cp.user_id=b.caretaker_id
        WHERE b.id=? AND (b.owner_id=? OR b.caretaker_id=?)
    """, (booking_id, session["user_id"], session["user_id"])).fetchone()
    if not b:
        flash("Receipt not found.", "error")
        return redirect(url_for("dashboard.index"))
    return render_template("bookings/receipt.html", b=b)


@bookings_bp.route("/my-bookings")
@owner_required
def my_bookings():
    uid    = session["user_id"]
    today  = date.today().isoformat()
    status = request.args.get("status","all")
    db     = get_db()
    sql    = """
        SELECT b.*, u.name AS caretaker_name, u.city AS ct_city,
               p.name AS pet_name, p.type AS pet_type,
               cp.price_per_day,
               (SELECT COUNT(*) FROM reviews WHERE booking_id=b.id) AS has_review
        FROM bookings b
        JOIN users u ON b.caretaker_id=u.id
        JOIN pets  p ON b.pet_id=p.id
        JOIN caretaker_profiles cp ON cp.user_id=b.caretaker_id
        WHERE b.owner_id=?
    """
    params = [uid]
    if status != "all":
        sql += " AND b.status=?"
        params.append(status)
    sql += " ORDER BY b.start_date DESC"
    bookings = db.execute(sql, params).fetchall()
    counts = {"all": 0}
    for s in ("pending","confirmed","completed","cancelled"):
        n = db.execute("SELECT COUNT(*) FROM bookings WHERE owner_id=? AND status=?",
                       (uid, s)).fetchone()[0]
        counts[s] = n
        counts["all"] += n
    return render_template("bookings/my_bookings.html",
        bookings=bookings, status=status, counts=counts, today=today)


@bookings_bp.route("/<int:booking_id>/review", methods=["GET","POST"])
@owner_required
def leave_review(booking_id):
    uid = session["user_id"]
    db  = get_db()
    b   = db.execute(
        "SELECT * FROM bookings WHERE id=? AND owner_id=? AND status='completed'",
        (booking_id, uid)
    ).fetchone()
    if not b:
        flash("You can only review completed bookings.", "error")
        return redirect(url_for("dashboard.owner"))
    if db.execute("SELECT id FROM reviews WHERE booking_id=?", (booking_id,)).fetchone():
        flash("You already reviewed this booking.", "error")
        return redirect(url_for("dashboard.owner"))
    if request.method == "POST":
        if not validate_csrf_token():
            flash("Invalid request.", "error")
            return redirect(url_for("bookings.leave_review", booking_id=booking_id))
        try:    rating = max(1, min(5, int(request.form.get("rating",5))))
        except: rating = 5
        comment = request.form.get("comment","").strip()
        db.execute(
            "INSERT INTO reviews (booking_id,owner_id,caretaker_id,rating,comment) VALUES (?,?,?,?,?)",
            (booking_id, uid, b["caretaker_id"], rating, comment)
        )
        db.commit()
        flash("Review submitted! Thank you. ⭐", "success")
        return redirect(url_for("dashboard.owner"))
    ct = db.execute("SELECT name FROM users WHERE id=?", (b["caretaker_id"],)).fetchone()
    return render_template("bookings/leave_review.html", booking=b,
                           caretaker_name=ct["name"] if ct else "Caretaker")
