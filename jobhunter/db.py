"""SQLite storage for JobHunter. Single local file, thread-safe via a lock."""
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("JOBHUNTER_DATA", os.path.join(BASE_DIR, "data"))
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "jobhunter.db")

_lock = threading.RLock()
_conn = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  uid TEXT UNIQUE,
  source TEXT, title TEXT, company TEXT, location TEXT, url TEXT,
  description TEXT DEFAULT '', emails TEXT DEFAULT '[]',
  posted_at TEXT, found_at TEXT,
  score INTEGER, score_reason TEXT,
  status TEXT DEFAULT 'new',
  details_fetched INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE TABLE IF NOT EXISTS applications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id INTEGER, to_email TEXT, subject TEXT, body TEXT,
  message_id TEXT, sent_at TEXT, status TEXT DEFAULT 'sent', error TEXT,
  method TEXT DEFAULT 'email'
);
CREATE TABLE IF NOT EXISTS replies (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  application_id INTEGER, from_addr TEXT, from_name TEXT, subject TEXT, snippet TEXT,
  received_at TEXT, msg_id TEXT UNIQUE, category TEXT, seen INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  started_at TEXT, finished_at TEXT,
  found INTEGER DEFAULT 0, new INTEGER DEFAULT 0, matched INTEGER DEFAULT 0,
  sent INTEGER DEFAULT 0, replies INTEGER DEFAULT 0, error TEXT
);
CREATE TABLE IF NOT EXISTS logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, level TEXT, msg TEXT
);
"""


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def conn():
    global _conn
    with _lock:
        if _conn is None:
            _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
            _conn.row_factory = sqlite3.Row
            _conn.execute("PRAGMA journal_mode=WAL")
            _conn.executescript(SCHEMA)
            cols = {r[1] for r in _conn.execute("PRAGMA table_info(jobs)")}
            for col in ("work_mode", "place", "place_scope"):
                if col not in cols:
                    _conn.execute(f"ALTER TABLE jobs ADD COLUMN {col} TEXT DEFAULT ''")
            _conn.commit()
        return _conn


def execute(sql, params=()):
    with _lock:
        c = conn()
        cur = c.execute(sql, params)
        c.commit()
        return cur


def query(sql, params=()):
    with _lock:
        return [dict(r) for r in conn().execute(sql, params).fetchall()]


def one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else None


# ---------- settings ----------
DEFAULTS = {
    "profile": {
        "full_name": "", "headline": "", "phone": "", "links": "",
        "roles": ["Frontend Developer"], "prompt": "", "location": "Egypt",
        "keywords": "", "exclude": "", "seniority": "any",
        "remote_ok": True, "max_years": 5,
    },
    "cv": {"filename": "", "path": "", "text": "", "uploaded_at": ""},
    "gmail": {"address": "", "connected": False, "checked_at": ""},
    "sources": {"linkedin": True, "wuzzuf": True, "remotive": True,
                "jobicy": True, "remoteok": False, "arbeitnow": False},
    "automation": {"enabled": True, "interval_min": 30, "mode": "review",
                   "min_score": 60, "daily_limit": 15, "dry_run": False,
                   "notify": True},
    "ai": {"provider": "none", "model": ""},
    "social": {"linkedin_posts": False, "facebook_posts": False, "groups": [],
               "show_browser": False, "linkedin_connected": False, "facebook_connected": False,
               "runs_per_day": 2, "start_hour": 10, "end_hour": 22, "last_runs": [], "stopped_reason": ""},
    "template": {
        "subject": "Application for {title} position - {name}",
        "body": (
            "Dear {company} Hiring Team,\n\n"
            "I came across your opening for the {title} position and I would like to apply.\n\n"
            "I am a {headline} with hands-on experience in {skills}. "
            "I enjoy building fast, reliable products and I would be glad to bring that to {company}.\n\n"
            "My CV is attached. I would welcome the chance to talk about the role.\n\n"
            "Best regards,\n{name}\n{phone}\n{links}"
        ),
    },
}


def get_setting(key):
    row = one("SELECT value FROM settings WHERE key=?", (key,))
    base = json.loads(json.dumps(DEFAULTS.get(key, {})))
    if row:
        val = json.loads(row["value"])
        if isinstance(base, dict) and isinstance(val, dict):
            base.update(val)
            return base
        return val
    return base


def set_setting(key, value):
    execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value)))


def cv_file():
    """Path of the uploaded CV if the file really exists, else None.
    If the app folder was moved, the saved absolute path goes stale: fall back to
    data/cv/<same file name> and save the corrected path."""
    cv = get_setting("cv")
    path = cv.get("path") or ""
    if path and os.path.isfile(path):
        return path
    name = os.path.basename(path) or cv.get("filename") or ""
    local = os.path.join(DATA_DIR, "cv", name) if name else ""
    if local and os.path.isfile(local):
        cv["path"] = local
        set_setting("cv", cv)
        return local
    return None


def all_settings():
    return {k: get_setting(k) for k in DEFAULTS}


def log(msg, level="info"):
    execute("INSERT INTO logs(ts,level,msg) VALUES(?,?,?)", (now_iso(), level, str(msg)[:2000]))
    execute("DELETE FROM logs WHERE id < (SELECT MAX(id) - 2000 FROM logs)")
    print(f"[{level}] {msg}", flush=True)


def mark_interrupted_runs():
    """Close runs left open by a previous boot (crash / kill / power loss).

    Any row with finished_at IS NULL must belong to an older process,
    because the current boot has not started a cycle yet. Only the runs
    bookkeeping is touched - jobs / applications are never modified here.
    Returns the number of rows closed.
    """
    with _lock:
        c = conn()
        now = now_iso()
        cur = c.execute(
            "UPDATE runs SET finished_at=?, error='interrupted' WHERE finished_at IS NULL",
            (now,),
        )
        c.commit()
        n = cur.rowcount
    if n:
        log(f"Closed {n} interrupted run(s) from a previous boot")
    return n
