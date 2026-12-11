"""The automatic loop: search -> score -> apply -> check replies, every N minutes while online."""
import json
import re
import socket
import threading
import time
import traceback
from datetime import datetime, timedelta, timezone

from . import db, mailer, matcher, notifier
from .sources import linkedin, remote_apis, wuzzuf
from .textutil import application_emails

NO_EMAIL_SOURCES = ("remotive", "jobicy", "remoteok", "arbeitnow")  # these boards use apply links; emails in them are contacts

state = {"running": False, "phase": "idle", "last_run": None, "next_run": None,
         "online": None, "last_reply_check": None, "paused": False}
_run_lock = threading.Lock()
cooldown = {}  # source -> unix time until which we leave it alone (after HTTP 429)
RESUME_MIN_DELAY = 120  # min wait before the first auto run when the schedule is overdue after a reboot


def _is_429(e):
    return "429" in str(e) or "Too Many Requests" in str(e)


def _cool(source, minutes=60):
    cooldown[source] = time.time() + minutes * 60
    db.log(f"{source} asked us to slow down - skipping it for {minutes} minutes", "warn")


def _cooling(source):
    return cooldown.get(source, 0) > time.time()
_wake = threading.Event()


def online():
    for host, port in (("1.1.1.1", 53), ("8.8.8.8", 53), ("www.google.com", 443)):
        try:
            socket.create_connection((host, port), timeout=3).close()
            return True
        except OSError:
            continue
    return False


def _emails_for(j):
    if j["source"] in NO_EMAIL_SOURCES:
        return []
    if j["source"].endswith("_post") or j["source"] == "pasted":
        return application_emails(j.get("description", ""), strict=False)
    return application_emails(j.get("description", ""))


def save_jobs(jobs):
    new = []
    for j in jobs:
        if not j.get("title") or not j.get("uid"):
            continue
        j["emails"] = _emails_for(j)
        matcher.annotate(j)
        cur = db.execute(
            "INSERT OR IGNORE INTO jobs(uid,source,title,company,location,url,description,emails,posted_at,found_at,details_fetched,"
            "work_mode,place,place_scope) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (j["uid"], j["source"], j["title"], j["company"], j["location"], j["url"], j["description"],
             json.dumps(j["emails"]), j["posted_at"], db.now_iso(),
             1 if j["description"] else 0, j["work_mode"], j["place"], j["place_scope"]))
        if cur.rowcount:
            row = dict(j)
            row["id"] = cur.lastrowid
            row["emails"] = j["emails"]
            new.append(row)
    return new


def sent_today():
    start = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    r = db.one("SELECT COUNT(*) n FROM applications WHERE method='email' AND status!='failed' AND sent_at>=?",
               (start.isoformat(timespec="seconds"),))
    return r["n"] if r else 0


def persisted_last_run():
    """Last finished run saved in the DB (survives restarts, unlike state['last_run']).

    Returns the MAX(finished_at) ISO string or None when no run has finished yet.
    """
    try:
        row = db.one("SELECT MAX(finished_at) m FROM runs WHERE finished_at IS NOT NULL")
        return (row or {}).get("m")
    except Exception:
        return None


def recently_emailed(addr, days=30):
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
    return db.one("SELECT id FROM applications WHERE lower(to_email)=? AND sent_at>=? AND status!='failed'",
                  (addr.lower(), since)) is not None


def apply_by_email(job_row, to_addr=None, subject=None, body=None):
    """Sends the application email with the CV attached. Returns application id."""
    emails = job_row["emails"] if isinstance(job_row["emails"], list) else json.loads(job_row["emails"] or "[]")
    to_addr = to_addr or (emails[0] if emails else None)
    if not to_addr:
        raise RuntimeError("This job has no email address")
    if not subject or not body:
        subject, body = mailer.draft(job_row)
    cv_path = db.cv_file()
    if not cv_path:
        db.log(f"Not sent to {to_addr}: your CV file is missing - upload it again in Settings", "error")
        raise RuntimeError("Your CV file is missing - upload it again in Settings")
    dry = db.get_setting("automation").get("dry_run", False)
    try:
        mid = mailer.send(to_addr, subject, body, cv_path, dry_run=dry)
        cur = db.execute("INSERT INTO applications(job_id,to_email,subject,body,message_id,sent_at,status,method) VALUES(?,?,?,?,?,?,?,?)",
                         (job_row["id"], to_addr, subject, body, mid, db.now_iso(), "test" if dry else "sent", "email"))
        db.execute("UPDATE jobs SET status='applied' WHERE id=?", (job_row["id"],))
        db.log(f"Applied by email: {job_row['title']} @ {job_row['company']} -> {to_addr}")
        return cur.lastrowid
    except Exception as e:
        db.execute("INSERT INTO applications(job_id,to_email,subject,body,sent_at,status,error,method) VALUES(?,?,?,?,?,?,?,?)",
                   (job_row["id"], to_addr, subject, body, db.now_iso(), "failed", str(e)[:500], "email"))
        db.log(f"Sending failed to {to_addr}: {e}", "error")
        raise


def _collect(profile, sources, social, within, force_posts=False):
    roles = [r for r in profile.get("roles", []) if r.strip()][:4] or ["Software Engineer"]
    loc = profile.get("location") or "Egypt"
    found = []
    plan = []
    if sources.get("linkedin"):
        plan += [("LinkedIn", lambda r=r: linkedin.search(r, loc, within_seconds=within)) for r in roles]
    if sources.get("wuzzuf"):
        plan += [("Wuzzuf", lambda r=r: wuzzuf.search(r, loc)) for r in roles]
    if profile.get("remote_ok", True):
        for key, fn in (("remotive", remote_apis.remotive), ("jobicy", remote_apis.jobicy),
                        ("remoteok", remote_apis.remoteok), ("arbeitnow", remote_apis.arbeitnow)):
            if sources.get(key):
                plan += [(key.title(), lambda r=r, fn=fn: fn(r)) for r in roles[:2]]
    for name, fn in plan:
        src = name.lower()
        if _cooling(src):
            continue
        state["phase"] = f"Searching {name}"
        try:
            res = fn()
            found += res
            db.log(f"{name}: {len(res)} results")
        except Exception as e:
            if _is_429(e):
                _cool(src)
            else:
                db.log(f"{name} search failed: {e}", "warn")
        time.sleep(2.5 if src == "linkedin" else 1.0)
    if (social.get("linkedin_posts") or social.get("facebook_posts")) and (force_posts or social_due(social)):
        cur = db.get_setting("social")
        today = datetime.now().astimezone().date()
        n_today = sum(1 for r in cur.get("last_runs") or [] if _local_date(r) == today)
        post_roles = roles[2:4] if (n_today % 2 == 1 and len(roles) > 2) else roles[:2]  # 2nd read of the day uses the other titles
        cur["last_runs"] = (cur.get("last_runs") or [])[-10:] + [db.now_iso()]
        db.set_setting("social", cur)
        state["phase"] = "Reading hiring posts"
        try:
            from .sources import social as soc
            if soc.available():
                posts = soc.collect(post_roles, social.get("groups", []), social.get("linkedin_posts"),
                                    social.get("facebook_posts"), social.get("show_browser"))
                found += posts
                db.log(f"Posts: {len(posts)} hiring posts")
            else:
                db.log("Post reading needs the browser component (run install.bat again)", "warn")
        except Exception as e:
            db.log(f"Post reading failed: {e}", "warn")
    return found


def _local_date(iso):
    try:
        return datetime.fromisoformat(iso).astimezone().date()
    except Exception:
        return None


def social_due(social, now=None):
    """Hiring posts are read at most `runs_per_day` times a day (default 2), only in daytime,
    and at least 5 hours apart - so it looks like a person checking twice a day."""
    now = now or datetime.now().astimezone()
    if not (int(social.get("start_hour", 10)) <= now.hour < int(social.get("end_hour", 22))):
        return False
    runs = []
    for r in social.get("last_runs") or []:
        try:
            runs.append(datetime.fromisoformat(r).astimezone(now.tzinfo))
        except Exception:
            pass
    today = [r for r in runs if r.date() == now.date()]
    if len(today) >= int(social.get("runs_per_day", 2)):
        return False
    if runs and (now - max(runs)) < timedelta(hours=5):
        return False
    return True


def run_cycle(manual=False, force_posts=False):
    if not _run_lock.acquire(blocking=False):
        return {"skipped": "already running"}
    run_id = db.execute("INSERT INTO runs(started_at) VALUES(?)", (db.now_iso(),)).lastrowid
    stats = {"found": 0, "new": 0, "matched": 0, "sent": 0, "replies": 0}
    state["running"] = True
    err = None
    try:
        profile = db.get_setting("profile")
        auto = db.get_setting("automation")
        sources = db.get_setting("sources")
        social = db.get_setting("social")
        prev = db.one("SELECT started_at FROM runs WHERE finished_at IS NOT NULL AND error IS NULL ORDER BY id DESC LIMIT 1")
        within = 86400 if not prev else max(3 * 3600, int(auto.get("interval_min", 30)) * 60 * 4)

        found = _collect(profile, sources, social, within, force_posts)
        stats["found"] = len(found)
        new = save_jobs(found)
        stats["new"] = len(new)

        # descriptions for new LinkedIn / Wuzzuf jobs (needed for emails + scoring)
        budget = {"linkedin": 12, "wuzzuf": 15}
        for j in new:
            if j["description"] or j["source"] not in budget or budget[j["source"]] <= 0 or _cooling(j["source"]):
                continue
            from .matcher import role_hit
            if role_hit(j["title"], profile.get("roles", [])) == 0 and "develop" not in j["title"].lower() and "engineer" not in j["title"].lower():
                continue
            budget[j["source"]] -= 1
            state["phase"] = f"Reading job details ({j['source']})"
            try:
                mod = linkedin if j["source"] == "linkedin" else wuzzuf
                desc = mod.fetch_description(j)
                j["description"] = desc
                j["emails"] = _emails_for(j)
                matcher.annotate(j)
                db.execute("UPDATE jobs SET description=?, emails=?, details_fetched=1, work_mode=?, place=?, place_scope=? WHERE id=?",
                           (desc, json.dumps(j["emails"]), j["work_mode"], j["place"], j["place_scope"], j["id"]))
            except Exception as e:
                if _is_429(e):
                    _cool(j["source"], 45)
                else:
                    db.log(f"Details failed for {j['url']}: {e}", "warn")
            time.sleep(4 if j["source"] == "linkedin" else 1.5)

        # score + decide
        state["phase"] = "Matching jobs to your CV"
        min_score = int(auto.get("min_score", 60))
        fresh_alerts = []
        for j in new:
            sc, reason = matcher.score(j)
            if sc >= min_score:
                status = "ready" if j["emails"] else "apply_manually"
                stats["matched"] += 1
            else:
                status = "skipped"
            j["score"] = sc
            db.execute("UPDATE jobs SET score=?, score_reason=?, status=? WHERE id=?", (sc, reason, status, j["id"]))
            j["status"] = status
            if status == "apply_manually":
                fresh_alerts.append(j)

        # auto-apply
        gmail_ok = bool(mailer.creds()[0] and mailer.creds()[1])
        cv_ok = bool(db.cv_file())
        if auto.get("mode") == "auto" and gmail_ok and cv_ok:
            limit = int(auto.get("daily_limit", 15))
            ready = db.query("SELECT * FROM jobs WHERE status='ready' ORDER BY score DESC")
            for j in ready:
                if sent_today() >= limit:
                    db.log(f"Daily limit of {limit} emails reached - the rest wait for tomorrow")
                    break
                emails = json.loads(j["emails"] or "[]")
                addr = next((e for e in emails if not recently_emailed(e)), None)
                if not addr:
                    db.execute("UPDATE jobs SET status='duplicate' WHERE id=?", (j["id"],))
                    continue
                j["emails"] = emails
                safe, why = matcher.safe_to_send(j)
                if not safe:
                    db.execute("UPDATE jobs SET status='skipped', score=MIN(COALESCE(score,0),40), score_reason=? WHERE id=?",
                               (why, j["id"]))
                    db.log(f"Not sent (final check): {j['title']} @ {j['company']} - {why}")
                    continue
                state["phase"] = f"Applying to {j['company'] or j['title']}"
                try:
                    apply_by_email(j, addr)
                    stats["sent"] += 1
                except Exception:
                    pass
                time.sleep(4)
        elif auto.get("mode") == "auto" and (not gmail_ok or not cv_ok):
            db.log("Auto-apply is waiting: connect Gmail and upload your CV in Settings", "warn")

        # notifications
        if stats["sent"]:
            notifier.notify("JobHunter", f"Sent {stats['sent']} application(s) by email")
        if fresh_alerts:
            top = sorted(fresh_alerts, key=lambda x: -x["score"])
            if len(top) == 1:
                notifier.notify(f"New job: {top[0]['title']}", f"{top[0]['company']} - apply now before it fills", top[0]["url"])
            else:
                notifier.notify(f"{len(top)} new matching jobs", ", ".join(f"{x['title']} @ {x['company']}" for x in top[:3]))
        ready_left = db.one("SELECT COUNT(*) n FROM jobs WHERE status='ready'")["n"]
        if auto.get("mode") == "review" and ready_left:
            notifier.notify("JobHunter", f"{ready_left} application(s) are ready for your review")

        stats["replies"] = check_replies_now()
    except Exception as e:
        err = str(e)
        db.log("Cycle error: " + traceback.format_exc(), "error")
    finally:
        db.execute("UPDATE runs SET finished_at=?, found=?, new=?, matched=?, sent=?, replies=?, error=? WHERE id=?",
                   (db.now_iso(), stats["found"], stats["new"], stats["matched"], stats["sent"], stats["replies"], err, run_id))
        state["running"] = False
        state["phase"] = "idle"
        state["last_run"] = db.now_iso()
        _run_lock.release()
    db.log(f"Cycle done: {stats}")
    return stats


def check_replies_now():
    try:
        before = db.one("SELECT COUNT(*) n FROM replies")["n"]
        n = mailer.check_replies()
        state["last_reply_check"] = db.now_iso()
        if n:
            rows = db.query("SELECT * FROM replies ORDER BY id DESC LIMIT ?", (n,))
            for r in rows:
                label = {"interview": "Interview invite", "rejection": "Reply", "bounce": "Email bounced"}.get(r["category"], "New reply")
                notifier.notify(f"{label} from {r['from_name'] or r['from_addr']}", r["subject"])
        return n
    except Exception as e:
        db.log(f"Reply check failed: {e}", "warn")
        return 0


def wake():
    _wake.set()


def _parse_ts(ts):
    try:
        dt = datetime.fromisoformat(ts)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return None


def _resume_last_cycle():
    """Compute last_cycle so the first auto run resumes the saved schedule.

    remaining = MAX(finished_at) + interval - now.
    - remaining > 0: return MAX(finished_at) so the loop waits exactly the remainder.
    - remaining <= 0 (due passed while offline): return now + RESUME_MIN_DELAY - interval
      so the first run fires after a short stabilization delay, not a full interval.
    - no rows / unparsable: return 0.0 (first boot, historic behavior: run soon).
    - future MAX (bad clock / bad row): ignore safely (return 0.0) instead of
      waiting hours. Interrupted rows (finished_at stamped at boot by
      mark_interrupted_runs) are excluded, otherwise MAX would be ~now and every
      reboot would look like a full interval (the 55 -> 60 min bug).
    Manual Search now (wake event / /api/run-now) stays immediate.
    """
    try:
        auto = db.get_setting("automation")
        interval = max(10, int(auto.get("interval_min", 30))) * 60
    except Exception:
        interval = 30 * 60
    try:
        row = db.one("SELECT MAX(finished_at) m FROM runs WHERE finished_at IS NOT NULL AND COALESCE(error,'') != 'interrupted'")
        last_iso = (row or {}).get("m")
    except Exception:
        return 0.0
    if not last_iso:
        return 0.0  # first ever boot: keep historic behavior (run soon)
    ts = _parse_ts(last_iso)
    if ts is None:
        return 0.0
    now = time.time()
    if ts > now + 60:
        # future timestamp saved by mistake (bad clock): ignore safely
        return 0.0
    if ts + interval <= now + 5:
        # overdue (or due right now): don't hammer just after boot, wait a bit
        return now + RESUME_MIN_DELAY - interval
    return ts


def loop():
    """Background scheduler. Survives sleep/hibernate: it compares wall-clock time each tick."""
    last_cycle = _resume_last_cycle()
    last_replies = time.time()
    time.sleep(5)
    while True:
        try:
            auto = db.get_setting("automation")
            interval = max(10, int(auto.get("interval_min", 30))) * 60
            state["online"] = online()
            now = time.time()
            state["paused"] = not auto.get("enabled", True)
            if auto.get("enabled", True) and state["online"]:
                if now - last_cycle >= interval or _wake.is_set():
                    _wake.clear()
                    last_cycle = now
                    run_cycle()
                    last_replies = time.time()
                elif now - last_replies >= 600:
                    last_replies = now
                    check_replies_now()
            nxt = last_cycle + interval
            state["next_run"] = datetime.fromtimestamp(nxt, timezone.utc).isoformat(timespec="seconds") if last_cycle else None
        except Exception as e:
            db.log(f"Scheduler error: {e}", "error")
        _wake.wait(20)


def revalidate_ready():
    """Startup check: tags every job (remote / on-site, place) and re-checks every job that hasn't been
    applied to with the current rules, so reasons and statuses are always up to date."""
    profile = db.get_setting("profile")
    cv_text = db.get_setting("cv").get("text", "")
    min_score = int(db.get_setting("automation").get("min_score", 60))
    changed = 0
    for j in db.query("SELECT * FROM jobs"):
        matcher.annotate(j)
        updates = {"work_mode": j["work_mode"], "place": j["place"], "place_scope": j["place_scope"]}
        if j["status"] in ("ready", "apply_manually", "skipped", "new"):
            emails = _emails_for(j)
            sc, reason = matcher.rule_score(j, profile, cv_text)
            ai_reason = j["score_reason"] and not str(j["score_reason"]).startswith(("You have", "Title", "Skills in common", "Generic", "Not a", "Contains"))
            yrs = re.findall(r"(\d{1,2})\s*\+?\s*(?:-\s*\d+\s*)?(?:years|yrs)", str(j["score_reason"] or "").lower())
            max_y = int(profile.get("max_years", 5) or 5)
            if ai_reason and yrs and max(int(y) for y in yrs) <= max_y and "senior" not in str(j["score_reason"]).lower():
                ai_reason = False  # skipped only for experience the user now accepts: use the rules again
            if ai_reason and j["score"] is not None and (sc > 25 and not reason.endswith("junior profile")
                                                          and not reason.startswith(("Senior role", "Remote, but", "On-site in"))):
                sc, reason = j["score"], j["score_reason"]  # keep the AI's judgement unless a hard rule applies
            status = "skipped" if sc < min_score else ("ready" if emails else "apply_manually")
            updates.update({"emails": json.dumps(emails), "score": sc, "score_reason": reason, "status": status})
            if status != j["status"]:
                changed += 1
        if j["status"] == "applied":
            safe, why = matcher.safe_to_send(j) if (j.get("description") or "").strip() else (True, "")
            if not safe and not str(j["score_reason"] or "").startswith("Sent before the fix"):
                updates.update({"score": min(j["score"] or 0, 25), "score_reason": f"Sent before the fix - this was not a fit: {why}"})
        sets = ", ".join(f"{k}=?" for k in updates)
        db.execute(f"UPDATE jobs SET {sets} WHERE id=?", (*updates.values(), j["id"]))
    if changed:
        db.log(f"Re-checked jobs with the new rules: {changed} changed status")


def start():
    try:
        db.mark_interrupted_runs()
    except Exception as e:
        db.log(f"Interrupted-run cleanup failed: {e}", "warn")
    try:
        # Hydrate in-memory last_run from persisted history so /api/status
        # shows "preparing" (not "first search") right after a restart.
        if not state.get("last_run"):
            state["last_run"] = persisted_last_run()
    except Exception as e:
        db.log(f"Last-run restore failed: {e}", "warn")
    try:
        revalidate_ready()
    except Exception as e:
        db.log(f"Re-check failed: {e}", "warn")
    t = threading.Thread(target=loop, daemon=True, name="jobhunter-loop")
    t.start()
    return t
