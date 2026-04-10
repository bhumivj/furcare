"""
FurCare Pro — Booking Service
All booking business logic. Uses raw sqlite3 conn passed in.
Pure Python — no external dependencies.
"""
from datetime import date
from app.utils.helpers import days_between, create_notification


class BookingService:

    @staticmethod
    def create(db, owner_id, caretaker_id, pet_id,
               start_date, end_date, price_per_day, notes=""):
        days        = days_between(start_date, end_date)
        total_price = days * price_per_day

        cur = db.execute("""
            INSERT INTO bookings
              (owner_id, caretaker_id, pet_id, start_date, end_date,
               total_price, owner_notes, status)
            VALUES (?,?,?,?,?,?,?,'pending')
        """, (owner_id, caretaker_id, pet_id,
              start_date.isoformat(), end_date.isoformat(),
              total_price, notes))
        booking_id = cur.lastrowid

        # Auto-message to caretaker
        db.execute(
            "INSERT INTO messages (sender_id,receiver_id,content) VALUES (?,?,?)",
            (owner_id, caretaker_id,
             f"Hi! I've sent a booking request from {start_date} to {end_date}. Please confirm!")
        )
        create_notification(db, caretaker_id,
                            "New Booking Request 📅",
                            "You have a new booking request!",
                            "📅", "/caretaker/dashboard")
        db.commit()
        return booking_id

    @staticmethod
    def confirm(db, booking, caretaker_id):
        if booking["caretaker_id"] != caretaker_id or booking["status"] != "pending":
            return False
        db.execute("UPDATE bookings SET status='confirmed' WHERE id=?", (booking["id"],))
        db.execute(
            "INSERT INTO messages (sender_id,receiver_id,content) VALUES (?,?,?)",
            (caretaker_id, booking["owner_id"],
             f"✅ Your booking #{booking['id']} is confirmed! See you on {booking['start_date']}.")
        )
        create_notification(db, booking["owner_id"],
                            "Booking Confirmed ✅",
                            f"Booking #{booking['id']} confirmed.",
                            "✅", "/owner/dashboard")
        db.commit()
        return True

    @staticmethod
    def complete(db, booking, caretaker_id):
        if booking["caretaker_id"] != caretaker_id or booking["status"] != "confirmed":
            return False
        db.execute("UPDATE bookings SET status='completed' WHERE id=?", (booking["id"],))
        db.execute(
            "INSERT INTO messages (sender_id,receiver_id,content) VALUES (?,?,?)",
            (caretaker_id, booking["owner_id"],
             f"🎉 Booking #{booking['id']} complete! Please leave a review!")
        )
        create_notification(db, booking["owner_id"],
                            "Booking Completed 🎉",
                            f"Booking #{booking['id']} done. Please review!",
                            "🎉", "/owner/dashboard")
        db.commit()
        return True

    @staticmethod
    def cancel(db, booking, user_id, user_role):
        if booking["status"] not in ("pending", "confirmed"):
            return False
        if user_role == "owner"     and booking["owner_id"]     != user_id:
            return False
        if user_role == "caretaker" and booking["caretaker_id"] != user_id:
            return False

        db.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking["id"],))
        other_id = (booking["owner_id"]
                    if user_role == "caretaker" else booking["caretaker_id"])
        db.execute(
            "INSERT INTO messages (sender_id,receiver_id,content) VALUES (?,?,?)",
            (user_id, other_id, f"❌ Booking #{booking['id']} has been cancelled.")
        )
        create_notification(db, other_id,
                            "Booking Cancelled ❌",
                            f"Booking #{booking['id']} was cancelled.",
                            "❌", "/owner/dashboard")
        db.commit()
        return True
