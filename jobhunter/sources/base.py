import random
import time

import httpx

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

_client = None


def client():
    global _client
    if _client is None:
        _client = httpx.Client(headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"},
                               timeout=25, follow_redirects=True)
    return _client


def get(url, **kw):
    r = client().get(url, **kw)
    r.raise_for_status()
    return r


def polite_pause(a=1.2, b=2.8):
    time.sleep(random.uniform(a, b))


def job(source, sid, title, company, location, url, description="", posted_at="", emails=None):
    return {
        "uid": f"{source}:{sid}",
        "source": source,
        "title": (title or "").strip(),
        "company": (company or "").strip(),
        "location": (location or "").strip(),
        "url": (url or "").strip(),
        "description": description or "",
        "posted_at": posted_at or "",
        "emails": emails or [],
    }


_blocked_hosts = set()


def browser_html(url, wait_ms=2000, ready_selector=None, timeout_s=30):
    """Loads a page in a real headless Edge/Chrome and returns its HTML. Keeps its own cookie
    folder (data/browser-public) so security checks like Cloudflare only run once in a while."""
    import os
    from playwright.sync_api import sync_playwright
    from .. import db
    prof = os.path.join(db.DATA_DIR, "browser-public")
    os.makedirs(prof, exist_ok=True)
    with sync_playwright() as p:
        ctx, last = None, None
        for channel in ("msedge", "chrome", None):
            try:
                kw = {"user_data_dir": prof, "headless": True, "locale": "en-US",
                      "viewport": {"width": 1280, "height": 900},
                      "args": ["--disable-blink-features=AutomationControlled"]}
                if channel:
                    kw["channel"] = channel
                ctx = p.chromium.launch_persistent_context(**kw)
                break
            except Exception as e:
                last = e
        if ctx is None:
            raise RuntimeError(f"No browser available: {last}")
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            end = time.time() + timeout_s
            while time.time() < end:
                try:
                    title = (page.title() or "").lower()
                    challenged = "just a moment" in title or "attention required" in title
                    if not challenged and (not ready_selector or page.query_selector(ready_selector)):
                        break
                except Exception:
                    pass  # the page is navigating (e.g. after a security check) - wait and look again
                page.wait_for_timeout(1000)
            page.wait_for_timeout(wait_ms)
            for _ in range(5):
                try:
                    return page.content()
                except Exception:
                    page.wait_for_timeout(1500)
            return page.content()
        finally:
            ctx.close()


def fetch_html(url, ready_selector=None):
    """Plain request first; if the site refuses (403/503), use a real browser."""
    host = url.split("/")[2]
    if host not in _blocked_hosts:
        try:
            return get(url).text
        except httpx.HTTPStatusError as e:
            if e.response is None or e.response.status_code not in (403, 503):
                raise
            _blocked_hosts.add(host)
    return browser_html(url, ready_selector=ready_selector)
