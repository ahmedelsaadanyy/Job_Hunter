"""Optional AI layer (Gemini / Claude / OpenAI). Every function has a non-AI fallback."""
import json
import re

import httpx

from . import db
from .secrets_store import get_secret

DEFAULT_MODELS = {"gemini": "auto", "anthropic": "claude-haiku-5-5", "openai": "gpt-4o-mini"}


def enabled():
    cfg = db.get_setting("ai")
    return cfg.get("provider", "none") != "none" and bool(get_secret("ai_key"))


FALLBACK_GEMINI = ["gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.8-flash", "gemini-flash-latest"]
_discovered = {}
last_model = ""


def _redact(msg, key):
    msg = str(msg)
    if key:
        msg = msg.replace(key, "***")
    return re.sub(r"key=[^&'\s]+", "key=***", msg)


def _version(name):
    nums = re.findall(r"(\d+(?:\.\d+)?)", name)
    return float(nums[0]) if nums else 0.0


def gemini_models(key):
    """Asks Google which text models this key can use, best first."""
    if key in _discovered:
        return _discovered[key]
    out = []
    try:
        r = httpx.get("https://generativelanguage.googleapis.com/v1beta/models", params={"pageSize": 200},
                      headers={"x-goog-api-key": key}, timeout=30)
        r.raise_for_status()
        bad = ("tts", "image", "live", "audio", "embed", "banana", "vision", "robotics", "computer", "native")
        for m in r.json().get("models", []):
            name = m.get("name", "").split("/")[-1]
            if "generateContent" not in (m.get("supportedGenerationMethods") or []):
                continue
            if "gemini" not in name or "flash" not in name or any(b in name for b in bad):
                continue
            out.append(name)
        # stable before preview; the fast "lite" models first (less busy, plenty for short emails)
        out.sort(key=lambda n: (("preview" in n) or ("exp" in n), "lite" not in n, -_version(n)))
    except Exception:
        out = []
    out = out + [m for m in FALLBACK_GEMINI if m not in out]
    _discovered[key] = out
    return out


def _gemini(prompt, key, model, want_json, timeout):
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    if want_json:
        body["generationConfig"] = {"responseMimeType": "application/json"}
    candidates = [model] if model else gemini_models(key)
    last = None
    import time as _time
    deadline = _time.time() + 90
    for m in candidates[:5]:
        if _time.time() > deadline:
            break
        r = None
        for attempt in range(2):
            try:
                r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                               headers={"x-goog-api-key": key}, json=body, timeout=min(timeout, 35))
            except (httpx.TimeoutException, httpx.TransportError) as e:
                last = f"{m}: no answer ({type(e).__name__})"
                r = None
                break
            if r.status_code in (429, 500, 503) and attempt == 0:
                import time as _t
                _t.sleep(2)
                continue
            break
        if r is None:
            continue  # timed out: try the next model
        try:
            detail = r.json().get("error", {}).get("message", "") if r.status_code >= 400 else ""
        except Exception:
            detail = r.text[:300]
        if r.status_code == 404 or (r.status_code in (429, 500, 503) and not model):
            last = f"{m}: {r.status_code} {detail[:120]}"
            continue  # try the next model
        if r.status_code >= 400:
            raise RuntimeError(f"Gemini error {r.status_code}: {detail}")
        if not model and _discovered.get(key) and _discovered[key][0] != m:
            _discovered[key] = [m] + [x for x in _discovered[key] if x != m]
        global last_model
        last_model = m
        data = r.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    raise RuntimeError(f"Gemini is busy or unavailable right now ({last}). JobHunter will use the template and try AI again next round.")


def complete(prompt, want_json=True, timeout=60):
    cfg = db.get_setting("ai")
    prov = cfg.get("provider", "none")
    key = get_secret("ai_key")
    if prov == "none" or not key:
        raise RuntimeError("AI is not configured")
    model = (cfg.get("model") or "").strip()
    try:
        if prov == "gemini":
            text = _gemini(prompt, key, model, want_json, timeout)
        elif prov == "anthropic":
            r = httpx.post("https://api.anthropic.com/v1/messages", timeout=timeout,
                           headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                           json={"model": model or DEFAULT_MODELS["anthropic"], "max_tokens": 1200,
                                 "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            text = "".join(b.get("text", "") for b in r.json()["content"])
        elif prov == "openai":
            body = {"model": model or DEFAULT_MODELS["openai"], "messages": [{"role": "user", "content": prompt}]}
            if want_json:
                body["response_format"] = {"type": "json_object"}
            r = httpx.post("https://api.openai.com/v1/chat/completions", timeout=timeout,
                           headers={"Authorization": f"Bearer {key}"}, json=body)
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
        else:
            raise RuntimeError(f"Unknown provider {prov}")
    except Exception as e:
        raise RuntimeError(_redact(e, key)) from None
    if not want_json:
        return text
    return parse_json(text)


def parse_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise


def roles_from_prompt(prompt):
    """Turn a free-text 'what job do I want' description into search roles."""
    out = complete(
        "Extract job search queries from this request. Return JSON "
        '{"roles": [up to 4 short job titles to search for], "location": "country or city or empty", '
        '"keywords": [important skills], "exclude": [words to avoid]}.\n\nRequest:\n' + prompt)
    return out


def score_job(job, profile, cv_text):
    prompt = f"""You are screening job posts for a candidate. Score 0-100 how well this job fits the candidate's target and CV.
Return JSON {{"score": int, "reason": "one short, plain sentence"}}.
If the score is under 60 the reason must say exactly why it is not a fit (e.g. "Needs 5 years of Angular", "Backend Java role", "Senior level").
If 60 or more, say which of the candidate's skills match and anything important they lack.
Be strict: unrelated roles (sales, accounting, non-software) score under 20. Senior/Lead/Principal/Manager titles for a junior candidate score under 40.
The candidate is happy to apply to roles asking for up to {profile.get('max_years', 5)} years of experience: do NOT lower the score for an experience requirement of {profile.get('max_years', 5)} years or less. More than that scores under 40.

Target roles: {', '.join(profile.get('roles', []))}
Extra wishes: {profile.get('prompt', '')}
Preferred location: {profile.get('location', '')} (remote ok: {profile.get('remote_ok')})
Seniority wanted: {profile.get('seniority', 'any')}

CV:
{cv_text[:5000]}

JOB:
Title: {job.get('title')}
Company: {job.get('company')}
Location: {job.get('location')}
Description:
{(job.get('description') or '')[:4000]}
"""
    out = complete(prompt)
    return int(max(0, min(100, int(out.get("score", 0))))), str(out.get("reason", ""))[:300]


def write_email(job, profile, cv_text):
    prompt = f"""Write a short, natural job application email (plain text, 90-160 words) from the candidate to the company.
Mention 2-3 concrete skills from the CV that match the job. No placeholders, no markdown, no subject inside the body.
Say the CV is attached. Sign off with the candidate's name, phone and links on separate lines (skip empty ones).
If the job post is in Arabic, still write in English unless the post explicitly asks for Arabic.
Return JSON {{"subject": "...", "body": "..."}}.

Candidate name: {profile.get('full_name')}
Phone: {profile.get('phone')}
Links: {profile.get('links')}
Headline: {profile.get('headline')}
CV:
{cv_text[:5000]}

Job title: {job.get('title')}
Company: {job.get('company')}
Job description:
{(job.get('description') or '')[:3500]}
"""
    out = complete(prompt)
    return str(out["subject"]).strip(), str(out["body"]).strip()


def classify_reply(subject, snippet):
    out = complete(
        "Classify this reply to a job application. Return JSON "
        '{"category": one of "interview","rejection","question","auto-reply","other"}.\n\n'
        f"Subject: {subject}\n\n{snippet[:1500]}")
    return out.get("category", "other")
