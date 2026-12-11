"""Local web API + UI. Bound to 127.0.0.1 only - nothing is exposed to the network."""
import json
import os
import shutil
import threading
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import ai, db, engine, mailer, notifier
from .secrets_store import backend_name, get_secret, set_secret
from .textutil import extract_emails, find_skills, guess_name_from_cv, guess_phone, read_cv

STATIC = os.path.join(db.BASE_DIR, "static")
app = FastAPI(title="JobHunter")


def _job_out(j):
    j = dict(j)
    j["emails"] = json.loads(j.get("emails") or "[]")
    j["description"] = (j.get("description") or "")[:6000]
    return j


# ---------- status ----------
@app.get("/api/status")
def status():
    s = db.all_settings()
    c = lambda sql, p=(): db.one(sql, p)["n"]
    unseen = c("SELECT COUNT(*) n FROM replies WHERE seen=0 AND category!='bounce'")
    try:
        from .sources import social
        soc_avail = social.available()
        login_busy = social.login_in_progress()
    except Exception:
        soc_avail, login_busy = False, False
    eng = dict(engine.state)
    if not eng.get("last_run"):
        # In-memory last_run is None right after a restart: fall back to the
        # persisted MAX(finished_at) so the UI shows "preparing" instead of
        # "starting the first search" when old runs exist.
        try:
            eng["last_run"] = engine.persisted_last_run()
        except Exception:
            pass
    return {
        "engine": eng,
        "setup": {
            "profile": bool(s["profile"].get("roles")) and bool(s["profile"].get("full_name")),
            "cv": bool(db.cv_file()),
            "gmail": bool(s["gmail"].get("connected") and get_secret("gmail_app_password")),
            "ai": ai.enabled(),
        },
        "social": {"available": soc_avail, "login_in_progress": login_busy,
                   "linkedin": s["social"].get("linkedin_connected"), "facebook": s["social"].get("facebook_connected"),
                   "last_runs": (s["social"].get("last_runs") or [])[-2:], "stopped_reason": s["social"].get("stopped_reason", "")},
        "counts": {
            "found": c("SELECT COUNT(*) n FROM jobs"),
            "matched": c("SELECT COUNT(*) n FROM jobs WHERE status IN ('ready','apply_manually','applied','duplicate')"),
            "applied": c("SELECT COUNT(*) n FROM applications WHERE status IN ('sent','replied','bounced','test')")
                       + c("SELECT COUNT(*) n FROM applications WHERE method='manual' AND status NOT IN ('sent','replied','bounced','test','failed')"),
            "replied": c("SELECT COUNT(DISTINCT application_id) n FROM replies WHERE category!='bounce'"),
            "unseen_replies": unseen,
            "ready": c("SELECT COUNT(*) n FROM jobs WHERE status='ready'"),
            "manual": c("SELECT COUNT(*) n FROM jobs WHERE status='apply_manually'"),
            "sent_today": engine.sent_today(),
        },
        "daily_limit": s["automation"].get("daily_limit"),
        "mode": s["automation"].get("mode", "review"),
        "secrets_backend": backend_name(),
        "notifications": notifier.recent[-10:],
    }


@app.get("/api/activity")
def activity(days: int = 14):
    out = []
    today = datetime.now().astimezone().date()
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        start = datetime.combine(d, datetime.min.time()).astimezone().astimezone(timezone.utc).isoformat(timespec="seconds")
        end = datetime.combine(d + timedelta(days=1), datetime.min.time()).astimezone().astimezone(timezone.utc).isoformat(timespec="seconds")
        out.append({
            "date": d.isoformat(),
            "found": db.one("SELECT COUNT(*) n FROM jobs WHERE found_at>=? AND found_at<?", (start, end))["n"],
            "sent": db.one("SELECT COUNT(*) n FROM applications WHERE sent_at>=? AND sent_at<? AND status!='failed'", (start, end))["n"],
            "replies": db.one("SELECT COUNT(*) n FROM replies WHERE received_at>=? AND received_at<?", (start, end))["n"],
        })
    return out


@app.get("/api/runs")
def runs():
    return db.query("SELECT * FROM runs ORDER BY id DESC LIMIT 30")


@app.get("/api/logs")
def logs(limit: int = 150):
    return db.query("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,))


# ---------- jobs ----------
def _job_filters(q="", source="", work="", where=""):
    sql, p = "", []
    if source:
        sql += " AND source LIKE ?"
        p.append(source + "%")
    if work:
        sql += " AND work_mode=?"
        p.append(work)
    if where == "egypt":
        sql += " AND place_scope IN ('egypt')"
    elif where == "egypt_or_remote":
        sql += " AND place_scope IN ('egypt','remote_open')"
    elif where == "remote_open":
        sql += " AND place_scope='remote_open'"
    elif where == "abroad":
        sql += " AND place_scope IN ('abroad','remote_restricted')"
    if q:
        sql += " AND (title LIKE ? OR company LIKE ? OR location LIKE ?)"
        p += [f"%{q}%"] * 3
    return sql, p


@app.get("/api/jobs/counts")
def job_counts(q: str = "", source: str = "", work: str = "", where: str = ""):
    extra, p = _job_filters(q, source, work, where)
    rows = db.query(f"SELECT status, COUNT(*) n FROM jobs WHERE 1=1 {extra} GROUP BY status", tuple(p))
    return {r["status"]: r["n"] for r in rows}


@app.get("/api/jobs")
def jobs(status: str = "", q: str = "", source: str = "", work: str = "", where: str = "", limit: int = 300):
    sql = "SELECT * FROM jobs WHERE 1=1"
    p = []
    if status:
        sts = status.split(",")
        sql += f" AND status IN ({','.join('?' * len(sts))})"
        p += sts
    extra, ep = _job_filters(q, source, work, where)
    sql += extra
    p += ep
    sql += " ORDER BY score DESC, found_at DESC LIMIT ?"
    p.append(limit)
    return [_job_out(j) for j in db.query(sql, tuple(p))]


@app.get("/api/jobs/{jid}")
def job(jid: int):
    j = db.one("SELECT * FROM jobs WHERE id=?", (jid,))
    if not j:
        raise HTTPException(404, "Job not found")
    out = _job_out(j)
    out["applications"] = db.query("SELECT * FROM applications WHERE job_id=? ORDER BY id DESC", (jid,))
    return out


@app.post("/api/jobs/{jid}/draft")
def job_draft(jid: int):
    j = db.one("SELECT * FROM jobs WHERE id=?", (jid,))
    if not j:
        raise HTTPException(404, "Job not found")
    j = _job_out(j)
    subject, body = mailer.draft(j)
    return {"to": (j["emails"] or [""])[0], "subject": subject, "body": body}


class SendIn(BaseModel):
    to: str
    subject: str
    body: str


@app.post("/api/jobs/{jid}/send")
def job_send(jid: int, data: SendIn):
    j = db.one("SELECT * FROM jobs WHERE id=?", (jid,))
    if not j:
        raise HTTPException(404, "Job not found")
    if not db.cv_file():
        raise HTTPException(400, "Your CV file is missing - upload it in Settings first")
    j = _job_out(j)
    try:
        aid = engine.apply_by_email(j, data.to.strip(), data.subject, data.body)
    except Exception as e:
        raise HTTPException(400, f"Couldn't send: {e}")
    return {"ok": True, "application_id": aid}


@app.post("/api/jobs/{jid}/mark-applied")
def job_mark_applied(jid: int):
    j = db.one("SELECT * FROM jobs WHERE id=?", (jid,))
    if not j:
        raise HTTPException(404, "Job not found")
    db.execute("UPDATE jobs SET status='applied' WHERE id=?", (jid,))
    db.execute("INSERT INTO applications(job_id,to_email,subject,sent_at,status,method) VALUES(?,?,?,?,?,?)",
               (jid, "", f"Applied on {j['source']}", db.now_iso(), "sent", "manual"))
    return {"ok": True}


@app.post("/api/jobs/{jid}/ignore")
def job_ignore(jid: int):
    db.execute("UPDATE jobs SET status='ignored' WHERE id=?", (jid,))
    return {"ok": True}


class PasteIn(BaseModel):
    text: str
    url: str = ""


@app.post("/api/jobs/paste")
def job_paste(data: PasteIn):
    from .matcher import score
    from .sources.social import post_to_job
    if len(data.text.strip()) < 20:
        raise HTTPException(400, "Paste the full post text")
    j = post_to_job("pasted", data.text, data.url, "")
    j["source"] = "pasted"
    new = engine.save_jobs([j])
    if not new:
        raise HTTPException(400, "This post is already in your list")
    row = new[0]
    sc, reason = score(row)
    status = "ready" if row["emails"] else "apply_manually"
    db.execute("UPDATE jobs SET score=?, score_reason=?, status=? WHERE id=?", (sc, reason, status, row["id"]))
    return _job_out(db.one("SELECT * FROM jobs WHERE id=?", (row["id"],)))


# ---------- applications / replies ----------
@app.get("/api/applications")
def applications():
    rows = db.query("""SELECT a.*, j.title, j.company, j.url, j.source,
                       (SELECT COUNT(*) FROM replies r WHERE r.application_id=a.id) AS reply_count
                       FROM applications a LEFT JOIN jobs j ON j.id=a.job_id ORDER BY a.id DESC LIMIT 500""")
    return rows


@app.get("/api/replies")
def replies():
    return db.query("""SELECT r.*, a.to_email, a.subject AS sent_subject, j.title, j.company, j.id AS job_id
                       FROM replies r LEFT JOIN applications a ON a.id=r.application_id
                       LEFT JOIN jobs j ON j.id=a.job_id ORDER BY r.received_at DESC LIMIT 300""")


@app.post("/api/replies/{rid}/seen")
def reply_seen(rid: int):
    db.execute("UPDATE replies SET seen=1 WHERE id=?", (rid,))
    return {"ok": True}


# ---------- settings ----------
@app.get("/api/settings")
def get_settings():
    s = db.all_settings()
    s["cv"] = {k: v for k, v in s["cv"].items() if k != "text"} | {"chars": len(s["cv"].get("text", "")),
                                                                    "skills": find_skills(s["cv"].get("text", ""))}
    s["ai"]["has_key"] = bool(get_secret("ai_key"))
    return s


class SettingsIn(BaseModel):
    profile: dict | None = None
    sources: dict | None = None
    automation: dict | None = None
    template: dict | None = None
    social: dict | None = None
    ai: dict | None = None


@app.put("/api/settings")
def put_settings(data: SettingsIn):
    for key in ("profile", "sources", "automation", "template", "social"):
        val = getattr(data, key)
        if val is not None:
            cur = db.get_setting(key)
            if key == "social":
                val = {k: v for k, v in val.items() if not k.endswith("_connected") and k not in ("last_runs", "stopped_reason")}
                if val.get("linkedin_posts") or val.get("facebook_posts"):
                    val["stopped_reason"] = ""
            if key == "automation" and "interval_min" in val:
                val["interval_min"] = max(10, min(240, int(val["interval_min"])))
            cur.update(val)
            db.set_setting(key, cur)
    if data.ai is not None:
        cur = db.get_setting("ai")
        key = data.ai.pop("key", None)
        data.ai.pop("has_key", None)
        cur.update(data.ai)
        db.set_setting("ai", cur)
        if key is not None:
            set_secret("ai_key", key.strip())
    return get_settings()


@app.post("/api/cv")
async def upload_cv(file: UploadFile = File(...)):
    name = os.path.basename(file.filename or "cv.pdf")
    if not name.lower().endswith((".pdf", ".docx", ".txt")):
        raise HTTPException(400, "Upload a PDF or Word (.docx) file")
    folder = os.path.join(db.DATA_DIR, "cv")
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        try:
            os.remove(os.path.join(folder, f))
        except OSError:
            pass
    path = os.path.join(folder, name)
    with open(path, "wb") as out:
        shutil.copyfileobj(file.file, out)
    try:
        text = read_cv(path)
    except Exception as e:
        raise HTTPException(400, f"Couldn't read this file: {e}")
    if len(text) < 50:
        raise HTTPException(400, "This CV has almost no readable text (is it a scanned image?). Export it as a text PDF.")
    db.set_setting("cv", {"filename": name, "path": path, "text": text, "uploaded_at": db.now_iso()})
    prof = db.get_setting("profile")
    changed = False
    if not prof.get("full_name"):
        prof["full_name"] = guess_name_from_cv(text); changed = True
    if not prof.get("phone"):
        prof["phone"] = guess_phone(text); changed = True
    if changed:
        db.set_setting("profile", prof)
    return get_settings()


@app.get("/api/cv/file")
def cv_file():
    p = db.get_setting("cv").get("path")
    if not p or not os.path.exists(p):
        raise HTTPException(404, "No CV uploaded")
    return FileResponse(p, filename=os.path.basename(p))


class GmailIn(BaseModel):
    address: str
    app_password: str


@app.post("/api/gmail/connect")
def gmail_connect(data: GmailIn):
    addr = data.address.strip()
    pw = data.app_password.replace(" ", "").strip()
    if "@" not in addr or len(pw) < 8:
        raise HTTPException(400, "Enter your Gmail address and the 16-letter app password")
    try:
        mailer.test_connection(addr, pw)
    except Exception as e:
        msg = str(e)
        if "Application-specific password required" in msg or "BadCredentials" in msg or "535" in msg:
            msg = "Gmail rejected the login. Use an App Password (not your normal password) and make sure 2-Step Verification is on."
        raise HTTPException(400, msg)
    set_secret("gmail_app_password", pw)
    db.set_setting("gmail", {"address": addr, "connected": True, "checked_at": db.now_iso()})
    return {"ok": True}


@app.post("/api/gmail/disconnect")
def gmail_disconnect():
    set_secret("gmail_app_password", "")
    db.set_setting("gmail", {"address": "", "connected": False, "checked_at": ""})
    return {"ok": True}


@app.post("/api/gmail/test")
def gmail_test():
    addr, _ = mailer.creds()
    if not addr:
        raise HTTPException(400, "Connect Gmail first")
    j = {"title": "Frontend Developer (sample)", "company": "Sample Company", "description": "React, TypeScript, Next.js", "emails": [addr]}
    sub, body = mailer.draft(j)
    try:
        mailer.send(addr, "[JobHunter test] " + sub, body, db.get_setting("cv").get("path"))
    except Exception as e:
        raise HTTPException(400, f"Couldn't send: {e}")
    return {"ok": True, "to": addr}


@app.post("/api/ai/test")
def ai_test():
    if not ai.enabled():
        raise HTTPException(400, "Choose a provider and paste an API key first")
    try:
        out = ai.complete('Reply with JSON {"ok": true}')
    except Exception as e:
        raise HTTPException(400, f"AI test failed: {e}")
    return {"ok": bool(out.get("ok")), "model": ai.last_model or db.get_setting("ai").get("model") or ""}


class PromptIn(BaseModel):
    prompt: str


@app.post("/api/ai/roles")
def ai_roles(data: PromptIn):
    if not ai.enabled():
        raise HTTPException(400, "Connect an AI provider first, or type your roles directly")
    try:
        return ai.roles_from_prompt(data.prompt)
    except Exception as e:
        raise HTTPException(400, f"AI failed: {e}")


# ---------- social logins ----------
@app.post("/api/social/{site}/login")
def social_login(site: str):
    from .sources import social
    if site not in ("linkedin", "facebook"):
        raise HTTPException(404, "Unknown site")
    if not social.available():
        raise HTTPException(400, "The browser component isn't installed. Run install.bat again.")
    if not social.start_login(site):
        raise HTTPException(400, "A sign-in window is already open")
    return {"ok": True}


@app.post("/api/social/{site}/disconnect")
def social_disconnect(site: str):
    from .sources import social
    try:
        social.disconnect(site)
    except Exception as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


# ---------- control ----------
@app.post("/api/run-now")
def run_now():
    if engine.state["running"]:
        return {"ok": True, "already": True}
    threading.Thread(target=engine.run_cycle, kwargs={"manual": True}, daemon=True).start()
    return {"ok": True}


@app.post("/api/social/read-now")
def social_read_now():
    soc = db.get_setting("social")
    if not (soc.get("linkedin_posts") or soc.get("facebook_posts")):
        raise HTTPException(400, "Turn on LinkedIn posts or Facebook groups first")
    if engine.state["running"]:
        raise HTTPException(400, "A search is running right now. Try again in a few minutes.")
    from datetime import datetime as _dt
    today = _dt.now().astimezone().date()
    n = sum(1 for r in soc.get("last_runs") or [] if engine._local_date(r) == today)
    if n >= 3:
        raise HTTPException(400, f"Posts were already read {n} times today. To keep your account safe, wait until tomorrow.")
    threading.Thread(target=engine.run_cycle, kwargs={"manual": True, "force_posts": True}, daemon=True).start()
    return {"ok": True}


@app.post("/api/check-replies")
def check_replies():
    return {"new": engine.check_replies_now()}


@app.post("/api/pause")
def pause(data: dict):
    a = db.get_setting("automation")
    a["enabled"] = bool(data.get("enabled", True))
    db.set_setting("automation", a)
    engine.state["paused"] = not a["enabled"]
    return {"enabled": a["enabled"]}


@app.get("/api/health")
def health():
    return {"ok": True, "app": "JobHunter"}


@app.exception_handler(Exception)
async def all_errors(request, exc):
    db.log(f"API error {request.url.path}: {exc}", "error")
    return JSONResponse({"detail": str(exc)}, status_code=500)


app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
