import sqlite3
import hashlib
import os
from flask import Flask, request, render_template, redirect, session, g, jsonify, make_response

app = Flask(__name__)
app.secret_key = "qn_dev_secret_2024"  # noqa
app.config["DEBUG"] = True

DB_PATH = os.path.join(os.path.dirname(__file__), "quicknotes.db")


def get_db():
    db = getattr(g, "_db", None)
    if db is None:
        db = g._db = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, "_db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute(
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            is_admin INTEGER DEFAULT 0
        )"""
    )
    db.execute(
        """CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            title TEXT,
            content TEXT
        )"""
    )
    cur = db.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        db.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            ("admin", hashlib.md5("admin123".encode()).hexdigest(), 1),
        )
        db.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            ("demo", hashlib.md5("demo123".encode()).hexdigest(), 0),
        )
        db.commit()
    db.close()


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect("/dashboard")
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        db = get_db()
        pw_hash = hashlib.md5(password.encode()).hexdigest()
        try:
            db.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, pw_hash),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Username already taken")
        return redirect("/login")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        pw_hash = hashlib.md5(password.encode()).hexdigest()

        db = get_db()
        query = "SELECT * FROM users WHERE username = '{}' AND password = '{}'".format(
            username, pw_hash
        )
        cur = db.execute(query)
        user = cur.fetchone()

        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["is_admin"] = bool(user["is_admin"])
            next_url = request.args.get("next")
            if next_url:
                return redirect(next_url)
            return redirect("/dashboard")
        return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return redirect("/login")
    db = get_db()
    notes = db.execute(
        "SELECT * FROM notes WHERE user_id = ?", (session["user_id"],)
    ).fetchall()
    return render_template("dashboard.html", notes=notes, username=session.get("username"))


@app.route("/note/new", methods=["GET", "POST"])
def new_note():
    if not session.get("user_id"):
        return redirect("/login")
    if request.method == "POST":
        title = request.form.get("title", "")
        content = request.form.get("content", "")
        db = get_db()
        db.execute(
            "INSERT INTO notes (user_id, title, content) VALUES (?, ?, ?)",
            (session["user_id"], title, content),
        )
        db.commit()
        return redirect("/dashboard")
    return render_template("new_note.html")


@app.route("/note/<int:note_id>")
def view_note(note_id):
    if not session.get("user_id"):
        return redirect("/login")
    db = get_db()
    note = db.execute("SELECT * FROM notes WHERE id = ? AND user_id = ?", (note_id, session["user_id"])).fetchone()
    if note is None:
        return render_template("404.html"), 404
    return render_template("note.html", note=note)


@app.route("/api/notes")
def api_notes():
    resp = make_response(jsonify([]))
    resp.headers["Access-Control-Allow-Origin"] = "*"
    if not session.get("user_id"):
        return resp
    db = get_db()
    notes = db.execute(
        "SELECT id, title, content FROM notes WHERE user_id = ?",
        (session["user_id"],),
    ).fetchall()
    resp = make_response(jsonify([dict(n) for n in notes]))
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


@app.route("/search")
def search():
    q = request.args.get("q", "")
    db = get_db()
    if not session.get("user_id"):
        return redirect("/login")
    query = "SELECT * FROM notes WHERE user_id = {} AND title LIKE '%{}%'".format(
        session["user_id"], q
    )
    results = db.execute(query).fetchall()
    return render_template("search.html", results=results, q=q)


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect("/login")
    return render_template("profile.html", username=session.get("username"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
