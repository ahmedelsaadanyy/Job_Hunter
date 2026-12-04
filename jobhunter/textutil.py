"""Text helpers: email extraction, skill detection, CV parsing, normalization."""
import html
import re

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
OBFUSCATED_RE = re.compile(
    r"([A-Za-z0-9._%+\-]+)\s*(?:\[at\]|\(at\)|\sat\s)\s*([A-Za-z0-9\-]+)\s*(?:\[dot\]|\(dot\)|\sdot\s|\.)\s*([A-Za-z]{2,})",
    re.I)

JUNK_EMAIL = ("example.com", "sentry", "wixpress", "domain.com", "email.com", "yourcompany",
              "noreply", "no-reply", "donotreply", "linkedin.com", "wuzzuf.net", "png", "jpg",
              "jpeg", "gif", "svg", "webp", "remotive", "remoteok", "jobicy", "arbeitnow")
PREFERRED = ("hr", "career", "job", "recruit", "talent", "hiring", "cv", "resume", "apply", "vacanc", "hire")
# mailboxes that are never the right place for a job application
BLOCKED_LOCAL = ("support", "help", "info@", "privacy", "security", "legal", "abuse", "press", "media", "sales",
                 "billing", "admin", "webmaster", "operations", "accessibility", "dpo", "gdpr", "compliance",
                 "marketing", "feedback", "contact", "hello", "askpeople", "office", "accounts", "finance",
                 "partners", "partnership", "invest", "ir@", "pr@", "team@", "customer", "service")
COMMON_TLDS = set("""com net org io co ai dev app tech eg sa ae qa kw bh om jo lb ma tn dz uk de fr nl es it se no dk fi
pl pt ie ch at be cz ro gr tr us ca au nz in pk sg my id ph jp kr cn hk tw vn th za ng ke gh info biz me xyz so careers
jobs work agency studio digital solutions software systems cloud online site store shop global group company
email team life world space edu gov mil int""".split())
APPLY_WORDS = ("cv", "resume", "résumé", "apply", "send", "share", "email us", "mail us", "contact us at", "reach",
               "applications", "interested", "سي في", "السيرة", "ابعت", "ارسل", "إرسال", "ارسال", "التقديم", "للتقديم", "يرجى")


def _valid_domain(e):
    dom = e.split("@", 1)[1]
    tld = dom.rsplit(".", 1)[-1]
    return tld in COMMON_TLDS and "." in dom and not dom.startswith(".")


POST_BLOCKED_LOCAL = ("support", "privacy", "security", "legal", "abuse", "press", "billing", "webmaster",
                      "dpo", "gdpr", "compliance", "accessibility", "customer", "invest")


def application_emails(text, strict=True):
    """Emails a job application should go to. strict=True also requires apply-words near the email
    (for job descriptions); posts that are already known hiring posts use strict=False."""
    if not text:
        return []
    low = html.unescape(text).lower()
    out = []
    for e in extract_emails(text):
        local = e.split("@")[0] + "@"
        blocked = BLOCKED_LOCAL if strict else POST_BLOCKED_LOCAL  # in a hiring post, info@ / team@ are fine
        if any(b in local for b in blocked) or not _valid_domain(e):
            continue
        if strict:
            i = low.find(e)
            ctx = low[max(0, i - 220): i + len(e) + 60] if i >= 0 else ""
            preferred = any(p in local for p in PREFERRED)
            if not (preferred or any(w in ctx for w in APPLY_WORDS)):
                continue
        out.append(e)
    return out


def extract_emails(text):
    if not text:
        return []
    text = html.unescape(text)
    found = EMAIL_RE.findall(text)
    for m in OBFUSCATED_RE.findall(text):
        found.append(f"{m[0]}@{m[1]}.{m[2]}")
    out = []
    for e in found:
        e = e.strip(".-_").lower()
        if any(j in e for j in JUNK_EMAIL):
            continue
        if len(e) > 80 or e in out:
            continue
        out.append(e)
    out.sort(key=lambda e: 0 if any(p in e.split("@")[0] for p in PREFERRED) else 1)
    return out


SKILLS = [
    "javascript", "typescript", "react", "react native", "next.js", "nextjs", "vue", "nuxt", "angular",
    "svelte", "html", "css", "sass", "tailwind", "bootstrap", "redux", "graphql", "rest", "node.js", "nodejs",
    "express", "nestjs", "hono", "deno", "python", "django", "flask", "fastapi", "php", "laravel", "java",
    "spring", "kotlin", "swift", "flutter", "dart", "c#", ".net", "asp.net", "go", "golang", "rust", "ruby",
    "rails", "sql", "postgresql", "postgres", "mysql", "mongodb", "redis", "firebase", "supabase", "docker",
    "kubernetes", "aws", "azure", "gcp", "git", "ci/cd", "jest", "cypress", "webpack", "vite", "figma",
    "wordpress", "shopify", "three.js", "websocket", "microservices", "linux",
]


def find_skills(text):
    t = " " + (text or "").lower() + " "
    out = []
    for s in SKILLS:
        pat = r"(?<![a-z0-9])" + re.escape(s) + r"(?![a-z0-9])"
        if re.search(pat, t):
            out.append(s)
    # merge aliases
    alias = {"nextjs": "next.js", "nodejs": "node.js", "postgres": "postgresql", "golang": "go"}
    res = []
    for s in out:
        s = alias.get(s, s)
        if s not in res:
            res.append(s)
    return res


def normalize(text):
    t = (text or "").lower()
    t = t.replace("front-end", "frontend").replace("front end", "frontend")
    t = t.replace("back-end", "backend").replace("back end", "backend")
    t = t.replace("full-stack", "fullstack").replace("full stack", "fullstack")
    t = t.replace("software engineer", "software engineer")
    return re.sub(r"\s+", " ", t)


def strip_html(s):
    if not s:
        return ""
    s = re.sub(r"<(br|/p|/li|/div|/h\d)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\xa0]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n\n", s)
    return s.strip()


def read_cv(path):
    p = path.lower()
    if p.endswith(".pdf"):
        from pypdf import PdfReader
        r = PdfReader(path)
        return "\n".join((pg.extract_text() or "") for pg in r.pages).strip()
    if p.endswith(".docx"):
        import docx
        d = docx.Document(path)
        return "\n".join(par.text for par in d.paragraphs).strip()
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read().strip()


def guess_name_from_cv(text):
    for line in (text or "").splitlines():
        line = line.strip()
        if 2 <= len(line.split()) <= 4 and len(line) < 40 and not EMAIL_RE.search(line) and not any(c.isdigit() for c in line):
            return line.title() if line.isupper() else line
    return ""


def guess_phone(text):
    m = re.search(r"(\+?20\s?1[0125][\s\-]?\d{3,4}[\s\-]?\d{3,4}|01[0125]\d{8})", text or "")
    return m.group(1) if m else ""


PRETTY = {"javascript": "JavaScript", "typescript": "TypeScript", "react": "React", "react native": "React Native",
          "next.js": "Next.js", "vue": "Vue", "nuxt": "Nuxt", "angular": "Angular", "svelte": "Svelte", "html": "HTML",
          "css": "CSS", "sass": "Sass", "tailwind": "Tailwind CSS", "bootstrap": "Bootstrap", "redux": "Redux",
          "graphql": "GraphQL", "rest": "REST APIs", "node.js": "Node.js", "express": "Express", "nestjs": "NestJS",
          "hono": "Hono", "deno": "Deno", "python": "Python", "django": "Django", "flask": "Flask", "fastapi": "FastAPI",
          "php": "PHP", "laravel": "Laravel", "java": "Java", "spring": "Spring", "kotlin": "Kotlin", "swift": "Swift",
          "flutter": "Flutter", "dart": "Dart", "c#": "C#", ".net": ".NET", "asp.net": "ASP.NET", "go": "Go",
          "rust": "Rust", "ruby": "Ruby", "rails": "Rails", "sql": "SQL", "postgresql": "PostgreSQL", "mysql": "MySQL",
          "mongodb": "MongoDB", "redis": "Redis", "firebase": "Firebase", "supabase": "Supabase", "docker": "Docker",
          "kubernetes": "Kubernetes", "aws": "AWS", "azure": "Azure", "gcp": "GCP", "git": "Git", "ci/cd": "CI/CD",
          "jest": "Jest", "cypress": "Cypress", "webpack": "Webpack", "vite": "Vite", "figma": "Figma",
          "wordpress": "WordPress", "shopify": "Shopify", "three.js": "Three.js", "websocket": "WebSockets",
          "microservices": "microservices", "linux": "Linux"}


def pretty_skills(skills):
    items = [PRETTY.get(s, s) for s in skills]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


# ---------- where & how a job is done ----------
EGYPT_WORDS = ["egypt", "cairo", "giza", "alexandria", "alex,", "mansoura", "new cairo", "nasr city", "maadi",
               "smart village", "6th of october", "october city", "sheikh zayed", "new capital", "heliopolis",
               "tanta", "assiut", "zagazig", "ismailia", "port said", "suez", "hurghada", "مصر", "القاهرة",
               "الجيزة", "الاسكندرية", "الإسكندرية", "التجمع", "المعادي", "مدينة نصر", "اكتوبر", "أكتوبر"]
COUNTRIES = [
    ("Saudi Arabia", ["saudi", "ksa", "riyadh", "jeddah", "dammam", "khobar", "السعودية", "الرياض", "جدة"]),
    ("UAE", ["uae", "united arab emirates", "dubai", "abu dhabi", "sharjah", "الامارات", "الإمارات", "دبي"]),
    ("Qatar", ["qatar", "doha", "قطر"]), ("Kuwait", ["kuwait", "الكويت"]), ("Bahrain", ["bahrain"]),
    ("Oman", ["oman", "muscat"]), ("Jordan", ["jordan", "amman"]),
    ("USA", ["usa", "united states", "u.s.", "us only", "us-based", "north america", "americas"]),
    ("Canada", ["canada"]), ("UK", ["united kingdom", "uk only", " uk", "london"]),
    ("Germany", ["germany", "berlin", "munich"]), ("Europe", ["europe", "eu only", "emea only"]),
    ("Latin America", ["latam", "latin america", "brazil", "mexico", "argentina"]),
    ("India", ["india", "bangalore", "bengaluru"]), ("Australia", ["australia"]),
]
OPEN_REGIONS = ["anywhere", "worldwide", "global", "emea", "mena", "middle east", "africa", "egypt", "any location"]


def work_mode(j):
    src = j.get("source", "")
    text = " ".join([j.get("title") or "", j.get("location") or "", (j.get("description") or "")[:3000]]).lower()
    if src in ("remotive", "jobicy", "remoteok") or (j.get("location") or "").lower().startswith("remote"):
        return "remote"
    if "hybrid" in text or "هايبرد" in text or "هجين" in text:
        return "hybrid"
    if re.search(r"\b(fully remote|100% remote|remote job|remote position|work from home|wfh|remote\b)", text) \
            or "عن بعد" in text or "ريموت" in text:
        return "remote"
    if re.search(r"\b(on-?site|onsite|in office|in-office|office based)\b", text) or "من المكتب" in text:
        return "onsite"
    if j.get("location"):
        return "onsite"
    return ""


def place(j):
    """Returns (label, scope). scope: egypt | abroad | remote_open | remote_restricted | unknown"""
    loc = (j.get("location") or "").strip()
    low = " " + loc.lower() + " "
    mode = work_mode(j)
    text = (loc + " " + (j.get("description") or "")[:2500]).lower()
    if mode == "remote":
        req = low.replace("remote,", "").strip(" ,")
        if not req or any(w in req for w in OPEN_REGIONS):
            if any(w in low for w in ("egypt", "مصر")):
                return "Remote, Egypt", "remote_open"
            return "Remote, worldwide", "remote_open"
        if any(w in low for w in EGYPT_WORDS):
            return "Remote, Egypt", "remote_open"
        for name, words in COUNTRIES:
            if any(w in low for w in words):
                return f"Remote, {name} only", "remote_restricted"
        return f"Remote, {req.title()[:30]}", "remote_restricted"
    if any(w in low for w in EGYPT_WORDS) or (not loc and any(w in text for w in EGYPT_WORDS[:12])):
        city = loc.split(",")[0].strip() if loc else ""
        return (f"Egypt ({city})" if city and city.lower() not in ("egypt", "مصر") else "Egypt"), "egypt"
    for name, words in COUNTRIES:
        if any(w in low for w in words) or (not loc and any(w in text for w in words)):
            return name, "abroad"
    if loc:
        return loc[:40], "abroad"
    return "Location not stated", "unknown"
