"""FurCare Pro — Messages Routes."""
from flask import Blueprint, render_template, request, redirect, url_for, session
from app.database import get_db
from app.utils.auth import login_required, validate_csrf_token

messages_bp = Blueprint("messages", __name__, url_prefix="/messages")


@messages_bp.route("/")
@login_required
def inbox():
    uid = session["user_id"]
    db  = get_db()
    raw = db.execute("""
        SELECT DISTINCT
            CASE WHEN sender_id=? THEN receiver_id ELSE sender_id END AS other_id
        FROM messages WHERE sender_id=? OR receiver_id=?
    """, (uid, uid, uid)).fetchall()
    convs = []
    for row in raw:
        oid   = row["other_id"]
        other = db.execute("SELECT id,name,role FROM users WHERE id=?", (oid,)).fetchone()
        last  = db.execute("""
            SELECT content,sent_at FROM messages
            WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)
            ORDER BY sent_at DESC LIMIT 1
        """, (uid,oid,oid,uid)).fetchone()
        unread = db.execute(
            "SELECT COUNT(*) FROM messages WHERE sender_id=? AND receiver_id=? AND is_read=0",
            (oid,uid)
        ).fetchone()[0]
        convs.append({"other":other,"last":last,"unread":unread})
    convs.sort(key=lambda c: c["last"]["sent_at"] if c["last"] else "", reverse=True)
    return render_template("messages/inbox.html", convs=convs)


@messages_bp.route("/<int:other_id>", methods=["GET","POST"])
@login_required
def conversation(other_id):
    uid   = session["user_id"]
    db    = get_db()
    other = db.execute("SELECT id,name,role FROM users WHERE id=?", (other_id,)).fetchone()
    if not other:
        return redirect(url_for("messages.inbox"))
    if request.method == "POST":
        if validate_csrf_token():
            content = request.form.get("content","").strip()
            if content:
                db.execute("INSERT INTO messages (sender_id,receiver_id,content) VALUES (?,?,?)",
                           (uid,other_id,content))
                db.commit()
    db.execute("UPDATE messages SET is_read=1 WHERE sender_id=? AND receiver_id=?",
               (other_id, uid))
    db.commit()
    msgs = db.execute("""
        SELECT * FROM messages
        WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)
        ORDER BY sent_at ASC
    """, (uid,other_id,other_id,uid)).fetchall()
    return render_template("messages/conversation.html", other=other, msgs=msgs)
