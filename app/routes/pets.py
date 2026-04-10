"""FurCare Pro — Pet Routes with image upload."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.database import get_db
from app.utils.auth import owner_required, validate_csrf_token
from app.utils.helpers import save_uploaded_file, delete_file

pets_bp = Blueprint("pets", __name__, url_prefix="/pets")


@pets_bp.route("/add", methods=["GET","POST"])
@owner_required
def add():
    if request.method == "POST":
        if not validate_csrf_token():
            flash("Invalid request.", "error")
            return redirect(url_for("pets.add"))
        name  = request.form.get("name","").strip()
        ptype = request.form.get("type","").strip()
        age   = request.form.get("age","").strip()
        breed = request.form.get("breed","").strip()
        notes = request.form.get("notes","").strip()
        if not name or not ptype or not age:
            flash("Name, type and age are required.", "error")
            return render_template("pets/add.html")
        try:
            age_int = int(age)
            if not (0 <= age_int <= 50): raise ValueError
        except ValueError:
            flash("Age must be 0–50.", "error")
            return render_template("pets/add.html")
        image_path = None
        if "image" in request.files:
            image_path = save_uploaded_file(request.files["image"], "pets")
        db = get_db()
        db.execute(
            "INSERT INTO pets (user_id,name,type,age,breed,notes) VALUES (?,?,?,?,?,?)",
            (session["user_id"], name, ptype, age_int, breed, notes)
        )
        db.commit()
        flash(f"{name} added! 🐾", "success")
        return redirect(url_for("dashboard.owner"))
    return render_template("pets/add.html")


@pets_bp.route("/<int:pet_id>/edit", methods=["GET","POST"])
@owner_required
def edit(pet_id):
    db  = get_db()
    pet = db.execute(
        "SELECT * FROM pets WHERE id=? AND user_id=?",
        (pet_id, session["user_id"])
    ).fetchone()
    if not pet:
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard.owner"))
    if request.method == "POST":
        if not validate_csrf_token():
            flash("Invalid request.", "error")
            return redirect(url_for("pets.edit", pet_id=pet_id))
        name  = request.form.get("name","").strip()
        ptype = request.form.get("type","").strip()
        age   = request.form.get("age","").strip()
        breed = request.form.get("breed","").strip()
        notes = request.form.get("notes","").strip()
        if not name or not ptype or not age:
            flash("Name, type and age required.", "error")
            return render_template("pets/edit.html", pet=pet)
        try:
            age_int = int(age)
            if not (0 <= age_int <= 50): raise ValueError
        except ValueError:
            flash("Age must be 0–50.", "error")
            return render_template("pets/edit.html", pet=pet)
        db.execute(
            "UPDATE pets SET name=?,type=?,age=?,breed=?,notes=? WHERE id=?",
            (name, ptype, age_int, breed, notes, pet_id)
        )
        db.commit()
        flash(f"{name} updated!", "success")
        return redirect(url_for("dashboard.owner"))
    return render_template("pets/edit.html", pet=pet)


@pets_bp.route("/<int:pet_id>/delete", methods=["POST"])
@owner_required
def delete(pet_id):
    db  = get_db()
    pet = db.execute(
        "SELECT * FROM pets WHERE id=? AND user_id=?",
        (pet_id, session["user_id"])
    ).fetchone()
    if pet:
        db.execute("DELETE FROM bookings WHERE pet_id=?", (pet_id,))
        db.execute("DELETE FROM pets WHERE id=?", (pet_id,))
        db.commit()
        flash("Pet removed.", "success")
    return redirect(url_for("dashboard.owner"))
