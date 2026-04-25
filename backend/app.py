from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import sqlite3, hashlib, os
from datetime import datetime, timedelta
from recommender import BookRecommender
from books_data import BOOKS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__,
    template_folder=os.path.join(BASE_DIR, '..', 'frontend', 'templates'),
    static_folder=os.path.join(BASE_DIR, '..', 'frontend', 'static'))
app.secret_key = "bookshelf_secret_key_2026_dev"
DB_PATH = os.path.join(BASE_DIR, 'database', 'bookshelf.db')

GENRES = ["Self-Help", "Romance", "Fantasy", "Science Fiction",
          "Thriller", "Mystery", "Historical Fiction", "Memoir/Biography"]

recommender = BookRecommender(BOOKS)

# ─── DB HELPERS ───────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email    TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            bio      TEXT DEFAULT '',
            reading_goal INTEGER DEFAULT 12,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS reviews (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            book_id     INTEGER NOT NULL,
            rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            body        TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            UNIQUE(user_id, book_id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS read_later (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            book_id    INTEGER NOT NULL,
            added_at   TEXT DEFAULT (datetime('now')),
            UNIQUE(user_id, book_id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS reading_status (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            book_id    INTEGER NOT NULL,
            status     TEXT DEFAULT 'want_to_read',
            progress   INTEGER DEFAULT 0,
            UNIQUE(user_id, book_id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
    """)
    conn.commit()
    conn.close()

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    conn.close()
    return u

def enrich(book_id):
    return next((b for b in BOOKS if b["id"] == book_id), None)

# ─── TEMPLATE GLOBALS ─────────────────────────────────────────────────────────

@app.context_processor
def inject_globals():
    showcase_ids = [1,12,27,40,55,82,94,29,43,69,33,84]
    showcase = [b for b in BOOKS if b["id"] in showcase_ids]
    return dict(genres=GENRES, now=datetime.utcnow(),
                books_showcase=showcase, enumerate=enumerate)

# ─── AUTH ─────────────────────────────────────────────────────────────────────

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = (request.form.get("username") or request.form.get("identifier","")).strip()
        email    = request.form["email"].strip()
        pw       = request.form["password"]
        if not (username and email and pw):
            flash("All fields are required.", "error")
            return render_template("auth/signup.html")
        if len(pw) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("auth/signup.html")
        conn = get_db()
        try:
            conn.execute("INSERT INTO users (username,email,password) VALUES (?,?,?)",
                         (username, email, hash_pw(pw)))
            conn.commit()
            user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            session["user_id"] = user["id"]
            flash(f"Welcome to Bookshelf, {username}! 📚", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("Username or email already taken.", "error")
        finally:
            conn.close()
    return render_template("auth/signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = (request.form.get("username") or request.form.get("identifier","")).strip()
        pw       = request.form["password"]
        conn = get_db()
        u = conn.execute("SELECT * FROM users WHERE username=? AND password=?",
                         (username, hash_pw(pw))).fetchone()
        conn.close()
        if u:
            session["user_id"] = u["id"]
            flash(f"Welcome back, {u['username']}! 📖", "success")
            return redirect(url_for("index"))
        flash("Invalid username or password.", "error")
    return render_template("auth/login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You've been logged out. See you soon!", "info")
    return redirect(url_for("index"))

# ─── MAIN PAGES ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    user = current_user()

    # Featured: top 4 per genre
    featured = {}
    for g in GENRES:
        gb = sorted([b for b in BOOKS if b["genre"] == g],
                    key=lambda x: x["rating"], reverse=True)
        featured[g] = gb[:4]

    # Trending: top 10 overall by rating
    trending = sorted(BOOKS, key=lambda b: b["rating"], reverse=True)[:10]

    # Personalized picks (if logged in)
    personal = []
    if user:
        conn = get_db()
        rated = conn.execute(
            "SELECT book_id, rating FROM reviews WHERE user_id=?", (user["id"],)
        ).fetchall()
        conn.close()
        rated_pairs = [(r["book_id"], r["rating"]) for r in rated]
        personal = recommender.get_personalized(rated_pairs, n=6)

    return render_template("index.html",
                           user=user, featured=featured,
                           trending=trending, personal=personal)

@app.route("/search")
def search():
    user  = current_user()
    q     = request.args.get("q", "").strip()
    gf    = request.args.get("genre", "")
    sort  = request.args.get("sort", "rating")

    pool = list(BOOKS)
    if q:
        ql = q.lower()
        pool = [b for b in pool if ql in b["title"].lower()
                or ql in b["author"].lower()
                or ql in b["genre"].lower()]
    if gf:
        pool = [b for b in pool if b["genre"] == gf]

    if sort == "year":
        pool.sort(key=lambda b: b["year"], reverse=True)
    elif sort == "title":
        pool.sort(key=lambda b: b["title"])
    else:
        pool.sort(key=lambda b: b["rating"], reverse=True)

    return render_template("search.html",
                           user=user, results=pool,
                           query=q, genre_filter=gf, sort=sort)

@app.route("/book/<int:book_id>")
def book_detail(book_id):
    user = current_user()
    book = enrich(book_id)
    if not book:
        flash("Book not found.", "error")
        return redirect(url_for("index"))

    conn = get_db()
    reviews = conn.execute("""
        SELECT r.*, u.username FROM reviews r
        JOIN users u ON r.user_id = u.id
        WHERE r.book_id=? ORDER BY r.created_at DESC
    """, (book_id,)).fetchall()

    user_review = None
    in_read_later = False
    reading_status = None

    if user:
        user_review = conn.execute(
            "SELECT * FROM reviews WHERE user_id=? AND book_id=?",
            (user["id"], book_id)).fetchone()
        in_read_later = bool(conn.execute(
            "SELECT 1 FROM read_later WHERE user_id=? AND book_id=?",
            (user["id"], book_id)).fetchone())
        reading_status = conn.execute(
            "SELECT * FROM reading_status WHERE user_id=? AND book_id=?",
            (user["id"], book_id)).fetchone()
    conn.close()

    avg_rating = (sum(r["rating"] for r in reviews) / len(reviews)) if reviews else None
    recs = recommender.get_recommendations(book_id, n=6)

    return render_template("book.html",
                           user=user, book=book,
                           reviews=reviews, user_review=user_review,
                           in_read_later=in_read_later,
                           reading_status=reading_status,
                           avg_rating=avg_rating, recs=recs)

@app.route("/genre/<path:genre_name>")
def genre_page(genre_name):
    user  = current_user()
    sort  = request.args.get("sort", "rating")
    books = [b for b in BOOKS if b["genre"] == genre_name]
    if sort == "year":
        books.sort(key=lambda b: b["year"], reverse=True)
    elif sort == "title":
        books.sort(key=lambda b: b["title"])
    else:
        books.sort(key=lambda b: b["rating"], reverse=True)
    return render_template("genre.html",
                           user=user, books=books,
                           genre=genre_name, sort=sort)

# ─── REVIEWS ──────────────────────────────────────────────────────────────────

@app.route("/review/<int:book_id>", methods=["POST"])
def add_review(book_id):
    user = current_user()
    if not user:
        flash("Please log in to leave a review.", "error")
        return redirect(url_for("login"))
    rating = int(request.form.get("rating", 0))
    body   = request.form.get("body", "").strip()
    if not (1 <= rating <= 5):
        flash("Please select a rating between 1 and 5.", "error")
        return redirect(url_for("book_detail", book_id=book_id))
    conn = get_db()
    conn.execute("""
        INSERT INTO reviews (user_id, book_id, rating, body)
        VALUES (?,?,?,?)
        ON CONFLICT(user_id, book_id) DO UPDATE SET
        rating=excluded.rating, body=excluded.body,
        created_at=datetime('now')
    """, (user["id"], book_id, rating, body))
    conn.commit()
    conn.close()
    flash("Review saved! ✨", "success")
    return redirect(url_for("book_detail", book_id=book_id))

@app.route("/review/<int:book_id>/delete", methods=["POST"])
def delete_review(book_id):
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    conn = get_db()
    conn.execute("DELETE FROM reviews WHERE user_id=? AND book_id=?",
                 (user["id"], book_id))
    conn.commit()
    conn.close()
    flash("Review deleted.", "info")
    return redirect(url_for("book_detail", book_id=book_id))

# ─── READ LATER ───────────────────────────────────────────────────────────────

@app.route("/read-later/toggle/<int:book_id>", methods=["POST"])
def toggle_read_later(book_id):
    user = current_user()
    if not user:
        return jsonify({"error": "not logged in"}), 401
    conn = get_db()
    exists = conn.execute(
        "SELECT 1 FROM read_later WHERE user_id=? AND book_id=?",
        (user["id"], book_id)).fetchone()
    if exists:
        conn.execute("DELETE FROM read_later WHERE user_id=? AND book_id=?",
                     (user["id"], book_id))
        action = "removed"
    else:
        conn.execute("INSERT INTO read_later (user_id,book_id) VALUES (?,?)",
                     (user["id"], book_id))
        action = "added"
    conn.commit()
    conn.close()
    return jsonify({"action": action})

@app.route("/read-later/remove/<int:book_id>", methods=["POST"])
def remove_read_later(book_id):
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    conn = get_db()
    conn.execute("DELETE FROM read_later WHERE user_id=? AND book_id=?",
                 (user["id"], book_id))
    conn.commit()
    conn.close()
    flash("Removed from Read Later.", "info")
    return redirect(url_for("profile"))

# ─── READING STATUS ───────────────────────────────────────────────────────────

@app.route("/status/<int:book_id>", methods=["POST"])
def update_status(book_id):
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    status   = request.form.get("status", "want_to_read")
    progress = int(request.form.get("progress", 0))
    conn = get_db()
    conn.execute("""
        INSERT INTO reading_status (user_id, book_id, status, progress)
        VALUES (?,?,?,?)
        ON CONFLICT(user_id, book_id) DO UPDATE SET
        status=excluded.status, progress=excluded.progress
    """, (user["id"], book_id, status, progress))
    conn.commit()
    conn.close()
    flash("Reading status updated.", "success")
    return redirect(url_for("book_detail", book_id=book_id))

# ─── PROFILE ──────────────────────────────────────────────────────────────────

@app.route("/profile")
def profile():
    user = current_user()
    if not user:
        flash("Please log in to view your profile.", "error")
        return redirect(url_for("login"))

    conn = get_db()
    reviews = conn.execute(
        "SELECT * FROM reviews WHERE user_id=? ORDER BY created_at DESC",
        (user["id"],)).fetchall()
    read_later = conn.execute(
        "SELECT book_id, added_at FROM read_later WHERE user_id=? ORDER BY added_at DESC",
        (user["id"],)).fetchall()
    statuses = conn.execute(
        "SELECT * FROM reading_status WHERE user_id=?",
        (user["id"],)).fetchall()
    conn.close()

    review_books = [{"r": r, "book": enrich(r["book_id"])} for r in reviews
                    if enrich(r["book_id"])]
    read_later_books = [{"book": enrich(rl["book_id"]), "added_at": rl["added_at"]}
                        for rl in read_later if enrich(rl["book_id"])]
    status_map = {s["book_id"]: dict(s) for s in statuses}

    finished_ids = [s["book_id"] for s in statuses if s["status"] == "finished"]
    finished_books = [enrich(book_id) for book_id in finished_ids if enrich(book_id)]
    avg_rating   = (round(sum(r["rating"] for r in reviews) / len(reviews), 1)
                    if reviews else 0)

    reading_streak = 0
    if reviews:
        review_dates = sorted({
            datetime.strptime(r["created_at"][:10], "%Y-%m-%d").date()
            for r in reviews
        }, reverse=True)
        if review_dates:
            current = review_dates[0]
            reading_streak = 1
            for next_date in review_dates[1:]:
                if next_date == current - timedelta(days=1):
                    reading_streak += 1
                    current = next_date
                else:
                    break

    fav_genre = None
    if reviews:
        genre_counts = {}
        for r in reviews:
            b = enrich(r["book_id"])
            if b:
                genre_counts[b["genre"]] = genre_counts.get(b["genre"], 0) + 1
        fav_genre = max(genre_counts, key=genre_counts.get)

    return render_template("profile.html",
                           user=user,
                           review_books=review_books,
                           read_later_books=read_later_books,
                           finished_books=finished_books,
                           status_map=status_map,
                           finished_count=len(finished_ids),
                           avg_rating=avg_rating,
                           reading_streak=reading_streak,
                           fav_genre=fav_genre)

@app.route("/profile/update", methods=["POST"])
def update_profile():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    bio          = request.form.get("bio", "").strip()
    reading_goal = int(request.form.get("reading_goal", 12))
    conn = get_db()
    conn.execute("UPDATE users SET bio=?, reading_goal=? WHERE id=?",
                 (bio, reading_goal, user["id"]))
    conn.commit()
    conn.close()
    flash("Profile updated!", "success")
    return redirect(url_for("profile"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
