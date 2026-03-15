"""
HKUgram – Social Media Application
COMP 3278'26  Scenario 2
Run:  python app.py
"""

import hashlib
import sqlite3
import os
from datetime import datetime
from functools import wraps
from flask import (Flask, g, render_template, request, redirect,
                   url_for, session, jsonify, flash)

# ── Config ────────────────────────────────────────────────────────────────────
DATABASE = 'hkugram.db'
SECRET_KEY = 'hkugram_secret_3278'

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ── Database helpers ──────────────────────────────────────────────────────────
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
    return db


@app.teardown_appcontext
def close_db(_):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        with open('schema.sql', 'r') as f:
            db.executescript(f.read())
        db.commit()
        # Seed demo users if empty
        if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            _seed(db)
            db.commit()


def _seed(db):
    users = [
        ('alice',   _hash('password123'), 'Coffee addict ☕ | HKU CS Year 3'),
        ('bob',     _hash('password123'), 'Into hiking 🏔️ and photography'),
        ('carol',   _hash('password123'), 'Design student | Always creating'),
        ('tianxing',_hash('password123'), 'TA @ COMP3278 | Robotics researcher'),
    ]
    db.executemany(
        "INSERT INTO users (username, password, bio) VALUES (?,?,?)", users)
    # seed posts
    posts = [
        (1, 'Just finished my databases assignment. SQL is actually kinda fun!', None),
        (2, 'Caught an amazing sunset from Lion Rock today 🌅',
         'https://upload.wikimedia.org/wikipedia/commons/thumb/1/10/Lion_Rock_from_Beacon_Hill.jpg/1280px-Lion_Rock_from_Beacon_Hill.jpg'),
        (3, 'New UI mockup for our group project – what do you think?', None),
        (4, 'Welcome to HKUgram everyone! Built with Flask + SQLite 🎉', None),
        (1, 'Anyone else struggling with ER diagrams? 😅', None),
        (2, 'Weekend hike through Sai Kung. The water is so clear! 🌊',
         'https://upload.wikimedia.org/wikipedia/commons/thumb/8/82/Sai_Kung_Country_Park.jpg/1280px-Sai_Kung_Country_Park.jpg'),
    ]
    db.executemany(
        "INSERT INTO posts (user_id, content, image_url) VALUES (?,?,?)", posts)
    # seed some likes
    likes = [(1,2),(1,3),(1,4),(2,1),(2,4),(3,1),(3,2),(4,1),(4,2),(4,3)]
    db.executemany(
        "INSERT OR IGNORE INTO likes (post_id, user_id) VALUES (?,?)", likes)
    # seed comments
    comments = [
        (1, 2, 'Totally agree, JOINs are satisfying once they click!'),
        (1, 4, 'Wait until you get to transactions 😄'),
        (2, 1, 'Stunning photo! Which trail did you take?'),
        (4, 1, 'Thanks for building this, Tianxing!'),
    ]
    db.executemany(
        "INSERT INTO comments (post_id, user_id, content) VALUES (?,?,?)", comments)


def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


# ── Auth helpers ──────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def current_user():
    if 'user_id' not in session:
        return None
    db = get_db()
    return db.execute(
        "SELECT * FROM users WHERE user_id=?", (session['user_id'],)
    ).fetchone()


# ── Routes: Auth ──────────────────────────────────────────────────────────────
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('feed'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        bio      = request.form.get('bio', '').strip()
        if not username or not password:
            flash('Username and password are required.', 'error')
            return render_template('register.html')
        db = get_db()
        existing = db.execute(
            "SELECT user_id FROM users WHERE username=?", (username,)
        ).fetchone()
        if existing:
            flash('Username already taken.', 'error')
            return render_template('register.html')
        db.execute(
            "INSERT INTO users (username, password, bio) VALUES (?,?,?)",
            (username, _hash(password), bio)
        )
        db.commit()
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, _hash(password))
        ).fetchone()
        if user:
            session['user_id']   = user['user_id']
            session['username']  = user['username']
            return redirect(url_for('feed'))
        flash('Invalid username or password.', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ── Routes: Feed ──────────────────────────────────────────────────────────────
@app.route('/feed')
@login_required
def feed():
    sort = request.args.get('sort', 'new')
    db   = get_db()

    order = "p.created_at DESC" if sort == 'new' else "like_count DESC"

    posts = db.execute(f"""
        SELECT p.post_id, p.content, p.image_url, p.created_at,
               u.username, u.user_id,
               COUNT(DISTINCT l.like_id)    AS like_count,
               COUNT(DISTINCT c.comment_id) AS comment_count,
               MAX(CASE WHEN l2.user_id = ? THEN 1 ELSE 0 END) AS user_liked
        FROM   posts p
        JOIN   users u  ON u.user_id  = p.user_id
        LEFT JOIN likes    l  ON l.post_id  = p.post_id
        LEFT JOIN comments c  ON c.post_id  = p.post_id
        LEFT JOIN likes    l2 ON l2.post_id = p.post_id AND l2.user_id = ?
        GROUP  BY p.post_id
        ORDER  BY {order}
    """, (session['user_id'], session['user_id'])).fetchall()

    return render_template('feed.html', posts=posts, sort=sort,
                           user=current_user())


# ── Routes: Posts ─────────────────────────────────────────────────────────────
@app.route('/post/new', methods=['GET', 'POST'])
@login_required
def new_post():
    if request.method == 'POST':
        content   = request.form['content'].strip()
        image_url = request.form.get('image_url', '').strip() or None
        if not content:
            flash('Post content cannot be empty.', 'error')
            return render_template('new_post.html', user=current_user())
        db = get_db()
        db.execute(
            "INSERT INTO posts (user_id, content, image_url) VALUES (?,?,?)",
            (session['user_id'], content, image_url)
        )
        db.commit()
        flash('Post published!', 'success')
        return redirect(url_for('feed'))
    return render_template('new_post.html', user=current_user())


@app.route('/post/<int:post_id>')
@login_required
def view_post(post_id):
    db = get_db()
    post = db.execute("""
        SELECT p.*, u.username,
               COUNT(DISTINCT l.like_id) AS like_count,
               MAX(CASE WHEN l2.user_id=? THEN 1 ELSE 0 END) AS user_liked
        FROM   posts p
        JOIN   users u ON u.user_id = p.user_id
        LEFT JOIN likes l  ON l.post_id  = p.post_id
        LEFT JOIN likes l2 ON l2.post_id = p.post_id AND l2.user_id = ?
        WHERE  p.post_id = ?
        GROUP  BY p.post_id
    """, (session['user_id'], session['user_id'], post_id)).fetchone()
    if not post:
        flash('Post not found.', 'error')
        return redirect(url_for('feed'))

    comments = db.execute("""
        SELECT c.*, u.username
        FROM   comments c
        JOIN   users u ON u.user_id = c.user_id
        WHERE  c.post_id = ?
        ORDER  BY c.created_at ASC
    """, (post_id,)).fetchall()

    return render_template('post.html', post=post, comments=comments,
                           user=current_user())


@app.route('/post/<int:post_id>/delete', methods=['POST'])
@login_required
def delete_post(post_id):
    db = get_db()
    post = db.execute("SELECT user_id FROM posts WHERE post_id=?",
                      (post_id,)).fetchone()
    if post and post['user_id'] == session['user_id']:
        db.execute("DELETE FROM posts WHERE post_id=?", (post_id,))
        db.commit()
        flash('Post deleted.', 'success')
    return redirect(url_for('feed'))


# ── Routes: Likes (AJAX) ──────────────────────────────────────────────────────
@app.route('/post/<int:post_id>/like', methods=['POST'])
@login_required
def toggle_like(post_id):
    db  = get_db()
    uid = session['user_id']
    existing = db.execute(
        "SELECT like_id FROM likes WHERE post_id=? AND user_id=?",
        (post_id, uid)
    ).fetchone()
    if existing:
        db.execute("DELETE FROM likes WHERE post_id=? AND user_id=?",
                   (post_id, uid))
        liked = False
    else:
        db.execute("INSERT INTO likes (post_id, user_id) VALUES (?,?)",
                   (post_id, uid))
        liked = True
    db.commit()
    count = db.execute(
        "SELECT COUNT(*) FROM likes WHERE post_id=?", (post_id,)
    ).fetchone()[0]
    return jsonify({'liked': liked, 'count': count})


# ── Routes: Comments ──────────────────────────────────────────────────────────
@app.route('/post/<int:post_id>/comment', methods=['POST'])
@login_required
def add_comment(post_id):
    content = request.form.get('content', '').strip()
    if content:
        db = get_db()
        db.execute(
            "INSERT INTO comments (post_id, user_id, content) VALUES (?,?,?)",
            (post_id, session['user_id'], content)
        )
        db.commit()
    return redirect(url_for('view_post', post_id=post_id))


# ── Routes: Profile ───────────────────────────────────────────────────────────
@app.route('/profile/<username>')
@login_required
def profile(username):
    db   = get_db()
    prof = db.execute(
        "SELECT * FROM users WHERE username=?", (username,)
    ).fetchone()
    if not prof:
        flash('User not found.', 'error')
        return redirect(url_for('feed'))

    posts = db.execute("""
        SELECT p.*, COUNT(DISTINCT l.like_id) AS like_count,
               COUNT(DISTINCT c.comment_id) AS comment_count
        FROM   posts p
        LEFT JOIN likes    l ON l.post_id = p.post_id
        LEFT JOIN comments c ON c.post_id = p.post_id
        WHERE  p.user_id = ?
        GROUP  BY p.post_id
        ORDER  BY p.created_at DESC
    """, (prof['user_id'],)).fetchall()

    stats = db.execute(
        "SELECT * FROM v_user_activity WHERE user_id=?",
        (prof['user_id'],)
    ).fetchone()

    return render_template('profile.html', prof=prof, posts=posts,
                           stats=stats, user=current_user())


# ── Routes: Analytics ────────────────────────────────────────────────────────
@app.route('/analytics')
@login_required
def analytics():
    db = get_db()
    top_posts = db.execute("""
        SELECT * FROM v_post_likes ORDER BY like_count DESC LIMIT 10
    """).fetchall()
    top_users = db.execute("""
        SELECT * FROM v_user_activity ORDER BY post_count DESC LIMIT 10
    """).fetchall()
    total_posts = db.execute("SELECT COUNT(*) FROM posts").fetchone()[0]
    total_users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_likes = db.execute("SELECT COUNT(*) FROM likes").fetchone()[0]
    return render_template('analytics.html',
                           top_posts=top_posts, top_users=top_users,
                           total_posts=total_posts,
                           total_users=total_users,
                           total_likes=total_likes,
                           user=current_user())


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        init_db()
        print("✅  Database initialised with seed data.")
    else:
        # still apply any new schema changes
        with app.app_context():
            db = get_db()
            with open('schema.sql') as f:
                db.executescript(f.read())
            db.commit()
    app.run(debug=True, port=5000)
