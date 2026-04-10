"""FurCare Pro — Public Routes (no login required)."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from app.utils.auth import is_logged_in

public_bp = Blueprint("public", __name__)

FAQ_DATA = [
    ("Is FurCare free to use?",
     "Yes! Creating an account and browsing caretakers is completely free. You only pay the caretaker's rate when you confirm a booking."),
    ("How do I become a caretaker on FurCare?",
     "Sign up and select the 'Caretaker' role. Set your specialty, pet types, and daily rate."),
    ("Can I cancel a booking?",
     "Yes. Both owners and caretakers can cancel a pending or confirmed booking."),
    ("How does payment work?",
     "FurCare calculates the estimated cost. Payment is arranged directly between owner and caretaker."),
    ("Is my data safe?",
     "Passwords are stored using PBKDF2-SHA256 (via Werkzeug) — industry-standard hashing. We never store plain text passwords."),
    ("How are caretakers rated?",
     "Ratings come only from verified owners after completed bookings — so all reviews are genuine."),
]


@public_bp.route("/")
def index():
    if is_logged_in():
        return redirect(url_for("dashboard.index"))
    return render_template("public/index.html")


@public_bp.route("/about")
def about():
    return render_template("public/about.html")


@public_bp.route("/faq")
def faq():
    return render_template("public/faq.html", faqs=list(enumerate(FAQ_DATA)))


@public_bp.route("/contact", methods=["GET","POST"])
def contact():
    if request.method == "POST":
        name    = request.form.get("name","").strip()
        email   = request.form.get("email","").strip()
        message = request.form.get("message","").strip()
        if not name or not email or not message:
            flash("All fields are required.", "error")
            return render_template("public/contact.html")
        flash("Message sent! We'll get back to you soon. 📬", "success")
        return redirect(url_for("public.contact"))
    return render_template("public/contact.html")
