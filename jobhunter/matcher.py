"""Scores how well a job fits the user, with a plain-language reason for every score.
Uses AI when configured, keyword rules otherwise. Location rules always apply first."""
import re

from . import ai, db
from .textutil import PRETTY, find_skills, normalize, place, work_mode

SYNONYMS = {
    "frontend": ["frontend", "react", "angular", "vue", "next.js", "ui developer", "ui engineer", "javascript developer", "web developer"],
    "backend": ["backend", "node.js", "nodejs", "django", "laravel", "php developer", ".net", "java developer", "golang", "python developer", "api developer"],
    "fullstack": ["fullstack", "mern", "mean", "web developer"],
    "web": ["web developer", "frontend", "fullstack", "wordpress", "php developer", "javascript"],
    "mobile": ["mobile", "flutter", "react native", "android", "ios"],
    "flutter": ["flutter", "mobile"],
    "native": ["react native", "mobile"],
    "react": ["react", "frontend", "next.js"],
    "software": ["software engineer", "software developer", "developer", "programmer"],
}
NON_TECH = ["sales", "accountant", "accounting", "customer service", "customer success", "call center", "telesales",
            "marketing specialist", "receptionist", "driver", "nurse", "teacher", "cashier", "graphic designer",
            "recruiter", "hr specialist", "data entry", "secretary"]
SENIOR = ["senior", "sr.", "sr ", "lead", "principal", "head of", "manager", "architect", "staff", "director", "vp "]
VERY_SENIOR = ["principal", "staff", "head of", "manager", "director", "architect", "vp ", "chief", "cto"]
JUNIOR = ["junior", "jr", "intern", "internship", "fresh", "graduate", "trainee", "entry"]


def P(skills):
    return ", ".join(PRETTY.get(s, s) for s in skills)


def role_hit(title, roles):
    t = normalize(title)
    for role in roles:
        r = normalize(role)
        core = [w for w in r.split() if w not in ("developer", "engineer", "dev")]
        if core and all(w in t for w in core):
            return 1.0
        for key, syns in SYNONYMS.items():
            if key in r and any(s in t for s in syns):
                return 0.8
        if r in t:
            return 1.0
    return 0.0


def location_fit(j, profile):
    """(ok, reason) - is this job somewhere the user can work?"""
    label, scope = place(j)
    want = (profile.get("location") or "Egypt").lower()
    remote_ok = profile.get("remote_ok", True)
    if scope == "remote_restricted":
        return False, f"Remote, but only for people living in {label.replace('Remote, ', '').replace(' only', '')}"
    if scope == "remote_open" and not remote_ok:
        return False, "Remote job, and you turned remote jobs off"
    if scope == "abroad" and "egypt" in want:
        return False, f"On-site in {label}, outside Egypt"
    return True, ""


def experience_ask(j, max_years=None):
    """Returns a reason if the post asks for more experience than the user accepts, else ''."""
    if max_years is None:
        max_years = int(db.get_setting("profile").get("max_years", 5) or 5)
    d = (j.get("description") or "")[:6000].lower()
    m = re.search(r"experience level:\s*(senior|lead|expert|executive)", d)
    if m:
        return "Experience level: " + m.group(1).title()
    m = re.search(r"seniority level:?\s*(director|executive)", d)
    if m:
        return "Seniority level: " + m.group(1).title()
    years = [int(x) for x in re.findall(r"(\d{1,2})\s*\+?\s*(?:-\s*\d+\s*)?(?:years|yrs)", d) if 0 < int(x) < 20]
    if years:
        y = min(years)
        if y > max_years:
            return f"Asks for {y}+ years of experience (your limit is {max_years})"
    if re.search(r"(leadership role|people manager|managing a team|manage a team of|team lead experience)", d):
        return "Asks for leadership / management experience"
    return ""


def _level(t):
    for w in VERY_SENIOR:
        if w in t + " ":
            return w.strip().title()
    return ""


def rule_score(j, profile, cv_text):
    title = j.get("title", "")
    t = normalize(title)
    desc = normalize(j.get("description", ""))
    for w in NON_TECH:
        if w in t:
            return 5, f"Not a software job ({w})"
    for w in [x.strip().lower() for x in (profile.get("exclude") or "").split(",") if x.strip()]:
        if w in t or w in desc[:1500]:
            return 0, f"Mentions \"{w}\", which you asked to skip"
    ok, why = location_fit(j, profile)
    if not ok:
        return 15, why
    roles = profile.get("roles", [])
    hit = role_hit(title, roles)
    if hit == 0 and not any(s in t for s in ["developer", "engineer", "programmer"]):
        return 10, f"\"{title[:60]}\" isn't one of your roles ({', '.join(roles[:3])})"
    cv_sk = set(find_skills(cv_text + " " + (profile.get("keywords") or "")))
    job_sk = set(find_skills(title + " " + j.get("description", "")))
    common = sorted(cv_sk & job_sk)
    missing = sorted(job_sk - cv_sk)
    score = 30 + int(hit * 35)
    if job_sk:
        score += int(30 * len(common) / max(3, min(len(job_sk), 8)))
    elif hit:
        score += 10
    sen = profile.get("seniority", "any")
    lvl = _level(t)
    if lvl and sen != "senior":
        return min(score, 25), f"{lvl}-level role, too senior for your profile"
    if sen == "junior" and any(w in t + " " for w in SENIOR):
        return min(score, 40), "Senior role, and your profile is junior"
    ask = experience_ask(j)
    if sen == "junior" and ask:
        return min(score, 40), f"{ask}, too much for a junior profile"
    if sen in ("mid", "senior") and any(w in t for w in JUNIOR):
        score -= 15
    if hit == 0 and len(common) < 3:
        score = min(score, 50)  # other title and little overlap with your skills
    elif hit == 0:
        score += 15  # e.g. "Junior Full Stack" built on React / Next.js / React Native
    score = max(0, min(100, score))
    parts = []
    if common:
        parts.append("You have " + P(common[:5]))
    if missing:
        parts.append("they also want " + P(missing[:4]))
    if hit == 0:
        parts.insert(0, "Different title from your roles, but your skills fit" if len(common) >= 3
                     else f"Title doesn't match your roles ({', '.join(roles[:3])})")
    if not parts:
        parts.append("Title matches your roles; the post lists no specific skills")
    reason = "; ".join(parts)
    return score, reason[0].upper() + reason[1:]


def score(j):
    profile = db.get_setting("profile")
    cv_text = db.get_setting("cv").get("text", "")
    ok, why = location_fit(j, profile)
    if not ok:
        return 15, why
    if ai.enabled():
        try:
            sc, reason = ai.score_job(j, profile, cv_text)
            rs, rreason = rule_score(j, profile, cv_text)
            if (rs <= 25 and _level(normalize(j.get("title", "")))) or rreason.endswith("junior profile") \
                    or rreason.startswith("Senior role"):  # hard seniority rules beat the AI
                return min(sc, rs), rreason
            return sc, reason
        except Exception as e:
            db.log(f"AI scoring failed, using rules: {e}", "warn")
    return rule_score(j, profile, cv_text)


def annotate(j):
    """Adds work_mode / place / place_scope to a job dict."""
    j["work_mode"] = work_mode(j)
    j["place"], j["place_scope"] = place(j)
    return j


def safe_to_send(j):
    """Last check right before an automatic email. Every rule must pass. Returns (ok, reason)."""
    profile = db.get_setting("profile")
    cv_text = db.get_setting("cv").get("text", "")
    t = normalize(j.get("title", ""))
    sen = profile.get("seniority", "any")
    ok, why = location_fit(j, profile)
    if not ok:
        return False, why
    if _level(t) and sen != "senior":
        return False, f"{_level(t)}-level role"
    if sen == "junior" and any(w in t + " " for w in SENIOR):
        return False, "Senior role, and your profile is junior"
    ask = experience_ask(j)
    if sen in ("junior", "mid") and ask:
        return False, ask
    if not (j.get("description") or "").strip():
        return False, "Couldn't read the full job post, so it can't be checked"
    rs, rwhy = rule_score(j, profile, cv_text)
    min_score = int(db.get_setting("automation").get("min_score", 60))
    if rs < min_score - 10:
        return False, rwhy
    return True, ""
