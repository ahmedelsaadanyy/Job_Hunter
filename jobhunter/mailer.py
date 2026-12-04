"""Gmail via SMTP (send) and IMAP (read replies) using a Google App Password."""
import email
import imaplib
import mimetypes
import os
import re
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import make_msgid, parseaddr, parsedate_to_datetime

from . import ai, db
from .secrets_store import get_secret
from .textutil import find_skills, pretty_skills

SMTP_HOST = os.environ.get("JOBHUNTER_SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("JOBHUNTER_SMTP_PORT", "465"))
IMAP_HOST = os.environ.get("JOBHUNTER_IMAP_HOST", "imap.gmail.com")
IMAP_PORT = int(os.environ.get("JOBHUNTER_IMAP_PORT", "993"))
USE_SSL = os.environ.get("JOBHUNTER_MAIL_SSL", "1") == "1"


def creds():
    return db.get_setting("gmail").get("address", ""), get_secret("gmail_app_password")


def _smtp():
    if USE_SSL:
        return smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ssl.create_default_context(), timeout=30)
    return smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30)


def _imap():
    if USE_SSL:
        return imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
    return imaplib.IMAP4(IMAP_HOST, IMAP_PORT)


def test_connection(address, password):
    with _smtp() as s:
        s.login(address, password)
    m = _imap()
    try:
        m.login(address, password)
        m.select("INBOX", readonly=True)
    finally:
        try:
            m.logout()
        except Exception:
            pass
    return True


def render_template(j, profile, cv_text):
    tpl = db.get_setting("template")
    skills = find_skills(cv_text)
    jskills = find_skills(j.get("title", "") + " " + j.get("description", ""))
    pick = [s for s in skills if s in jskills][:3] or skills[:3] or ["modern web development"]
    vals = {
        "title": j.get("title") or "the open",
        "company": j.get("company") or "your",
        "name": profile.get("full_name") or "",
        "headline": profile.get("headline") or (profile.get("roles") or ["developer"])[0],
        "skills": pretty_skills(pick),
        "phone": profile.get("phone") or "",
        "links": profile.get("links") or "",
    }
    sub = tpl["subject"]
    body = tpl["body"]
    for k, v in vals.items():
        sub = sub.replace("{" + k + "}", v)
        body = body.replace("{" + k + "}", v)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    sub = re.sub(r"\s+-\s*$", "", sub).strip()
    return sub, body


def draft(j):
    profile = db.get_setting("profile")
    cv_text = db.get_setting("cv").get("text", "")
    if ai.enabled():
        try:
            return ai.write_email(j, profile, cv_text)
        except Exception as e:
            db.log(f"AI email writing failed, using template: {e}", "warn")
    return render_template(j, profile, cv_text)


def send(to_addr, subject, body, attach_path=None, dry_run=False):
    address, password = creds()
    if not address or not password:
        raise RuntimeError("Gmail is not connected")
    msg = EmailMessage()
    name = db.get_setting("profile").get("full_name") or ""
    msg["From"] = f"{name} <{address}>" if name else address
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain=address.split("@")[-1])
    msg.set_content(body)
    if attach_path and not os.path.isfile(attach_path):
        raise RuntimeError(f"Attachment not found: {attach_path}")
    if attach_path:
        ctype = mimetypes.guess_type(attach_path)[0] or "application/octet-stream"
        maintype, subtype = ctype.split("/", 1)
        with open(attach_path, "rb") as f:
            msg.add_attachment(f.read(), maintype=maintype, subtype=subtype,
                               filename=os.path.basename(attach_path))
    if dry_run:
        db.log(f"[test mode] Would send to {to_addr}: {subject}")
        return msg["Message-ID"]
    with _smtp() as s:
        s.login(address, password)
        s.send_message(msg)
    return msg["Message-ID"]


def _dec(v):
    try:
        return str(make_header(decode_header(v or "")))
    except Exception:
        return v or ""


def _body_text(m):
    if m.is_multipart():
        for part in m.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition", "")):
                try:
                    return part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "ignore")
                except Exception:
                    continue
        for part in m.walk():
            if part.get_content_type() == "text/html":
                from .textutil import strip_html
                return strip_html(part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "ignore"))
        return ""
    try:
        return m.get_payload(decode=True).decode(m.get_content_charset() or "utf-8", "ignore")
    except Exception:
        return str(m.get_payload())


def _clean_snippet(text):
    lines = []
    for line in (text or "").splitlines():
        if line.startswith(">") or re.match(r"^On .+ wrote:$", line.strip()):
            break
        lines.append(line)
    return re.sub(r"\s+", " ", " ".join(lines)).strip()[:600]


def classify(subject, snippet, from_addr):
    s = (subject + " " + snippet).lower()
    if "mailer-daemon" in from_addr.lower() or "delivery status" in s or "undeliverable" in s or "address not found" in s:
        return "bounce"
    if ai.enabled():
        try:
            return ai.classify_reply(subject, snippet)
        except Exception:
            pass
    if any(w in s for w in ["unfortunately", "regret", "not moving forward", "other candidates", "not selected", "position has been filled"]):
        return "rejection"
    if any(w in s for w in ["interview", "schedule", "availability", "call you", "meeting", "assessment", "task", "test"]):
        return "interview"
    if any(w in s for w in ["automatic reply", "auto-reply", "out of office", "we have received your", "thank you for applying"]):
        return "auto-reply"
    return "other"


def check_replies(days=21):
    address, password = creds()
    if not address or not password:
        return 0
    apps = db.query("SELECT id, to_email, message_id, subject FROM applications WHERE method='email' AND status!='failed'")
    if not apps:
        return 0
    by_mid = {a["message_id"].strip("<>"): a for a in apps if a["message_id"]}
    by_addr = {}
    for a in apps:
        by_addr.setdefault(a["to_email"].lower(), a)
    since = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
    new = 0
    m = _imap()
    try:
        m.login(address, password)
        m.select("INBOX", readonly=True)
        typ, data = m.search(None, f'(SINCE "{since}")')
        ids = (data[0] or b"").split()[-400:]
        for i in ids:
            typ, hd = m.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID IN-REPLY-TO REFERENCES)])")
            if not hd or not hd[0] or not isinstance(hd[0], tuple):
                continue
            h = email.message_from_bytes(hd[0][1])
            msg_id = (h.get("Message-ID") or "").strip()
            if not msg_id or db.one("SELECT id FROM replies WHERE msg_id=?", (msg_id,)):
                continue
            from_name, from_addr = parseaddr(_dec(h.get("From")))
            refs = re.findall(r"<([^>]+)>", (h.get("In-Reply-To") or "") + " " + (h.get("References") or ""))
            app = next((by_mid[r] for r in refs if r in by_mid), None)
            if not app:
                app = by_addr.get(from_addr.lower())
            if not app and "mailer-daemon" in from_addr.lower():
                # bounce: look for our message id inside the body
                typ, full = m.fetch(i, "(BODY.PEEK[])")
                raw = full[0][1].decode("utf-8", "ignore") if full and isinstance(full[0], tuple) else ""
                app = next((a for mid, a in by_mid.items() if mid in raw), None)
            if not app:
                continue
            typ, full = m.fetch(i, "(BODY.PEEK[])")
            fm = email.message_from_bytes(full[0][1]) if full and isinstance(full[0], tuple) else h
            subject = _dec(h.get("Subject"))
            snippet = _clean_snippet(_body_text(fm))
            try:
                rec = parsedate_to_datetime(h.get("Date")).astimezone(timezone.utc).isoformat(timespec="seconds")
            except Exception:
                rec = db.now_iso()
            cat = classify(subject, snippet, from_addr)
            db.execute("INSERT OR IGNORE INTO replies(application_id,from_addr,from_name,subject,snippet,received_at,msg_id,category) "
                       "VALUES(?,?,?,?,?,?,?,?)", (app["id"], from_addr, from_name, subject, snippet, rec, msg_id, cat))
            db.execute("UPDATE applications SET status=? WHERE id=?", ("bounced" if cat == "bounce" else "replied", app["id"]))
            new += 1
    finally:
        try:
            m.logout()
        except Exception:
            pass
    return new
