import os
import sqlite3

from dotenv import load_dotenv
from flask import g

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE = os.path.join(BASE_DIR, f"{os.getenv('DB_NAME', 'resume')}.db")

RESUME_FIELDS = ["full_name", "headline", "phone", "location", "summary", "template"]
TEMPLATES = ("classic", "modern", "minimal")
MAX_VERSIONS = 20

# Each section: the form fields in order, and the field that must be filled in.
SECTIONS = {
    "education": {
        "label": "Education", "required": "school",
        "fields": [("school", "School or university"), ("degree", "Degree"),
                   ("field", "Field of study"), ("start_year", "Start year"),
                   ("end_year", "End year")],
    },
    "experience": {
        "label": "Experience", "required": "company",
        "fields": [("company", "Company"), ("role", "Job title"), ("location", "Location"),
                   ("start_date", "Start date"), ("end_date", "End date (or Present)"),
                   ("description", "What you did (one point per line)")],
    },
    "skills": {
        "label": "Skills", "required": "name",
        "fields": [("name", "Skill"), ("level", "Level (optional)")],
    },
    "projects": {
        "label": "Projects", "required": "title",
        "fields": [("title", "Project title"), ("url", "Link (optional)"),
                   ("technologies", "Technologies used"),
                   ("description", "Description (one point per line)")],
    },
    "certifications": {
        "label": "Certifications", "required": "name",
        "fields": [("name", "Certification name"), ("issuer", "Issued by"),
                   ("issued_on", "Issued on"), ("url", "Link (optional)")],
    },
}
for _spec in SECTIONS.values():
    _spec["cols"] = [name for name, _ in _spec["fields"]]


def field_max_len(field):
    return 2000 if field in ("description", "summary") else 200


def _section_table_sql(table, cols):
    col_defs = "".join(f"    {c} TEXT NOT NULL DEFAULT '',\n" for c in cols)
    return f"""
CREATE TABLE IF NOT EXISTS {table} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
{col_defs}    position INTEGER NOT NULL DEFAULT 0
);"""


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    full_name TEXT DEFAULT '',
    headline TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    location TEXT DEFAULT '',
    summary TEXT DEFAULT '',
    template TEXT NOT NULL DEFAULT 'classic',
    public_slug TEXT,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS resume_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    snapshot TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
""" + "".join(_section_table_sql(t, s["cols"]) for t, s in SECTIONS.items())


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _migrate(conn):
    # Adds columns to databases created by earlier versions of the app.
    existing = [row[1] for row in conn.execute("PRAGMA table_info(resumes)")]
    if "template" not in existing:
        conn.execute("ALTER TABLE resumes ADD COLUMN template TEXT NOT NULL DEFAULT 'classic'")
    if "public_slug" not in existing:
        conn.execute("ALTER TABLE resumes ADD COLUMN public_slug TEXT")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_resumes_public_slug ON resumes(public_slug)")


def init_db():
    conn = sqlite3.connect(DATABASE)
    try:
        conn.executescript(SCHEMA)
        _migrate(conn)
        conn.commit()
    finally:
        conn.close()


# ---------- Users ----------

def get_user_by_id(user_id):
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_user_by_email(email):
    return get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def create_user(name, email, password_hash):
    db = get_db()
    db.execute("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
               (name, email, password_hash))
    db.commit()


def update_password(user_id, password_hash):
    db = get_db()
    db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))
    db.commit()


# ---------- Resume (personal details) ----------

def get_resume(user_id):
    row = get_db().execute("SELECT * FROM resumes WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else {}


def get_resume_by_slug(slug):
    if not slug:
        return None
    row = get_db().execute("SELECT * FROM resumes WHERE public_slug = ?", (slug,)).fetchone()
    return dict(row) if row else None


def save_resume(user_id, data):
    db = get_db()
    cols = ", ".join(RESUME_FIELDS)
    marks = ", ".join(["?"] * len(RESUME_FIELDS))
    updates = ", ".join(f"{f} = excluded.{f}" for f in RESUME_FIELDS)
    db.execute(
        f"""INSERT INTO resumes (user_id, {cols}, updated_at)
            VALUES (?, {marks}, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET {updates}, updated_at = CURRENT_TIMESTAMP""",
        [user_id, *[data[f] for f in RESUME_FIELDS]],
    )
    db.commit()


def set_public_slug(user_id, slug):
    """Returns False if the user has not saved a resume yet."""
    db = get_db()
    cursor = db.execute("UPDATE resumes SET public_slug = ? WHERE user_id = ?", (slug, user_id))
    db.commit()
    return cursor.rowcount > 0


# ---------- Structured sections ----------

def _check(table):
    if table not in SECTIONS:
        raise ValueError(f"Unknown section: {table}")


def _insert_sql(table):
    cols = SECTIONS[table]["cols"]
    names = ", ".join(["user_id", *cols, "position"])
    marks = ", ".join(["?"] * (len(cols) + 2))
    return f"INSERT INTO {table} ({names}) VALUES ({marks})"


def list_section(table, user_id):
    _check(table)
    rows = get_db().execute(
        f"SELECT * FROM {table} WHERE user_id = ? ORDER BY position, id", (user_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def insert_section_item(table, user_id, data):
    _check(table)
    db = get_db()
    position = db.execute(
        f"SELECT COALESCE(MAX(position), 0) + 1 FROM {table} WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
    values = [str(data.get(c, "")).strip() for c in SECTIONS[table]["cols"]]
    db.execute(_insert_sql(table), [user_id, *values, position])
    db.commit()


def remove_section_item(table, user_id, item_id):
    _check(table)
    db = get_db()
    # Filtering by user_id means users can only delete their own entries.
    db.execute(f"DELETE FROM {table} WHERE id = ? AND user_id = ?", (item_id, user_id))
    db.commit()


# ---------- Version history ----------

def take_snapshot(user_id):
    resume = get_resume(user_id)
    snap = {"resume": {f: resume.get(f, "") for f in RESUME_FIELDS} if resume else None}
    for table, spec in SECTIONS.items():
        snap[table] = [{c: item[c] for c in spec["cols"]} for item in list_section(table, user_id)]
    return snap


def save_version(user_id, snapshot_json):
    db = get_db()
    db.execute("INSERT INTO resume_versions (user_id, snapshot) VALUES (?, ?)",
               (user_id, snapshot_json))
    # Keep only the newest MAX_VERSIONS versions for this user.
    db.execute(
        """DELETE FROM resume_versions WHERE user_id = ? AND id NOT IN (
               SELECT id FROM resume_versions WHERE user_id = ?
               ORDER BY id DESC LIMIT ?)""",
        (user_id, user_id, MAX_VERSIONS),
    )
    db.commit()


def list_versions(user_id):
    rows = get_db().execute(
        "SELECT id, created_at FROM resume_versions WHERE user_id = ? ORDER BY id DESC",
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_version(user_id, version_id):
    return get_db().execute(
        "SELECT snapshot FROM resume_versions WHERE id = ? AND user_id = ?",
        (version_id, user_id),
    ).fetchone()


def replace_sections(user_id, snapshot):
    db = get_db()
    for table, spec in SECTIONS.items():
        db.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
        items = snapshot.get(table)
        if not isinstance(items, list):
            continue
        for position, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            values = [str(item.get(c) or "")[:field_max_len(c)] for c in spec["cols"]]
            db.execute(_insert_sql(table), [user_id, *values, position])
    db.commit()