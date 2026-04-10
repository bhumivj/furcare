"""FurCare Pro — Auth Routes."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.database import get_db
from app.utils.auth import (hash_password, verify_password, login_session,
                             logout_session, generate_csrf_token,
                             validate_csrf_token, is_logged_in, login_required)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if is_logged_in():
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        if not validate_csrf_token():
            flash("Invalid request.", "error")
            return redirect(url_for("auth.signup"))
        name     = request.form.get("name","").strip()
        email    = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        confirm  = request.form.get("confirm_password","")
        role     = request.form.get("role","owner")
        phone    = request.form.get("phone","").strip()
        city     = request.form.get("city","").strip()
        errors = []
        if not name or not email or not password: errors.append("All fields are required.")
        if password != confirm:                   errors.append("Passwords do not match.")
        if len(password) < 6:                     errors.append("Password must be 6+ characters.")
        if role not in ("owner","caretaker"):     role = "owner"
        db = get_db()
        if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
            errors.append("Email already registered.")
        if errors:
            for e in errors: flash(e, "error")
            return render_template("auth/signup.html")
        cur = db.execute(
            "INSERT INTO users (name,email,password,role,phone,city) VALUES (?,?,?,?,?,?)",
            (name, email, hash_password(password), role, phone, city)
        )
        uid = cur.lastrowid
        if role == "caretaker":
            specialty  = request.form.get("specialty","Pet Sitting").strip()
            pet_types  = ",".join(request.form.getlist("pet_types") or ["Dogs"])
            try:    exp   = int(request.form.get("experience_yrs","1"))
            except: exp   = 1
            try:    price = float(request.form.get("price_per_day","299"))
            except: price = 299.0
            db.execute(
                "INSERT INTO caretaker_profiles (user_id,specialty,experience_yrs,price_per_day,pet_types) VALUES (?,?,?,?,?)",
                (uid, specialty, exp, price, pet_types)
            )
        db.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if is_logged_in():
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        if not validate_csrf_token():
            flash("Invalid request.", "error")
            return redirect(url_for("auth.login"))
        email    = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("auth/login.html")
        db   = get_db()
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and verify_password(password, user["password"]):
            login_session(dict(user))
            flash(f"Welcome back, {user['name']}! 🐾", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))
        flash("Invalid email or password.", "error")
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_session()
    flash("You have been logged out.", "success")
    return redirect(url_for("public.index"))
