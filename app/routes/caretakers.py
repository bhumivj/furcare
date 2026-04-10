"""FurCare Pro — Caretaker Browse Routes."""
from flask import Blueprint, render_template, request
from app.database import get_db
from app.utils.auth import login_required, owner_required

caretakers_bp = Blueprint("caretakers", __name__, url_prefix="/caretakers")


@caretakers_bp.route("/")
@owner_required
def browse():
    query      = request.args.get("q","").strip().lower()
    pet_filter = request.args.get("pet","").strip()
    sort       = request.args.get("sort","rating")
    db         = get_db()
    sql = """
        SELECT u.id, u.name, u.city, u.bio,
               cp.specialty, cp.experience_yrs, cp.price_per_day,
               cp.available, cp.pet_types,
               COALESCE(AVG(r.rating),0) AS avg_rating,
               COUNT(r.id) AS review_count
        FROM users u
        JOIN caretaker_profiles cp ON cp.user_id=u.id
        LEFT JOIN reviews r ON r.caretaker_id=u.id
        WHERE u.role='caretaker'
    """
    params = []
    if query:
        sql += " AND (LOWER(u.name) LIKE ? OR LOWER(u.city) LIKE ? OR LOWER(cp.specialty) LIKE ?)"
        q = f"%{query}%"
        params += [q,q,q]
    if pet_filter:
        sql += " AND cp.pet_types LIKE ?"
        params.append(f"%{pet_filter}%")
    sql += " GROUP BY u.id"
    order = {"rating":"avg_rating DESC","price_asc":"cp.price_per_day ASC",
             "price_desc":"cp.price_per_day DESC","exp":"cp.experience_yrs DESC"}
    sql += f" ORDER BY {order.get(sort,'avg_rating DESC')}"
    cts = db.execute(sql, params).fetchall()
    return render_template("caretakers/browse.html",
        caretakers=cts, query=query, pet_filter=pet_filter, sort=sort)


@caretakers_bp.route("/<int:ct_id>")
@login_required
def profile(ct_id):
    db = get_db()
    ct = db.execute("""
        SELECT u.*, cp.specialty, cp.experience_yrs, cp.price_per_day,
               cp.available, cp.pet_types,
               COALESCE(AVG(r.rating),0) AS avg_rating,
               COUNT(r.id) AS review_count
        FROM users u
        JOIN caretaker_profiles cp ON cp.user_id=u.id
        LEFT JOIN reviews r ON r.caretaker_id=u.id
        WHERE u.id=? AND u.role='caretaker' GROUP BY u.id
    """, (ct_id,)).fetchone()
    if not ct:
        return redirect(url_for("caretakers.browse"))
    reviews = db.execute("""
        SELECT r.*,u.name AS owner_name FROM reviews r
        JOIN users u ON r.owner_id=u.id
        WHERE r.caretaker_id=? ORDER BY r.created_at DESC
    """, (ct_id,)).fetchall()
    return render_template("caretakers/profile.html", ct=ct, reviews=reviews)
