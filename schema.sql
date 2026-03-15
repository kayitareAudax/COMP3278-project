-- HKUgram Social Media Application - Schema
-- COMP 3278'26 - Scenario 2

-- Users table
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT    NOT NULL UNIQUE,
    password    TEXT    NOT NULL,          -- stored as SHA-256 hex
    bio         TEXT    DEFAULT '',
    created_at  DATETIME DEFAULT (datetime('now'))
);

-- Posts table
CREATE TABLE IF NOT EXISTS posts (
    post_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    content     TEXT    NOT NULL,
    image_url   TEXT    DEFAULT NULL,      -- optional external image URL
    created_at  DATETIME DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Likes table  (one row per user-post pair)
CREATE TABLE IF NOT EXISTS likes (
    like_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id     INTEGER NOT NULL,
    user_id     INTEGER NOT NULL,
    created_at  DATETIME DEFAULT (datetime('now')),
    UNIQUE (post_id, user_id),
    FOREIGN KEY (post_id) REFERENCES posts(post_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Comments table
CREATE TABLE IF NOT EXISTS comments (
    comment_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id     INTEGER NOT NULL,
    user_id     INTEGER NOT NULL,
    content     TEXT    NOT NULL,
    created_at  DATETIME DEFAULT (datetime('now')),
    FOREIGN KEY (post_id) REFERENCES posts(post_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_posts_user   ON posts(user_id);
CREATE INDEX IF NOT EXISTS idx_posts_time   ON posts(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_likes_post   ON likes(post_id);
CREATE INDEX IF NOT EXISTS idx_comments_post ON comments(post_id);

-- ─── Analytics Views ─────────────────────────────────────────────────────────

-- Most liked posts
CREATE VIEW IF NOT EXISTS v_post_likes AS
    SELECT p.post_id,
           p.content,
           u.username,
           COUNT(l.like_id) AS like_count,
           p.created_at
    FROM   posts p
    JOIN   users u ON u.user_id = p.user_id
    LEFT JOIN likes l ON l.post_id = p.post_id
    GROUP  BY p.post_id;

-- Most active users (by post count)
CREATE VIEW IF NOT EXISTS v_user_activity AS
    SELECT u.user_id,
           u.username,
           COUNT(DISTINCT p.post_id)   AS post_count,
           COUNT(DISTINCT l.like_id)   AS likes_given,
           COUNT(DISTINCT c.comment_id) AS comments_made
    FROM   users u
    LEFT JOIN posts    p ON p.user_id = u.user_id
    LEFT JOIN likes    l ON l.user_id = u.user_id
    LEFT JOIN comments c ON c.user_id = u.user_id
    GROUP  BY u.user_id;
