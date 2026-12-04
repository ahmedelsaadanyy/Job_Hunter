"""Reads hiring posts from LinkedIn and Facebook groups using a real browser window with
YOUR OWN login (you sign in yourself once; JobHunter never sees your password).
Runs slowly on purpose (few pages per cycle) to keep your account safe."""
import base64
import hashlib
import json
import os
import random
import re
import threading
import time
import unicodedata
from urllib.parse import quote, quote_plus

from .. import db
from ..textutil import application_emails, normalize
from .base import job

PROFILE_DIR = os.path.join(db.DATA_DIR, "browser-profile")
_lock = threading.Lock()
_login_thread = None
LOGIN_URLS = {"linkedin": "https://www.linkedin.com/login", "facebook": "https://www.facebook.com/login"}
AUTH_COOKIES = {"linkedin": "li_at", "facebook": "c_user"}

HIRING = ["hiring", "#hiring", "is hiring", "join us", "we are looking", "we're looking", "urgently", "urgent",
          "open role", "position", "send your", "dm me", "drop your cv", "apply now", "we are hiring", "we're hiring", "vacancy", "vacancies", "job opening", "open position",
          "join our team", "looking for", "send your cv", "send cv", "apply", "opportunity", "مطلوب",
          "فرصة عمل", "وظيفة", "توظيف", "ابعت", "ارسال السي في", "نبحث عن", "محتاجين"]
ARABIC_ROLES = {"frontend": ["فرونت", "فرونت اند", "واجهات"], "backend": ["باك اند", "باك إند", "باكند"],
                "fullstack": ["فول ستاك"], "flutter": ["فلاتر"], "software": ["مطور", "مبرمج", "مهندس برمجيات"],
                "web": ["مطور ويب", "ويب"]}


def available():
    try:
        import playwright  # noqa
        return True
    except Exception:
        return False


def _launch(p, headless, offscreen=False):
    os.makedirs(PROFILE_DIR, exist_ok=True)
    last = None
    args = ["--disable-blink-features=AutomationControlled"]
    if offscreen:
        args += ["--window-position=-32000,-32000", "--window-size=1280,900"]
    for channel in ("chrome", "msedge", None):
        try:
            kw = dict(user_data_dir=PROFILE_DIR, headless=headless, viewport={"width": 1280, "height": 900},
                      args=args)
            if channel:
                kw["channel"] = channel
            return p.chromium.launch_persistent_context(**kw)
        except Exception as e:
            last = e
    raise RuntimeError(f"Could not open a browser (Chrome/Edge): {last}")


def _cookies_status(ctx):
    names = {c["name"] for c in ctx.cookies()}
    return {site: (ck in names) for site, ck in AUTH_COOKIES.items()}


def login_in_progress():
    return _login_thread is not None and _login_thread.is_alive()


def start_login(site):
    """Opens a visible browser at the login page. User signs in, then closes the window."""
    global _login_thread
    if login_in_progress():
        return False

    def run():
        from playwright.sync_api import sync_playwright
        with _lock, sync_playwright() as p:
            ctx = _launch(p, headless=False)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(LOGIN_URLS[site])
            deadline = time.time() + 600
            while time.time() < deadline:
                try:
                    st = _cookies_status(ctx)
                    if st.get(site):
                        _save_status(st)
                        time.sleep(4)
                        break
                    if not ctx.pages:
                        break
                    time.sleep(2)
                except Exception:
                    break
            try:
                _save_status(_cookies_status(ctx))
            except Exception:
                pass
            try:
                ctx.close()
            except Exception:
                pass
        db.log(f"{site.title()} sign-in window closed")

    _login_thread = threading.Thread(target=run, daemon=True)
    _login_thread.start()
    return True


def _save_status(st):
    cur = db.get_setting("social")
    cur.update({f"{k}_connected": v for k, v in st.items()})
    db.set_setting("social", cur)


def disconnect(site):
    from playwright.sync_api import sync_playwright
    with _lock, sync_playwright() as p:
        ctx = _launch(p, headless=True)
        domain = "linkedin.com" if site == "linkedin" else "facebook.com"
        keep = [c for c in ctx.cookies() if domain not in c.get("domain", "")]
        ctx.clear_cookies()
        if keep:
            ctx.add_cookies(keep)
        _save_status(_cookies_status(ctx))
        ctx.close()


# ---------- extraction ----------
SEEKER = ["open to work", "#opentowork", "opentowork", "i'm open to", "i’m open to", "i am open to",
          "looking for a new opportunity", "looking for my next", "looking for new opportunities", "i'm currently looking",
          "i’m currently looking", "i am currently looking", "available immediately for", "i'm available", "actively looking",
          "open to new opportunities", "currently open to", "thrilled to share", "excited to share that i", "certified as",
          "recognizing professional", "محتاج فرصة", "بيدور على فرصة", "بيدوّر على فرصة", "ابحث عن فرصة", "أبحث عن فرصة",
          "بدور على شغل", "congratulations"]


def is_hiring_post(text, roles):
    t = normalize(unicodedata.normalize("NFKC", text or ""))
    head = t[:400]
    if any(w in head for w in SEEKER) or "#opentowork" in t:
        return False
    if not any(h in t for h in HIRING):
        return False
    from ..matcher import role_hit
    if role_hit(t[:600], roles) > 0:
        return True
    for role in roles:
        r = normalize(role)
        for key, words in ARABIC_ROLES.items():
            if key in r and any(w in text for w in words):
                return True
    return False


def post_to_job(site, text, link, author, profile=""):
    text = unicodedata.normalize("NFKC", text or "").replace("**", "").strip()
    link = link or profile
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    title = ""
    for l in lines[:8]:
        if re.search(r"(developer|engineer|frontend|backend|fullstack|front-end|back-end|مطلوب|مطور)", l, re.I) and len(l) < 120:
            title = re.sub(r"^[#\W_]+", "", l).strip(" *|")[:100]
            break
    title = title or (lines[0][:90] if lines else "Hiring post")
    sid = hashlib.sha1((text[:300] + "|" + (link or "")).encode()).hexdigest()[:16]
    return job(f"{site}_post", sid, title, author or ("LinkedIn post" if site == "linkedin" else "Facebook post"),
               "", link, text, emails=application_emails(text, strict=False))


JS_LINKEDIN = r"""
async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const out = [], seen = new Set();
  const add = (author, text, link, profile) => {
    text = (text || '').replace(/\n{3,}/g, '\n\n').trim();
    if (text.length < 60) return;
    const key = link || text.slice(0, 160);
    if (seen.has(key)) return; seen.add(key);
    out.push({ author: (author || '').split('\n')[0].slice(0, 80), text, link: link || profile || '', profile: profile || '' });
  };
  // expand "… more" inside posts (only expands text, nothing else)
  document.querySelectorAll('[role="listitem"] button, [data-urn] button').forEach(b => {
    const t = (b.innerText || '').trim().toLowerCase();
    if (/^(…|\.\.\.)\s*more$|^see more$/.test(t)) { try { b.click(); } catch (e) {} }
  });
  await sleep(700);
  // 1) current layout: each post is a role=listitem whose text starts with "Feed post"
  document.querySelectorAll('[role="listitem"]').forEach(n => {
    const raw = (n.innerText || '').trim();
    if (!/^Feed post/i.test(raw)) return;
    const lines = raw.replace(/^Feed post\s*/i, '').split('\n').map(x => x.trim());
    const author = lines.find(Boolean) || '';
    let st = lines.findIndex((l, i) => i < 14 && /^(Follow|Connect|\+ Follow)$/i.test(l));
    if (st < 0) st = lines.findIndex((l, i) => i < 14 && /^\d+\s*(m|h|d|w|mo|yr)s?\s*•?$/i.test(l));
    const body = lines.slice(st >= 0 ? st + 1 : 0).join('\n');
    const a = n.querySelector('a[href*="/in/"], a[href*="/company/"]');
    const html = n.innerHTML.match(/urn:li:activity:(\d+)/);
    const link = html ? 'https://www.linkedin.com/feed/update/urn:li:activity:' + html[1] + '/' : '';
    add(author, body, link, a ? a.href.split('?')[0] : '');
  });
  if (out.length) return out;
  // 2) older layout with data-urn
  document.querySelectorAll('[data-urn*="activity"], [data-id*="activity"]').forEach(n => {
    const m = (n.getAttribute('data-urn') || n.getAttribute('data-id') || '').match(/activity:(\d+)/);
    const t = n.querySelector('.update-components-text, .feed-shared-inline-show-more-text, .break-words');
    const a = n.querySelector('.update-components-actor__title span[aria-hidden="true"], .update-components-actor__name');
    add(a ? a.innerText : '', t ? t.innerText : n.innerText, m ? 'https://www.linkedin.com/feed/update/urn:li:activity:' + m[1] + '/' : '', '');
  });
  return out;
}
"""

JS_FACEBOOK = r"""
() => {
  const out = [];
  const arts = document.querySelectorAll('div[role="article"]');
  arts.forEach(a => {
    if (a.parentElement && a.parentElement.closest('div[role="article"]')) return; // skip comments
    const msg = a.querySelector('[data-ad-preview="message"], [data-ad-comet-preview="message"]');
    let link = '';
    a.querySelectorAll('a[href]').forEach(x => {
      const h = x.href;
      if (!link && (h.includes('/posts/') || h.includes('/permalink/') || h.includes('story_fbid'))) link = h.split('?')[0];
    });
    const author = a.querySelector('h2 a, h3 a, strong a');
    out.push({text: (msg ? msg.innerText : a.innerText) || '', link, author: author ? author.innerText.trim() : ''});
  });
  return out;
}
"""


BLOCK_SIGNS_URL = ("checkpoint", "authwall", "/login", "challenge", "captcha", "/uas/", "two_step")
BLOCK_SIGNS_TEXT = ("security check", "verify your identity", "unusual activity", "captcha",
                    "confirm you're not a robot", "your account has been restricted", "temporarily blocked",
                    "we limit how often", "you're temporarily")


class Stop(Exception):
    pass


def _guard(page, site):
    """If the site asks for a security check or logged us out, turn post reading off right away."""
    url = (page.url or "").lower()
    try:
        body = (page.inner_text("body") or "")[:4000].lower()
    except Exception:
        body = ""
    hit = next((w for w in BLOCK_SIGNS_URL if w in url), None) or next((w for w in BLOCK_SIGNS_TEXT if w in body), None)
    if hit:
        from .. import notifier
        name = "LinkedIn" if site == "linkedin" else "Facebook"
        cur = db.get_setting("social")
        cur[f"{site}_posts"] = False
        cur["stopped_reason"] = f"{name} showed a security check or signed you out ({hit}). Reading {name} posts was turned off to protect your account."
        db.set_setting("social", cur)
        db.log(cur["stopped_reason"], "warn")
        notifier.notify(f"{name} posts stopped", "JobHunter turned it off to keep your account safe. Open " + name + " yourself and check.")
        raise Stop(cur["stopped_reason"])


def _snapshot(page, name):
    """Keeps the last page read (HTML + picture) in data/debug so problems can be checked."""
    try:
        d = os.path.join(db.DATA_DIR, "debug")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name + ".html"), "w", encoding="utf-8") as f:
            f.write(page.content())
        page.screenshot(path=os.path.join(d, name + ".png"), full_page=False)
    except Exception:
        pass


JS_SCROLL = """async (rounds) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const sc = document.querySelector('main#workspace') || document.querySelector('main') || document.scrollingElement;
  for (let i = 0; i < rounds; i++) {
    sc.scrollTop = sc.scrollHeight; window.scrollBy(0, 2500);
    await sleep(2200 + Math.random() * 1500);
  }
}"""


def _expand_and_scroll(page, rounds=3):
    for _ in range(rounds):
        try:
            page.evaluate("""() => {
              document.querySelectorAll('button, div[role="button"]').forEach(b => {
                const t = (b.innerText || '').trim().toLowerCase();
                if (t === 'see more' || t === '…more' || t === '...more' || t === 'عرض المزيد' || t === 'more') { try { b.click(); } catch(e){} }
              });
            }""")
        except Exception:
            pass
        page.mouse.wheel(0, random.randint(1800, 2600))
        time.sleep(random.uniform(1.8, 3.2))


def _fb_recent_filter():
    raw = json.dumps({"recent_posts:0": json.dumps({"name": "recent_posts", "args": ""})})
    return quote(base64.b64encode(raw.encode()).decode())


def collect(roles, groups, use_linkedin=True, use_facebook=True, show_browser=False):
    """Returns list of job dicts made from hiring posts."""
    from playwright.sync_api import sync_playwright
    results = []
    if not _lock.acquire(timeout=5):
        db.log("Browser is busy (sign-in window open?) - skipping posts this round", "warn")
        return results
    try:
        with sync_playwright() as p:
            ctx = _launch(p, headless=False, offscreen=not show_browser)
            st = _cookies_status(ctx)
            _save_status(st)
            page = ctx.new_page()
            if use_linkedin and st.get("linkedin"):
                for role in roles[:2]:  # at most 2 pages per round
                    q = f"hiring {role} egypt"
                    url = ("https://www.linkedin.com/search/results/content/?keywords=" + quote_plus(q)
                           + "&sortBy=%22date_posted%22&datePosted=%22past-week%22")
                    try:
                        page.goto(url, wait_until="domcontentloaded", timeout=45000)
                        time.sleep(random.uniform(4, 7))
                        _guard(page, "linkedin")
                        page.evaluate(JS_SCROLL, 3)
                        items = page.evaluate(JS_LINKEDIN)
                        hits = [it for it in items if is_hiring_post(it["text"], roles)]
                        for it in hits:
                            results.append(post_to_job("linkedin", it["text"], it["link"], it["author"], it.get("profile", "")))
                        db.log(f"LinkedIn posts \"{q}\": {len(items)} posts on the page, {len(hits)} are hiring for your roles")
                        _snapshot(page, "linkedin-posts")
                    except Stop:
                        break
                    except Exception as e:
                        db.log(f"LinkedIn posts ({role}): {e}", "warn")
                    time.sleep(random.uniform(8, 15))
            if use_facebook and st.get("facebook"):
                targets = [g.strip() for g in groups if g.strip()][:4]
                urls = []
                for g in targets:
                    g = g if g.startswith("http") else f"https://www.facebook.com/groups/{g}"
                    urls.append(g.rstrip("/") + "/?sorting_setting=CHRONOLOGICAL")
                for role in roles[:1]:
                    urls.append("https://www.facebook.com/search/posts/?q=" + quote_plus(f"hiring {role}")
                                + "&filters=" + _fb_recent_filter())
                for url in urls:
                    try:
                        page.goto(url, wait_until="domcontentloaded", timeout=45000)
                        time.sleep(random.uniform(4, 7))
                        _guard(page, "facebook")
                        _expand_and_scroll(page)
                        items = page.evaluate(JS_FACEBOOK)
                        hits = [it for it in items if is_hiring_post(it["text"], roles)]
                        for it in hits:
                            results.append(post_to_job("facebook", it["text"], it["link"], it["author"]))
                        db.log(f"Facebook {url[:60]}: {len(items)} posts on the page, {len(hits)} are hiring for your roles")
                        _snapshot(page, "facebook-posts")
                    except Stop:
                        break
                    except Exception as e:
                        db.log(f"Facebook ({url[:60]}): {e}", "warn")
                    time.sleep(random.uniform(8, 15))
            ctx.close()
    finally:
        _lock.release()
    uniq = {}
    for r in results:
        uniq.setdefault(r["uid"], r)
    return list(uniq.values())
