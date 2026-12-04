"""LinkedIn public (guest) job search. No login, so your account is never at risk."""
import re
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from ..textutil import strip_html
from .base import get, job, polite_pause

SEARCH = ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
          "?keywords={q}&location={loc}&f_TPR=r{tpr}&sortBy=DD&start={start}")
DETAIL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{id}"


def parse_search(html):
    soup = BeautifulSoup(html, "html.parser")
    out = []
    cards = soup.select("[data-entity-urn]") or soup.select("li")
    seen = set()
    for c in cards:
        urn = c.get("data-entity-urn", "")
        m = re.search(r"(\d{6,})", urn)
        link = c.select_one("a.base-card__full-link") or c.select_one("a[href*='/jobs/view/']")
        href = link.get("href", "").split("?")[0] if link else ""
        if not m and href:
            m = re.search(r"(\d{6,})", href)
        if not m:
            continue
        jid = m.group(1)
        if jid in seen:
            continue
        seen.add(jid)
        title = c.select_one(".base-search-card__title") or c.select_one("h3")
        comp = c.select_one(".base-search-card__subtitle") or c.select_one("h4")
        loc = c.select_one(".job-search-card__location")
        t = c.select_one("time")
        out.append(job("linkedin", jid,
                       title.get_text(" ", strip=True) if title else (link.get_text(" ", strip=True) if link else ""),
                       comp.get_text(" ", strip=True) if comp else "",
                       loc.get_text(" ", strip=True) if loc else "",
                       href or f"https://www.linkedin.com/jobs/view/{jid}",
                       posted_at=t.get("datetime", "") if t else ""))
    return out


def parse_detail(html):
    soup = BeautifulSoup(html, "html.parser")
    d = (soup.select_one(".show-more-less-html__markup") or soup.select_one(".description__text")
         or soup.select_one("section.description"))
    text = strip_html(str(d)) if d else soup.get_text("\n", strip=True)
    crit = []
    for item in soup.select(".description__job-criteria-item"):
        h = item.select_one("h3")
        v = item.select_one("span")
        if h and v:
            crit.append(f"{h.get_text(' ', strip=True)}: {v.get_text(' ', strip=True)}")
    return ("\n".join(crit) + "\n\n" + text) if crit else text


def search(query, location, pages=1, within_seconds=86400):
    out = []
    for p in range(pages):
        html = get(SEARCH.format(q=quote_plus(query), loc=quote_plus(location or ""), tpr=int(within_seconds), start=p * 25)).text
        res = parse_search(html)
        out.extend(res)
        if len(res) < 10:
            break
        polite_pause()
    return out


def fetch_description(j):
    jid = j["uid"].split(":", 1)[1]
    return parse_detail(get(DETAIL.format(id=jid)).text)
