"""Free public job APIs for remote roles."""
from urllib.parse import quote_plus

from ..textutil import normalize, strip_html
from .base import get, job


def _matches(text, query):
    t = normalize(text)
    words = [w for w in normalize(query).split() if w not in ("developer", "engineer", "senior", "junior")]
    return all(w in t for w in words) if words else True


def remotive(query, location=""):
    data = get(f"https://remotive.com/api/remote-jobs?search={quote_plus(query)}&limit=40").json()
    return [job("remotive", j["id"], j.get("title"), j.get("company_name"),
                "Remote, " + (j.get("candidate_required_location") or "Anywhere"), j.get("url"),
                strip_html(j.get("description", "")), j.get("publication_date", ""))
            for j in data.get("jobs", [])]


def jobicy(query, location=""):
    tag = normalize(query).replace("developer", "").replace("engineer", "").strip().split(" ")[0] or "developer"
    data = get(f"https://jobicy.com/api/v2/remote-jobs?count=50&tag={quote_plus(tag)}").json()
    return [job("jobicy", j["id"], j.get("jobTitle"), j.get("companyName"),
                "Remote, " + (j.get("jobGeo") or "Anywhere"), j.get("url"),
                (f"Experience level: {j['jobLevel']}\n\n" if j.get("jobLevel") and j["jobLevel"] != "Any" else "")
                + strip_html(j.get("jobDescription", "")), j.get("pubDate", ""))
            for j in data.get("jobs", []) if _matches(j.get("jobTitle", ""), query)]


def remoteok(query, location=""):
    data = get("https://remoteok.com/api").json()
    out = []
    for j in data[1:] if isinstance(data, list) else []:
        text = f"{j.get('position', '')} {' '.join(j.get('tags') or [])}"
        if _matches(text, query):
            out.append(job("remoteok", j.get("id"), j.get("position"), j.get("company"),
                           "Remote, " + (j.get("location") or "Anywhere"), j.get("url"),
                           strip_html(j.get("description", "")), j.get("date", "")))
    return out


def arbeitnow(query, location=""):
    data = get("https://www.arbeitnow.com/api/job-board-api").json()
    return [job("arbeitnow", j.get("slug"), j.get("title"), j.get("company_name"),
                ("Remote, " if j.get("remote") else "") + (j.get("location") or ""), j.get("url"),
                strip_html(j.get("description", "")), str(j.get("created_at", "")))
            for j in data.get("data", []) if _matches(j.get("title", ""), query)]
