"""Wuzzuf public search pages (no login). Parser keys on link patterns, not CSS class names,
because Wuzzuf's class names are auto-generated and change often."""
import json
import re
from urllib.parse import quote_plus, urljoin

from bs4 import BeautifulSoup

from ..textutil import strip_html
from .base import fetch_html, job

BASE = "https://wuzzuf.net"
SEARCH = BASE + "/search/jobs/?q={q}&a=hpb&start={page}"


def _container(a):
    node = a
    for _ in range(7):
        node = node.parent
        if node is None:
            return a.parent
        if node.select_one("a[href*='/jobs/careers/']") and len(node.get_text(" ", strip=True)) > 40:
            return node
    return a.parent


def parse_search(html):
    soup = BeautifulSoup(html, "html.parser")
    out, seen = [], set()
    for a in soup.select("a[href*='/jobs/p/']"):
        href = urljoin(BASE, a.get("href", "").split("?")[0])
        m = re.search(r"/jobs/p/([^/]+)", href)
        title = a.get_text(" ", strip=True)
        if not m or not title or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        box = _container(a)
        comp_a = box.select_one("a[href*='/jobs/careers/']") if box else None
        company = comp_a.get_text(" ", strip=True).rstrip(" -") if comp_a else ""
        location, posted = "", ""
        if box:
            for sp in box.find_all("span") + box.find_all("div"):
                t = sp.get_text(" ", strip=True)
                if not location and ("Egypt" in t or "Cairo" in t or "Giza" in t or "Alexandria" in t) and len(t) < 90:
                    location = t
                if not posted and re.search(r"\b(ago|hours?|days?|minutes?)\b", t) and len(t) < 40:
                    posted = t
        if company and location.startswith(company):
            location = location[len(company):].lstrip(" -")
        out.append(job("wuzzuf", m.group(1), title, company, location, href, posted_at=posted))
    if not out:  # fallback: JSON-LD
        for s in soup.select("script[type='application/ld+json']"):
            try:
                data = json.loads(s.string or "")
            except Exception:
                continue
            items = data.get("itemListElement", []) if isinstance(data, dict) else []
            for it in items:
                url = it.get("url", "")
                m = re.search(r"/jobs/p/([^/]+)", url)
                if m:
                    out.append(job("wuzzuf", m.group(1), it.get("name", ""), "", "", url))
    return out


def parse_detail(html):
    soup = BeautifulSoup(html, "html.parser")
    for s in soup.select("script[type='application/ld+json']"):
        try:
            data = json.loads(s.string or "")
        except Exception:
            continue
        if isinstance(data, dict) and data.get("@type") == "JobPosting":
            return strip_html(data.get("description", ""))
    for s in soup.find_all("script"):
        txt = s.string or ""
        if "__INITIAL_STATE__" in txt or "description" in txt and "requirements" in txt:
            m = re.findall(r'"(?:description|requirements)"\s*:\s*"((?:[^"\\]|\\.)*)"', txt)
            if m:
                return strip_html(" \n".join(bytes(x, "utf-8").decode("unicode_escape", "ignore") for x in m))
    main = soup.find("main") or soup.body
    return main.get_text("\n", strip=True)[:8000] if main else ""


def search(query, location="", pages=1):
    q = query if not location or location.lower() == "egypt" else f"{query} {location}"
    out = []
    for p in range(pages):
        html = fetch_html(SEARCH.format(q=quote_plus(q), page=p), ready_selector="a[href*='/jobs/p/']")
        res = parse_search(html)
        if not res:
            _save_debug(html)
        out.extend(res)
    return out


def _save_debug(html):
    import os
    from .. import db
    try:
        os.makedirs(os.path.join(db.DATA_DIR, "debug"), exist_ok=True)
        with open(os.path.join(db.DATA_DIR, "debug", "wuzzuf-search.html"), "w", encoding="utf-8") as f:
            f.write(html or "")
    except Exception:
        pass


def fetch_description(j):
    return parse_detail(fetch_html(j["url"], ready_selector="script[type='application/ld+json']"))
