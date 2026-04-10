"""
FurCare Pro — Demo Data Seeder
Run: python seed_demo.py

Creates demo accounts, pets, bookings, reviews and messages.
Python 3.14 compatible — uses only stdlib.
"""
from datetime import date, timedelta
from app import create_app
from app.database import get_db
from app.utils.auth import hash_password

app = create_app()


def seed():
    with app.app_context():
        db = get_db()
        print("🌱 Seeding FurCare Pro demo data...\n")

        # ── Users ──────────────────────────────────────
        owners = [
            ("Aryan Gupta",   "owner@demo.com",  "demo123", "owner",     "9876543210", "Jaipur",   "Pet lover with 2 dogs and a cat."),
            ("Sneha Kapoor",  "sneha@demo.com",  "demo123", "owner",     "9876540002", "Delhi",    "Proud owner of a parrot and rabbit."),
            ("Vikram Singh",  "vikram@demo.com", "demo123", "owner",     "9876540003", "Mumbai",   "Weekend hiker who needs dog care."),
        ]
        caretakers = [
            ("Priya Sharma",  "care@demo.com",   "demo123", "caretaker", "9876540001", "Jaipur",   "Certified pet handler, 5 yrs exp.",   "Dog & Cat Sitting",  5, 350.0, "Dogs,Cats"),
            ("Arjun Mehta",   "arjun@demo.com",  "demo123", "caretaker", "9876540004", "Delhi",    "Bird & small animal specialist.",      "Birds & Rabbits",    3, 299.0, "Birds,Rabbits"),
            ("Kavya Nair",    "kavya@demo.com",  "demo123", "caretaker", "9876540005", "Mumbai",   "Cat whisperer.",                       "Cat Sitting",        2, 249.0, "Cats"),
            ("Rahul Verma",   "rahul@demo.com",  "demo123", "caretaker", "9876540006", "Pune",     "Dog trainer, active breeds.",          "Dog Walking",        4, 399.0, "Dogs"),
            ("Meera Joshi",   "meera@demo.com",  "demo123", "caretaker", "9876540007", "Bengaluru","All-pets veteran caretaker.",          "All Pets",           7, 499.0, "Dogs,Cats,Birds,All Pets"),
        ]

        owner_ids, ct_ids = [], []

        for o in owners:
            if not db.execute("SELECT id FROM users WHERE email=?", (o[1],)).fetchone():
                cur = db.execute(
                    "INSERT INTO users (name,email,password,role,phone,city,bio) VALUES (?,?,?,?,?,?,?)",
                    (o[0], o[1], hash_password(o[2]), o[3], o[4], o[5], o[6])
                )
                owner_ids.append(cur.lastrowid)
                print(f"  ✅ Owner: {o[1]}")
            else:
                owner_ids.append(db.execute("SELECT id FROM users WHERE email=?", (o[1],)).fetchone()["id"])

        for c in caretakers:
            if not db.execute("SELECT id FROM users WHERE email=?", (c[1],)).fetchone():
                cur = db.execute(
                    "INSERT INTO users (name,email,password,role,phone,city,bio) VALUES (?,?,?,?,?,?,?)",
                    (c[0], c[1], hash_password(c[2]), c[3], c[4], c[5], c[6])
                )
                uid = cur.lastrowid
                db.execute(
                    "INSERT INTO caretaker_profiles (user_id,specialty,experience_yrs,price_per_day,pet_types) VALUES (?,?,?,?,?)",
                    (uid, c[7], c[8], c[9], c[10])
                )
                ct_ids.append(uid)
                print(f"  ✅ Caretaker: {c[1]}")
            else:
                ct_ids.append(db.execute("SELECT id FROM users WHERE email=?", (c[1],)).fetchone()["id"])

        db.commit()

        # ── Pets ───────────────────────────────────────
        pets_data = [
            (owner_ids[0], "Bruno",  "Dog",    3, "Labrador",  "Friendly, loves walks"),
            (owner_ids[0], "Milo",   "Dog",    5, "Beagle",    "2 walks per day"),
            (owner_ids[0], "Kitty",  "Cat",    2, "Persian",   "Indoor only"),
            (owner_ids[1], "Tweety", "Bird",   1, "Parakeet",  "Talks a little"),
            (owner_ids[1], "Fluffy", "Rabbit", 2, "Angora",    "Sensitive digestion"),
            (owner_ids[2], "Rex",    "Dog",    4, "GSD",       "Well trained"),
        ]
        pet_ids = []
        for p in pets_data:
            ex = db.execute("SELECT id FROM pets WHERE user_id=? AND name=?", (p[0],p[1])).fetchone()
            if not ex:
                cur = db.execute(
                    "INSERT INTO pets (user_id,name,type,age,breed,notes) VALUES (?,?,?,?,?,?)", p
                )
                pet_ids.append(cur.lastrowid)
            else:
                pet_ids.append(ex["id"])
        db.commit()
        print(f"  ✅ {len(pet_ids)} pets ready")

        # ── Bookings ───────────────────────────────────
        today = date.today()
        specs = [
            (0,0,0,-10,2,"completed","Bruno needs morning walk"),
            (0,0,1,-5, 3,"completed",""),
            (0,3,0, 3, 2,"confirmed","Please send updates"),
            (0,2,2,10, 1,"pending",  ""),
            (1,1,3,-8, 2,"completed","Tweety needs seed diet"),
            (1,1,4, 5, 1,"confirmed",""),
            (2,3,5,-3, 3,"completed","Rex likes fetch"),
            (2,4,5,15, 2,"pending",  ""),
        ]
        bk_ids = []
        for oi,ci,pi,off,dur,status,notes in specs:
            if oi >= len(owner_ids) or ci >= len(ct_ids) or pi >= len(pet_ids): continue
            sd = (today + timedelta(days=off)).isoformat()
            ed = (today + timedelta(days=off+dur)).isoformat()
            price_row = db.execute("SELECT price_per_day FROM caretaker_profiles WHERE user_id=?", (ct_ids[ci],)).fetchone()
            price = (price_row["price_per_day"] if price_row else 299.0) * dur
            ex = db.execute("SELECT id FROM bookings WHERE owner_id=? AND caretaker_id=? AND start_date=?",
                            (owner_ids[oi], ct_ids[ci], sd)).fetchone()
            if not ex:
                cur = db.execute(
                    "INSERT INTO bookings (owner_id,caretaker_id,pet_id,start_date,end_date,total_price,status,owner_notes) VALUES (?,?,?,?,?,?,?,?)",
                    (owner_ids[oi], ct_ids[ci], pet_ids[pi], sd, ed, price, status, notes)
                )
                bk_ids.append(cur.lastrowid)
        db.commit()
        print(f"  ✅ {len(bk_ids)} bookings ready")

        # ── Reviews ────────────────────────────────────
        comments = [
            "Bruno came back happy and well-fed!",
            "Very professional. Highly recommended.",
            "Tweety was well looked after. Will book again!",
            "Great communication throughout.",
        ]
        rev = 0
        completed = db.execute("SELECT id,owner_id,caretaker_id FROM bookings WHERE status='completed'").fetchall()
        for i, b in enumerate(completed):
            if not db.execute("SELECT id FROM reviews WHERE booking_id=?", (b["id"],)).fetchone():
                db.execute(
                    "INSERT INTO reviews (booking_id,owner_id,caretaker_id,rating,comment) VALUES (?,?,?,?,?)",
                    (b["id"], b["owner_id"], b["caretaker_id"], 4+(i%2), comments[i%len(comments)])
                )
                rev += 1
        db.commit()
        print(f"  ✅ {rev} reviews added")

        # ── Messages ───────────────────────────────────
        if owner_ids and ct_ids:
            o, c = owner_ids[0], ct_ids[0]
            if not db.execute("SELECT id FROM messages WHERE sender_id=? AND receiver_id=?", (o,c)).fetchone():
                for s, r, txt in [
                    (o, c, "Hi! I'd like to book care for Bruno next week."),
                    (c, o, "Hi! Of course, I'd love to look after Bruno. What dates work?"),
                    (o, c, "How about next Monday to Wednesday?"),
                    (c, o, "That works! I've confirmed the booking. See you then! 🐾"),
                ]:
                    db.execute("INSERT INTO messages (sender_id,receiver_id,content) VALUES (?,?,?)", (s,r,txt))
                db.commit()
                print("  ✅ 4 demo messages added")

        print()
        print("═" * 45)
        print("  Demo data seeded! 🐾")
        print("═" * 45)
        print()
        print("  Pet Owner  →  owner@demo.com  / demo123")
        print("  Caretaker  →  care@demo.com   / demo123")
        print("  Admin      →  admin@furcare.com / Admin@1234")
        print("═" * 45)


if __name__ == "__main__":
    seed()
