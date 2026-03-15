# HKUgram — COMP 3278'26 Group Project (Scenario 2)

A social media web application built with **Flask + SQLite**.

---

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the app
```bash
python app.py
```

The database (`hkugram.db`) is created automatically on first run with seed data.

### 3. Open in browser
```
http://127.0.0.1:5000
```

Demo credentials: **alice / password123** (or bob, carol, tianxing)

---

## Project Structure

```
hkugram/
├── app.py            ← Flask application (routes, auth, API logic)
├── schema.sql        ← SQL schema + views
├── requirements.txt
├── hkugram.db        ← SQLite database (auto-created)
└── templates/
    ├── base.html     ← Shared layout + styles
    ├── login.html
    ├── register.html
    ├── feed.html     ← Main post feed (sort by new / popular)
    ├── new_post.html ← Create a post
    ├── post.html     ← Single post + comments
    ├── profile.html  ← User profile & post history
    └── analytics.html← Platform analytics dashboard
```

---

## Database Schema

| Table      | Description                              |
|------------|------------------------------------------|
| `users`    | Accounts with username, password (SHA-256), bio |
| `posts`    | Posts with text content + optional image URL |
| `likes`    | One row per user-post like (unique constraint) |
| `comments` | Comments on posts                        |

### Views
- `v_post_likes` — posts with their like counts
- `v_user_activity` — per-user post/like/comment counts

---

## Features Implemented

- ✅ User registration & login (SHA-256 password hashing)
- ✅ Create & delete posts (text + optional image URL)
- ✅ Feed sorted by newest or most popular
- ✅ Like / unlike posts (AJAX, no page reload)
- ✅ Comment on posts
- ✅ User profile pages with activity stats
- ✅ Analytics dashboard (top posts, top users, KPIs)
- ✅ SQL views for analytics queries

---

## Extending the Project (Bonus Ideas)

- Text-to-SQL with Vanna.ai for natural language queries
- Follow/unfollow users
- Search posts by keyword
- WebSocket for real-time feed updates
