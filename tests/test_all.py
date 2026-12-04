import email
import json
import os
import socket
import sys
import tempfile
import time

TMP = tempfile.mkdtemp(prefix="jh-test-")
os.environ["JOBHUNTER_DATA"] = TMP
# Never touch the real Windows Credential Manager: test secrets go to a file in TMP
os.environ["PYTHON_KEYRING_BACKEND"] = "keyring.backends.fail.Keyring"
os.environ["JOBHUNTER_MAIL_SSL"] = "0"
os.environ["JOBHUNTER_SMTP_HOST"] = "127.0.0.1"


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


SMTP_PORT = free_port()
os.environ["JOBHUNTER_SMTP_PORT"] = str(SMTP_PORT)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from aiosmtpd.controller import Controller  # noqa: E402
from aiosmtpd.smtp import AuthResult, LoginPassword  # noqa: E402

from jobhunter import db, engine, mailer, matcher  # noqa: E402
from jobhunter.secrets_store import set_secret  # noqa: E402
from jobhunter.sources import linkedin, social, wuzzuf, remote_apis  # noqa: E402
from jobhunter.textutil import extract_emails, find_skills  # noqa: E402

LI_SEARCH = """
<li><div class="base-card relative w-full base-card--link base-search-card job-search-card" data-entity-urn="urn:li:jobPosting:4012345678">
 <a class="base-card__full-link absolute" href="https://eg.linkedin.com/jobs/view/frontend-developer-at-acme-4012345678?position=1&amp;refId=x"><span class="sr-only">Frontend Developer</span></a>
 <div class="base-search-card__info"><h3 class="base-search-card__title">Frontend Developer (React)</h3>
 <h4 class="base-search-card__subtitle"><a class="hidden-nested-link" href="#">Acme Labs</a></h4>
 <div class="base-search-card__metadata"><span class="job-search-card__location">Cairo, Cairo, Egypt</span>
 <time class="job-search-card__listdate--new" datetime="2026-11-27">1 hour ago</time></div></div></div></li>
<li><div class="base-card job-search-card" data-entity-urn="urn:li:jobPosting:4099999999">
 <a class="base-card__full-link" href="https://eg.linkedin.com/jobs/view/sales-4099999999"></a>
 <h3 class="base-search-card__title">Sales Representative</h3><h4 class="base-search-card__subtitle">Shop Co</h4>
 <span class="job-search-card__location">Giza, Egypt</span><time datetime="2026-11-26"></time></div></li>
"""
LI_DETAIL = """<section class="description"><div class="show-more-less-html__markup">
<p>We are hiring a Frontend Developer with <strong>React</strong>, TypeScript and Next.js.</p>
<ul><li>2+ years experience</li><li>Tailwind CSS</li></ul><p>Send your CV to careers@acmelabs.io</p></div></section>"""
WUZZUF_SEARCH = """<div class="css-1gatmva"><div class="css-pkv5jc"><div class="css-laomuu">
<h2 class="css-m604qf"><a class="css-o171kl" href="/jobs/p/abc123-Backend-Developer-Nile-Soft-Cairo-Egypt">Backend Developer</a></h2>
<div class="css-d7j1kk"><a href="/jobs/careers/Nile-Soft-12345" class="css-17s97q8">Nile Soft -</a><span class="css-5wys0k">Nasr City, Cairo, Egypt </span></div>
<div class="css-4c4ojb">2 days ago</div></div></div></div>"""


# ---------- unit ----------
def test_linkedin_parse():
    jobs = linkedin.parse_search(LI_SEARCH)
    assert len(jobs) == 2
    j = jobs[0]
    assert j["uid"] == "linkedin:4012345678"
    assert j["title"] == "Frontend Developer (React)"
    assert j["company"] == "Acme Labs"
    assert j["location"] == "Cairo, Cairo, Egypt"
    assert j["url"] == "https://eg.linkedin.com/jobs/view/frontend-developer-at-acme-4012345678"
    desc = linkedin.parse_detail(LI_DETAIL)
    assert "careers@acmelabs.io" in desc and "TypeScript" in desc


def test_wuzzuf_parse():
    jobs = wuzzuf.parse_search(WUZZUF_SEARCH)
    assert len(jobs) == 1
    j = jobs[0]
    assert j["title"] == "Backend Developer" and j["company"] == "Nile Soft"
    assert j["location"] == "Nasr City, Cairo, Egypt" and j["posted_at"] == "2 days ago"
    assert j["url"].startswith("https://wuzzuf.net/jobs/p/abc123")


def test_emails():
    t = "Send CV: HR@Company.com or jobs [at] startup [dot] io. logo@2x.png noreply@x.com hr@example.com"
    e = extract_emails(t)
    assert e[0] == "hr@company.com" and "jobs@startup.io" in e
    assert not any("png" in x or "noreply" in x or "example.com" in x for x in e)


def test_rule_score():
    prof = {"roles": ["Frontend Developer"], "seniority": "junior", "exclude": "", "keywords": ""}
    cv = "React TypeScript Next.js Tailwind HTML CSS Git"
    good = {"title": "Frontend Developer (React)", "description": LI_DETAIL}
    bad = {"title": "Sales Representative", "description": ""}
    senior = {"title": "Senior Frontend Engineer", "description": "React"}
    gs, _ = matcher.rule_score(good, prof, cv)
    assert gs >= 75, gs
    assert matcher.rule_score(bad, prof, cv)[0] < 20
    assert matcher.rule_score(senior, prof, cv)[0] < gs


def test_hiring_posts():
    roles = ["Frontend Developer"]
    assert social.is_hiring_post("We're hiring a Front-End developer (React). Send your CV to hr@x.co", roles)
    assert social.is_hiring_post("مطلوب فرونت اند ديفلوبر خبرة سنتين ابعت السي في على hr@x.co", roles)
    assert not social.is_hiring_post("Happy to share my new React project!", roles)
    j = social.post_to_job("facebook", "مطلوب Frontend Developer\nابعت CV على jobs@nile.dev", "https://fb.com/p/1", "Nile")
    assert j["emails"] == ["jobs@nile.dev"] and "Frontend" in j["title"]


def test_remote_filter():
    assert remote_apis._matches("Senior Frontend Engineer", "Frontend Developer")
    assert not remote_apis._matches("Data Analyst", "Frontend Developer")


# ---------- integration ----------
class Store:
    msgs = []


class Handler:
    async def handle_DATA(self, server, session, envelope):
        Store.msgs.append((envelope.rcpt_tos, envelope.content))
        return "250 OK"


def authenticator(server, session, envelope, mechanism, auth_data):
    ok = isinstance(auth_data, LoginPassword) and auth_data.password == b"abcdabcdabcdabcd"
    return AuthResult(success=ok)


@pytest.fixture(scope="module")
def smtp():
    c = Controller(Handler(), hostname="127.0.0.1", port=SMTP_PORT, authenticator=authenticator,
                   auth_require_tls=False, auth_required=True)
    c.start()
    yield c
    c.stop()


class FakeIMAP:
    inbox = []

    def __init__(self, *a): pass
    def login(self, u, p):
        if p != "abcdabcdabcdabcd":
            raise Exception("bad creds")
    def select(self, *a, **k): return ("OK", [b"1"])
    def search(self, *a): return ("OK", [" ".join(str(i + 1) for i in range(len(self.inbox))).encode()])
    def fetch(self, i, what):
        raw = self.inbox[int(i) - 1]
        if "HEADER.FIELDS" in what:
            return ("OK", [(b"h", raw.split(b"\r\n\r\n")[0] + b"\r\n\r\n")])
        return ("OK", [(b"b", raw)])
    def logout(self): pass


def setup_profile(tmp_cv):
    db.set_setting("profile", {"full_name": "Loda Test", "headline": "Frontend developer", "phone": "01000000000",
                               "links": "github.com/loda", "roles": ["Frontend Developer"], "location": "Egypt",
                               "seniority": "any", "remote_ok": False, "keywords": "", "exclude": "", "prompt": ""})
    db.set_setting("cv", {"filename": "cv.pdf", "path": tmp_cv, "text": "React TypeScript Next.js Tailwind CSS HTML", "uploaded_at": db.now_iso()})
    db.set_setting("gmail", {"address": "loda@gmail.com", "connected": True})
    set_secret("gmail_app_password", "abcdabcdabcdabcd")
    db.set_setting("sources", {"linkedin": True, "wuzzuf": True, "remotive": False, "jobicy": False, "remoteok": False, "arbeitnow": False})
    db.set_setting("automation", {"enabled": True, "interval_min": 30, "mode": "auto", "min_score": 60, "daily_limit": 15, "dry_run": False, "notify": True})


def test_full_cycle(smtp, monkeypatch):
    cv = os.path.join(TMP, "cv.pdf")
    open(cv, "wb").write(b"%PDF-1.4 fake cv")
    setup_profile(cv)
    monkeypatch.setattr(linkedin, "search", lambda q, l, within_seconds=0: linkedin.parse_search(LI_SEARCH))
    monkeypatch.setattr(linkedin, "fetch_description", lambda j: linkedin.parse_detail(LI_DETAIL))
    monkeypatch.setattr(wuzzuf, "search", lambda q, l="": wuzzuf.parse_search(WUZZUF_SEARCH))
    monkeypatch.setattr(wuzzuf, "fetch_description", lambda j: "Backend Developer Node.js")
    monkeypatch.setattr(engine.time, "sleep", lambda s: None)
    monkeypatch.setattr(mailer, "_imap", lambda: FakeIMAP())

    stats = engine.run_cycle()
    assert stats["new"] == 3, stats
    assert stats["sent"] == 1, stats
    # email really went out through SMTP with the CV attached
    assert len(Store.msgs) == 1
    rcpt, content = Store.msgs[0]
    assert rcpt == ["careers@acmelabs.io"]
    m = email.message_from_bytes(content)
    assert "Frontend Developer" in m["Subject"]
    parts = [p.get_filename() for p in m.walk() if p.get_filename()]
    assert parts == ["cv.pdf"]
    body = next(p for p in m.walk() if p.get_content_type() == "text/plain").get_payload(decode=True).decode()
    assert "Acme Labs" in body and "Loda Test" in body and "React" in body

    jobs = {j["uid"]: j for j in db.query("SELECT * FROM jobs")}
    assert jobs["linkedin:4012345678"]["status"] == "applied"
    assert jobs["linkedin:4099999999"]["status"] == "skipped"

    # second cycle: same jobs -> nothing new, no duplicate email
    stats2 = engine.run_cycle()
    assert stats2["new"] == 0 and stats2["sent"] == 0 and len(Store.msgs) == 1

    # a reply arrives in Gmail
    app = db.one("SELECT * FROM applications")
    reply = (f"From: Sara HR <careers@acmelabs.io>\r\nTo: loda@gmail.com\r\nSubject: Re: {m['Subject']}\r\n"
             f"Date: Fri, 27 Nov 2026 10:00:00 +0200\r\nMessage-ID: <r1@acmelabs.io>\r\nIn-Reply-To: {app['message_id']}\r\n"
             "Content-Type: text/plain; charset=utf-8\r\n\r\nHi Loda, we'd like to schedule an interview with you on Sunday.\r\n\r\n> old text").encode()
    unrelated = (b"From: news@shop.com\r\nSubject: Sale\r\nDate: Fri, 27 Nov 2026 10:00:00 +0200\r\nMessage-ID: <n1@shop.com>\r\n\r\nBuy")
    FakeIMAP.inbox = [unrelated, reply]
    assert engine.check_replies_now() == 1
    r = db.one("SELECT * FROM replies")
    assert r["category"] == "interview" and r["from_addr"] == "careers@acmelabs.io"
    assert "schedule an interview" in r["snippet"] and "old text" not in r["snippet"]
    assert db.one("SELECT status FROM applications WHERE id=?", (app["id"],))["status"] == "replied"
    assert engine.check_replies_now() == 0  # no duplicates


def test_daily_limit_and_review_mode(smtp, monkeypatch):
    monkeypatch.setattr(engine.time, "sleep", lambda s: None)
    a = db.get_setting("automation"); a["daily_limit"] = 1; db.set_setting("automation", a)
    j = {"uid": "pasted:limit1", "source": "pasted", "title": "Frontend Developer", "company": "X", "location": "",
         "url": "", "description": "React TypeScript. Email hr@xco.dev", "posted_at": "", "emails": ["hr@xco.dev"]}
    monkeypatch.setattr(engine, "_collect", lambda *a: [j])
    before = len(Store.msgs)
    s = engine.run_cycle()
    assert s["sent"] == 0 and len(Store.msgs) == before  # already sent 1 today
    assert db.one("SELECT status FROM jobs WHERE uid='pasted:limit1'")["status"] == "ready"


def test_api(smtp, monkeypatch):
    from fastapi.testclient import TestClient
    from jobhunter.server import app
    c = TestClient(app)
    assert c.get("/").status_code == 200
    st = c.get("/api/status").json()
    assert st["setup"]["gmail"] and st["counts"]["applied"] >= 1 and st["counts"]["replied"] == 1
    s = c.put("/api/settings", json={"automation": {"interval_min": 5}}).json()
    assert s["automation"]["interval_min"] == 10  # clamped
    # CV upload (docx)
    import docx
    d = docx.Document(); d.add_paragraph("LODA AHMED"); d.add_paragraph("Frontend Developer. React, TypeScript, Next.js, Supabase, Tailwind. Phone 01012345678")
    p = os.path.join(TMP, "my-cv.docx"); d.save(p)
    r = c.post("/api/cv", files={"file": ("my-cv.docx", open(p, "rb"), "application/octet-stream")})
    assert r.status_code == 200, r.text
    assert "supabase" in r.json()["cv"]["skills"]
    # paste a post, draft and send it
    r = c.post("/api/jobs/paste", json={"text": "We're hiring a Frontend Developer (React, Next.js) in Cairo. Send your CV to jobs@pyramid.dev", "url": ""})
    assert r.status_code == 200, r.text
    jid = r.json()["id"]
    assert r.json()["emails"] == ["jobs@pyramid.dev"]
    dr = c.post(f"/api/jobs/{jid}/draft").json()
    assert dr["to"] == "jobs@pyramid.dev" and dr["subject"]
    before = len(Store.msgs)
    r = c.post(f"/api/jobs/{jid}/send", json=dr)
    assert r.status_code == 200, r.text
    assert len(Store.msgs) == before + 1
    _, content = Store.msgs[-1]
    att = [p.get_filename() for p in email.message_from_bytes(content).walk() if p.get_filename()]
    assert att == ["my-cv.docx"]
    assert c.post("/api/jobs/paste", json={"text": "We're hiring a Frontend Developer (React, Next.js) in Cairo. Send your CV to jobs@pyramid.dev"}).status_code == 400
    assert len(c.get("/api/applications").json()) >= 2
    assert len(c.get("/api/replies").json()) == 1
    assert len(c.get("/api/activity").json()) == 14
    # wrong Gmail password is rejected with a clear message
    monkeypatch.setattr(mailer, "_imap", lambda: FakeIMAP())
    r = c.post("/api/gmail/connect", json={"address": "loda@gmail.com", "app_password": "wrongwrongwrong1"})
    assert r.status_code == 400
    r = c.post("/api/gmail/connect", json={"address": "loda@gmail.com", "app_password": "abcd abcd abcd abcd"})
    assert r.status_code == 200, r.text


def test_gemini_autodetect_and_redaction(monkeypatch):
    from jobhunter import ai
    import httpx
    KEY = "AQ.secretKEY123"
    db.set_setting("ai", {"provider": "gemini", "model": ""})
    set_secret("ai_key", KEY)
    ai._discovered.clear()

    class R:
        def __init__(self, code, data): self.status_code, self._d, self.text = code, data, json.dumps(data)
        def json(self): return self._d
        def raise_for_status(self):
            if self.status_code >= 400: raise httpx.HTTPStatusError(f"err {self.status_code} key={KEY}", request=None, response=None)
    seen = []
    def fake_get(url, params=None, headers=None, timeout=None):
        assert headers["x-goog-api-key"] == KEY and "key=" not in url
        return R(200, {"models": [
            {"name": "models/gemini-3.8-flash-tts", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.9-flash-preview", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-3.8-flash", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]}]})
    def fake_post(url, headers=None, json=None, timeout=None, params=None):
        seen.append(url.split("/models/")[1].split(":")[0])
        assert "key=" not in url
        if "3.8-flash" in url and "tts" not in url:
            return R(404, {"error": {"message": "not found"}})
        return R(200, {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]})
    monkeypatch.setattr(httpx, "get", fake_get)
    monkeypatch.setattr(httpx, "post", fake_post)
    assert ai.complete('{"ok":true}') == {"ok": True}
    assert seen == ["gemini-3.5-flash-lite"], seen  # stable lite model first, tts/preview skipped
    ai._discovered[KEY] = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
    seen.clear()
    assert ai.complete('{"ok":true}') == {"ok": True}
    assert seen == ["gemini-3.8-flash", "gemini-3.5-flash-lite"], seen  # falls back on 404
    # errors never contain the key
    def boom(*a, **k): return R(403, {"error": {"message": f"API key {KEY} invalid"}})
    monkeypatch.setattr(httpx, "post", boom)
    ai._discovered.clear()
    with pytest.raises(RuntimeError) as ei:
        ai.complete("x")
    assert KEY not in str(ei.value)
    db.set_setting("ai", {"provider": "none", "model": ""})


def test_application_email_filter():
    from jobhunter.textutil import application_emails
    desc = ("ClickUp is hiring. Questions about benefits? Email askpeople@clickup.com. "
            "For support contact support@clickup.com. Our ops team: operations@scale.location. "
            "Privacy: privacy@acme.com")
    assert application_emails(desc) == []
    assert application_emails("Interested? Send your CV to hr.recruit@nile.io") == ["hr.recruit@nile.io"]
    assert application_emails("Please send your resume to m.ali@startup.com with subject Frontend") == ["m.ali@startup.com"]
    assert application_emails("ابعت السي في على ahmed@company.eg") == ["ahmed@company.eg"]
    assert application_emails("Team lead: omar@company.com loves pizza") == []  # no apply context
    assert application_emails("omar@company.com", strict=False) == ["omar@company.com"]  # hiring posts
    assert application_emails("support@company.com", strict=False) == []


def test_remote_sources_never_autoemail_and_seniority_caps():
    j = {"uid": "remotive:xyz", "source": "remotive", "title": "Frontend Engineer", "company": "C", "location": "",
         "url": "", "description": "Send your CV to jobs@c.com", "posted_at": ""}
    new = engine.save_jobs([j])
    assert new and new[0]["emails"] == []
    prof = {"roles": ["Frontend Developer"], "seniority": "junior", "exclude": "", "keywords": "react, next.js"}
    cv = "React TypeScript Next.js Flutter Tailwind"
    for t in ["Principal Frontend Engineer", "Engineering Manager (Frontend)", "Staff Frontend Engineer"]:
        assert matcher.rule_score({"title": t, "description": "React Next.js TypeScript"}, prof, cv)[0] < 60, t
    assert matcher.rule_score({"title": "Senior Frontend Developer", "description": "React Next.js"}, prof, cv)[0] < 60


def test_revalidate_ready_clears_bad_emails():
    db.execute("INSERT INTO jobs(uid,source,title,company,description,emails,status,score) VALUES(?,?,?,?,?,?,?,?)",
               ("remotive:bad1", "remotive", "Principal Frontend Engineer", "ClickUp", "Email askpeople@clickup.com",
                json.dumps(["askpeople@clickup.com"]), "ready", 70))
    db.execute("INSERT INTO jobs(uid,source,title,company,description,emails,status,score) VALUES(?,?,?,?,?,?,?,?)",
               ("linkedin:ok1", "linkedin", "Frontend Developer (React)", "Good Co", "React Next.js TypeScript. Send your CV to hr@goodco.com",
                json.dumps(["hr@goodco.com"]), "ready", 80))
    engine.revalidate_ready()
    assert db.one("SELECT status, emails FROM jobs WHERE uid='remotive:bad1'")["status"] == "skipped"
    ok = db.one("SELECT status, emails FROM jobs WHERE uid='linkedin:ok1'")
    assert ok["status"] == "ready" and json.loads(ok["emails"]) == ["hr@goodco.com"]


def test_gemini_busy_falls_back(monkeypatch):
    from jobhunter import ai
    import httpx
    db.set_setting("ai", {"provider": "gemini", "model": ""})
    set_secret("ai_key", "k123456789")
    ai._discovered.clear()
    ai._discovered["k123456789"] = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
    monkeypatch.setattr("time.sleep", lambda s: None)
    calls = []
    class R:
        def __init__(self, code, data): self.status_code, self._d, self.text = code, data, ""
        def json(self): return self._d
    def fake_post(url, headers=None, json=None, timeout=None):
        calls.append(url)
        if "3.8-flash" in url:
            return R(503, {"error": {"message": "This model is currently experiencing high demand."}})
        return R(200, {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]})
    monkeypatch.setattr(httpx, "post", fake_post)
    assert ai.complete("x") == {"ok": True}
    assert sum("3.8-flash" in c for c in calls) == 2 and "lite" in calls[-1]
    db.set_setting("ai", {"provider": "none", "model": ""})


def test_gemini_timeout_falls_back(monkeypatch):
    from jobhunter import ai
    import httpx
    db.set_setting("ai", {"provider": "gemini", "model": ""})
    set_secret("ai_key", "k999999999")
    ai._discovered["k999999999"] = ["gemini-slow", "gemini-3.5-flash-lite"]
    class R:
        status_code = 200; text = ""
        def json(self): return {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]}
    def fake_post(url, headers=None, json=None, timeout=None):
        if "gemini-slow" in url:
            raise httpx.ReadTimeout("The read operation timed out")
        return R()
    monkeypatch.setattr(httpx, "post", fake_post)
    assert ai.complete("x") == {"ok": True} and ai.last_model == "gemini-3.5-flash-lite"
    db.set_setting("ai", {"provider": "none", "model": ""})


def test_revalidate_rescores_senior_manual_jobs():
    prof = db.get_setting("profile"); prof["seniority"] = "junior"; db.set_setting("profile", prof)
    db.execute("INSERT INTO jobs(uid,source,title,company,description,emails,status,score) VALUES(?,?,?,?,?,?,?,?)",
               ("linkedin:staff1", "linkedin", "Staff Software Engineer, Frontend & Full-stack", "Procore", "React", "[]", "apply_manually", 65))
    db.execute("INSERT INTO jobs(uid,source,title,company,description,emails,status,score) VALUES(?,?,?,?,?,?,?,?)",
               ("jobicy:sr1", "jobicy", "Senior Frontend Engineer, Foundations", "NetBox", "React TypeScript", "[]", "apply_manually", 65))
    engine.revalidate_ready()
    assert db.one("SELECT status FROM jobs WHERE uid='linkedin:staff1'")["status"] == "skipped"
    assert db.one("SELECT status FROM jobs WHERE uid='jobicy:sr1'")["status"] == "skipped"


def test_place_workmode_and_experience():
    from jobhunter.textutil import place, work_mode
    assert place({"source": "linkedin", "location": "Cairo, Cairo, Egypt"}) == ("Egypt (Cairo)", "egypt")
    assert work_mode({"source": "linkedin", "location": "Cairo, Egypt", "description": "Hybrid, 3 days in office"}) == "hybrid"
    assert place({"source": "jobicy", "location": "Remote, USA"}) == ("Remote, USA only", "remote_restricted")
    assert place({"source": "remotive", "location": "Remote, Worldwide"})[1] == "remote_open"
    assert place({"source": "linkedin", "location": "Riyadh, Saudi Arabia"}) == ("Saudi Arabia", "abroad")
    prof = {"roles": ["Frontend Developer"], "seniority": "junior", "location": "Egypt", "remote_ok": True, "exclude": "", "keywords": ""}
    sc, why = matcher.rule_score({"source": "jobicy", "title": "Frontend Engineer", "location": "Remote, USA", "description": "React"}, prof, "React")
    assert sc < 60 and "USA" in why
    sc, why = matcher.rule_score({"source": "jobicy", "title": "Frontend Engineer", "location": "Remote, Anywhere",
                                  "description": "Experience level: Senior\n\nReact Next.js"}, prof, "React Next.js")
    assert sc < 60 and "Senior" in why
    sc, why = matcher.rule_score({"source": "linkedin", "title": "Frontend Developer", "location": "Cairo, Egypt",
                                  "description": "We need 6+ years with React"}, prof, "React")
    assert sc < 60 and "6+ years" in why
    sc, why = matcher.rule_score({"source": "linkedin", "title": "Frontend Developer", "location": "Cairo, Egypt",
                                  "description": "3-5 years with React, Next.js and TypeScript"}, prof, "React Next.js TypeScript")
    assert sc >= 60, why
    sc, why = matcher.rule_score({"source": "linkedin", "title": "Frontend Developer", "location": "Cairo, Egypt",
                                  "description": "1-2 years React, Next.js, TypeScript, Angular"}, prof, "React Next.js TypeScript")
    assert sc >= 60 and "You have" in why and "Angular" in why


def test_final_check_blocks_clickup_manager_post(monkeypatch):
    prof = db.get_setting("profile"); prof.update({"seniority": "junior", "location": "Egypt", "remote_ok": True}); db.set_setting("profile", prof)
    desc = ("We're hiring a Frontend lead. React, TypeScript, Next.js. Send your CV to hr@acme-eg.com\\n"
            "Education & Experience: 7+ years of software engineering experience, with at least 1 year in a leadership role.")
    j = {"source": "linkedin", "title": "Frontend Developer", "company": "Acme", "location": "Cairo, Egypt", "description": desc}
    ok, why = matcher.safe_to_send(j)
    assert not ok and "7+ years" in why
    j2 = dict(j, description="React developer. 1-2 years. Seniority level: Director. Send CV to hr@acme-eg.com")
    assert not matcher.safe_to_send(j2)[0]
    j3 = dict(j, description="Junior React developer, 1-2 years, React Next.js TypeScript. Send your CV to hr@acme-eg.com")
    assert matcher.safe_to_send(j3) == (True, "")
    # engine refuses to send it even if it was marked ready
    monkeypatch.setattr(engine.time, "sleep", lambda s: None)
    monkeypatch.setattr(engine, "_collect", lambda *a: [])
    db.execute("INSERT INTO jobs(uid,source,title,company,location,description,emails,status,score) VALUES(?,?,?,?,?,?,?,?,?)",
               ("linkedin:mgr7", "linkedin", "Frontend Developer", "Acme", "Cairo, Egypt", desc, json.dumps(["hr@acme-eg.com"]), "ready", 90))
    a = db.get_setting("automation"); a.update({"daily_limit": 50, "mode": "auto", "dry_run": False}); db.set_setting("automation", a)
    engine.run_cycle()
    assert not any("hr@acme-eg.com" in rc for rc, _ in Store.msgs)
    r = db.one("SELECT status, score_reason FROM jobs WHERE uid='linkedin:mgr7'")
    assert r["status"] == "skipped" and "7+ years" in r["score_reason"]


def test_linkedin_criteria_are_read():
    html = LI_DETAIL + """<ul class="description__job-criteria-list"><li class="description__job-criteria-item">
    <h3 class="description__job-criteria-subheader">Seniority level</h3><span class="description__job-criteria-text">Mid-Senior level</span></li></ul>"""
    d = linkedin.parse_detail(html)
    assert d.startswith("Seniority level: Mid-Senior level")


def test_posts_only_twice_a_day():
    from datetime import datetime, timedelta, timezone
    tz = timezone(timedelta(hours=2))
    soc = {"runs_per_day": 2, "start_hour": 10, "end_hour": 22, "last_runs": []}
    assert engine.social_due(soc, datetime(2026, 11, 27, 11, 0, tzinfo=tz))
    assert not engine.social_due(soc, datetime(2026, 11, 27, 8, 0, tzinfo=tz))   # too early
    assert not engine.social_due(soc, datetime(2026, 11, 27, 23, 0, tzinfo=tz))  # too late
    soc["last_runs"] = [datetime(2026, 11, 27, 11, 0, tzinfo=tz).isoformat()]
    assert not engine.social_due(soc, datetime(2026, 11, 27, 13, 0, tzinfo=tz))  # < 5h since last
    assert engine.social_due(soc, datetime(2026, 11, 27, 17, 0, tzinfo=tz))
    soc["last_runs"].append(datetime(2026, 11, 27, 17, 0, tzinfo=tz).isoformat())
    assert not engine.social_due(soc, datetime(2026, 11, 27, 21, 59, tzinfo=tz))  # 2 already today
    assert engine.social_due(soc, datetime(2026, 11, 28, 10, 30, tzinfo=tz))     # next day


def test_security_check_turns_posts_off():
    class Page:
        url = "https://www.linkedin.com/checkpoint/challenge/xyz"
        def inner_text(self, sel): return "Let's do a quick security check"
    cur = db.get_setting("social"); cur["linkedin_posts"] = True; db.set_setting("social", cur)
    with pytest.raises(social.Stop):
        social._guard(Page(), "linkedin")
    s = db.get_setting("social")
    assert s["linkedin_posts"] is False and "security check" in s["stopped_reason"]
    class OK:
        url = "https://www.linkedin.com/search/results/content/?keywords=x"
        def inner_text(self, sel): return "Posts about hiring frontend"
    social._guard(OK(), "linkedin")  # no exception


def test_posts_rotate_titles(monkeypatch):
    from jobhunter.sources import social as soc
    seen = []
    monkeypatch.setattr(soc, "available", lambda: True)
    monkeypatch.setattr(soc, "collect", lambda roles, *a: seen.append(list(roles)) or [])
    monkeypatch.setattr(engine, "social_due", lambda s, now=None: True)
    prof = {"roles": ["Frontend Developer", "React Developer", "React Native Developer", "Flutter Developer"], "location": "Egypt", "remote_ok": False}
    srcs = {k: False for k in ("linkedin", "wuzzuf", "remotive", "jobicy", "remoteok", "arbeitnow")}
    cur = db.get_setting("social"); cur.update({"linkedin_posts": True, "last_runs": []}); db.set_setting("social", cur)
    engine._collect(prof, srcs, db.get_setting("social"), 3600)
    engine._collect(prof, srcs, db.get_setting("social"), 3600)
    assert seen == [["Frontend Developer", "React Developer"], ["React Native Developer", "Flutter Developer"]]


def test_missing_cv_never_sends_without_attachment(smtp):
    # app folder moved: saved absolute path is stale, but data/cv/<name> still exists -> self-heals
    os.makedirs(os.path.join(TMP, "cv"), exist_ok=True)
    local = os.path.join(TMP, "cv", "moved cv.pdf")
    open(local, "wb").write(b"%PDF-1.4 fake cv")
    db.set_setting("cv", {"filename": "moved cv.pdf", "path": r"Z:\old\place\data\cv\moved cv.pdf", "text": "React"})
    assert db.cv_file() == local
    assert db.get_setting("cv")["path"] == local

    # CV file really gone -> refuse to send instead of mailing "CV attached" with no attachment
    os.remove(local)
    assert db.cv_file() is None
    before = len(Store.msgs)
    job = {"id": None, "title": "Dev", "company": "X", "emails": ["hr@x.io"]}
    with pytest.raises(RuntimeError, match="CV file is missing"):
        engine.apply_by_email(job, "hr@x.io", "Application", "My CV is attached.")
    with pytest.raises(RuntimeError, match="Attachment not found"):
        mailer.send("hr@x.io", "s", "b", local)
    assert len(Store.msgs) == before
