/* JobHunter UI - vanilla JS, no build step */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function api(path, opts = {}) {
  const o = { headers: {}, ...opts };
  if (o.body && !(o.body instanceof FormData)) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(o.body); }
  const r = await fetch("/api" + path, o);
  let data = null;
  try { data = await r.json(); } catch { }
  if (!r.ok) throw new Error((data && data.detail) || `Request failed (${r.status})`);
  return data;
}

function toast(msg, err = false) {
  const t = document.createElement("div");
  t.className = "toast" + (err ? " err" : "");
  t.textContent = msg;
  $("#toasts").appendChild(t);
  setTimeout(() => t.remove(), err ? 6000 : 3200);
}

function ago(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  const s = (Date.now() - d) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return Math.floor(s / 60) + " min ago";
  if (s < 86400) return Math.floor(s / 3600) + " h ago";
  if (s < 86400 * 7) return Math.floor(s / 86400) + " d ago";
  return d.toLocaleDateString();
}
function until(iso) {
  if (!iso) return "";
  const s = (new Date(iso) - Date.now()) / 1000;
  if (s <= 30) return "any moment";
  return "in " + Math.ceil(s / 60) + " min";
}
const SRC = { linkedin: "LinkedIn", wuzzuf: "Wuzzuf", remotive: "Remotive", jobicy: "Jobicy", remoteok: "RemoteOK", arbeitnow: "Arbeitnow", linkedin_post: "LinkedIn post", facebook_post: "Facebook post", pasted: "Added by you" };
const srcName = s => SRC[s] || s;
const scoreCls = n => n == null ? "" : n >= 75 ? "hi" : n >= 55 ? "mid" : "";
const isFresh = j => j.posted_at && !isNaN(new Date(j.posted_at)) && (Date.now() - new Date(j.posted_at)) < 3 * 3600e3;

let STATUS = null, SETTINGS = null;

/* ---------- router ---------- */
function show(view) {
  view = view || "overview";
  closeDrawer();
  $$(".view").forEach(v => v.hidden = v.id !== "view-" + view);
  $$("#nav a").forEach(a => a.classList.toggle("on", a.dataset.view === view));
  ({ overview: loadOverview, jobs: loadJobs, applications: loadApps, replies: loadReplies, settings: loadSettings })[view]?.();
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", () => {
  const h = location.hash.slice(1);
  if (h.startsWith("s-")) return; // settings anchors
  show(h);
});

/* ---------- status ---------- */
async function refreshStatus() {
  try { STATUS = await api("/status"); } catch { $("#engine-pill").innerHTML = `<span class="dot off"></span>App not responding`; return; }
  const e = STATUS.engine, c = STATUS.counts;
  let line, dot;
  if (e.running) { line = e.phase || "Working"; dot = "live"; }
  else if (e.paused) { line = "Paused"; dot = ""; }
  else if (e.online === false) { line = "Offline, waiting for internet"; dot = "off"; }
  else { line = e.next_run ? "Next search " + until(e.next_run) : "Starting the first search"; dot = "live"; }
  $("#engine-pill").innerHTML = `<span class="dot ${dot}"></span>${esc(line)}`;
  $("#engine-line").textContent = e.running ? e.phase + "…" :
    (e.paused ? "Automatic search is paused." : e.online === false ? "No internet right now. JobHunter resumes when you're back online." :
      `Searching automatically. Last search ${e.last_run ? ago(e.last_run) : "not yet"}${e.next_run ? ", next " + until(e.next_run) : ""}.`);
  $("#btn-pause").textContent = e.paused ? "Resume" : "Pause";
  $("#btn-run").disabled = e.running;
  $("#btn-run").textContent = e.running ? "Searching…" : "Search now";
  $("#n-jobs").textContent = c.ready + c.manual || "";
  $("#n-apps").textContent = c.applied || "";
  $("#n-replies").textContent = c.unseen_replies || "";
  for (const k of ["found", "matched", "applied", "replied"]) $("#p-" + k).textContent = c[k];
  $("#today-line").textContent = `${c.sent_today} of ${STATUS.daily_limit} emails sent today` + (c.ready ? `, ${c.ready} ready to send` : "") + (c.manual ? `, ${c.manual} to apply on the site` : "");
  renderSetup();
}

function renderSetup() {
  const s = STATUS.setup;
  const items = [
    ["Add the jobs you want", s.profile, "#s-target"],
    ["Upload your CV", s.cv, "#s-cv"],
    ["Connect Gmail", s.gmail, "#s-gmail"],
    ["Connect AI for tailored emails", s.ai, "#s-ai"],
  ];
  const need = items.filter(i => !i[1]).length;
  const box = $("#setup");
  box.hidden = !(need > 1 || !s.cv || !s.gmail);
  box.innerHTML = `<h2>Finish setting up to start applying</h2><ul>${items.map(([t, d, h]) =>
    `<li class="${d ? "done" : ""}"><a href="${h}" data-goto="${h}"><span class="tick"></span>${t}${h === "#s-ai" ? ' <span class="opt">optional</span>' : ""}</a></li>`).join("")}</ul>`;
  $$("[data-goto]", box).forEach(a => a.onclick = ev => { ev.preventDefault(); gotoSetting(a.dataset.goto); });
}
function gotoSetting(anchor) {
  location.hash = "settings";
  setTimeout(() => document.querySelector(anchor)?.scrollIntoView({ behavior: "smooth" }), 80);
}

/* ---------- overview ---------- */
async function loadOverview() {
  await refreshStatus();
  const [ready, manual, replies, runs, act] = await Promise.all([
    api("/jobs?status=ready&limit=8"), api("/jobs?status=apply_manually&limit=8"), api("/replies"), api("/runs"), api("/activity")]);
  const unseen = replies.filter(r => !r.seen && r.category !== "bounce");
  const needs = [
    ...unseen.slice(0, 6).map(r => ({ cls: "reply", ic: r.category === "interview" ? "Int" : "Re", t: `${r.from_name || r.from_addr} replied`, m: r.subject, when: r.received_at, go: () => { location.hash = "replies"; } })),
    ...ready.map(j => ({ cls: "ready", ic: j.score, t: `Ready to send: ${j.title}`, m: [j.company, j.emails[0]].filter(Boolean).join(", "), when: j.found_at, go: () => openJob(j.id) })),
    ...manual.slice(0, 6).map(j => ({ cls: "site", ic: j.score, t: j.title, m: `${j.company || srcName(j.source)}, apply on ${srcName(j.source)}`, when: j.posted_at && !isNaN(new Date(j.posted_at)) ? j.posted_at : j.found_at, go: () => openJob(j.id) })),
  ];
  const box = $("#needs");
  box.innerHTML = needs.length ? needs.map((n, i) => `<div class="item" data-i="${i}"><div class="ic ${n.cls}">${esc(n.ic)}</div><div class="body"><div class="t">${esc(n.t)}</div><div class="m">${esc(n.m)}</div></div><div class="when">${ago(n.when)}</div></div>`).join("")
    : `<div class="empty"><b>Nothing waiting on you</b>New replies and jobs you need to apply to on a website show up here.</div>`;
  $$(".item", box).forEach(el => el.onclick = () => needs[+el.dataset.i].go());

  $("#runs").innerHTML = runs.length ? runs.slice(0, 6).map(r => `<div class="run ${r.error ? "err" : ""}"><span>${r.finished_at ? ago(r.started_at) : "Running now"}</span><span>${r.error ? "Error: " + esc(r.error).slice(0, 60) : `${r.new} new, ${r.matched} matched, ${r.sent} sent`}</span></div>`).join("")
    : `<div class="empty">The first search starts a few seconds after JobHunter opens.</div>`;
  drawChart(act);
}

function drawChart(rows) {
  const W = 420, H = 120, pad = 18, n = rows.length, bw = (W - 8) / n;
  const max = Math.max(4, ...rows.map(r => r.found));
  const y = v => H - pad - (v / max) * (H - pad - 8);
  let bars = "";
  rows.forEach((r, i) => {
    const x = 4 + i * bw;
    bars += `<rect x="${x + 2}" y="${y(r.found)}" width="${bw - 4}" height="${H - pad - y(r.found)}" rx="2" fill="#C9D2F5"><title>${r.date}: ${r.found} found, ${r.sent} sent, ${r.replies} replies</title></rect>`;
    if (r.sent) bars += `<rect x="${x + bw * .25}" y="${y(r.sent)}" width="${bw * .5}" height="${H - pad - y(r.sent)}" rx="1.5" fill="var(--primary)"/>`;
    if (r.replies) bars += `<circle cx="${x + bw / 2}" cy="${y(r.sent) - 6}" r="3.5" fill="var(--signal)"/>`;
  });
  const d0 = new Date(rows[0].date), d1 = new Date(rows[n - 1].date);
  const f = d => d.toLocaleDateString(undefined, { day: "numeric", month: "short" });
  $("#chart").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Jobs found and emails sent per day"><line x1="4" x2="${W - 4}" y1="${H - pad}" y2="${H - pad}" stroke="var(--line)"/>${bars}<text x="4" y="${H - 3}" font-size="10" fill="var(--faint)">${f(d0)}</text><text x="${W - 4}" y="${H - 3}" font-size="10" fill="var(--faint)" text-anchor="end">Today</text></svg>`;
}

$("#btn-run").onclick = async () => { await api("/run-now", { method: "POST" }); toast("Searching now. Results appear as they come in."); setTimeout(refreshStatus, 800); };
$("#btn-pause").onclick = async () => { const r = await api("/pause", { method: "POST", body: { enabled: STATUS.engine.paused } }); STATUS.engine.paused = !r.enabled; toast(r.enabled ? "Automatic search resumed" : "Automatic search paused"); refreshStatus(); };

/* ---------- jobs ---------- */
let jobFilter = "ready,apply_manually,applied,duplicate";
$$("#job-filter button").forEach(b => b.onclick = () => { $$("#job-filter button").forEach(x => x.classList.remove("on")); b.classList.add("on"); jobFilter = b.dataset.f; loadJobs(); });
$("#job-source").onchange = () => loadJobs();
$("#job-work").onchange = () => loadJobs();
$("#job-where").onchange = () => loadJobs();
$$("a.stage[data-f]").forEach(a => a.onclick = () => { jobFilter = a.dataset.f; $$("#job-filter button").forEach(x => x.classList.toggle("on", x.dataset.f === jobFilter)); });
let qTimer; $("#job-q").oninput = () => { clearTimeout(qTimer); qTimer = setTimeout(loadJobs, 250); };

const STATUS_TAG = { ready: ["mail", "Ready to send"], apply_manually: ["fresh", "Apply on site"], applied: ["applied", "Applied"], skipped: ["bad", "Not a fit"], ignored: ["", "Hidden by you"], duplicate: ["", "Already emailed"], new: ["", "New"] };
const WORK = { remote: ["remote", "Remote"], hybrid: ["hybrid", "Hybrid"], onsite: ["onsite", "On-site"] };
function placeTag(j) {
  if (!j.place) return "";
  const cls = j.place_scope === "egypt" || j.place_scope === "remote_open" ? "eg" : j.place_scope === "unknown" ? "" : "away";
  return `<span class="tag ${cls}">${esc(j.place)}</span>`;
}
function whyLine(j) {
  if (!j.score_reason) return "";
  if (j.status === "skipped") return `<div class="why bad">Why not: ${esc(j.score_reason)}</div>`;
  if (j.status === "applied") return `<div class="why good">${esc(j.score_reason)}</div>`;
  return `<div class="why">${esc(j.score_reason)}</div>`;
}
function filterQS() {
  return `q=${encodeURIComponent($("#job-q").value.trim())}&source=${$("#job-source").value}&work=${$("#job-work").value}&where=${$("#job-where").value}`;
}
async function loadCounts() {
  try {
    const c = await api("/jobs/counts?" + filterQS());
    $$("#job-filter button").forEach(b => {
      const keys = b.dataset.f ? b.dataset.f.split(",") : Object.keys(c);
      const n = keys.reduce((a, k) => a + (c[k] || 0), 0);
      b.innerHTML = `${b.dataset.label || (b.dataset.label = b.textContent)}<span class="c">${n}</span>`;
    });
  } catch { }
}

async function loadJobs() {
  loadCounts();
  const list = await api(`/jobs?status=${jobFilter}&${filterQS()}`);
  const box = $("#jobs-list");
  if (!list.length) {
    box.innerHTML = `<div class="empty"><b>No jobs here yet</b>${STATUS && STATUS.counts.found ? "Try another filter." : "JobHunter is searching. Matching jobs appear here within a few minutes."}</div>`;
    return;
  }
  box.innerHTML = list.map(j => {
    const [tc, tl] = STATUS_TAG[j.status] || ["", j.status];
    return `<div class="jrow" data-id="${j.id}" tabindex="0">
      <div class="score ${scoreCls(j.score)}" title="Fit score">${j.score ?? "–"}</div>
      <div><div class="t">${esc(j.title)}</div>
        <div class="m"><span>${esc(j.company || "")}</span><span>${srcName(j.source)}</span><span>${ago(j.posted_at && !isNaN(new Date(j.posted_at)) ? j.posted_at : j.found_at) || esc(j.posted_at)}</span></div>
        ${whyLine(j)}</div>
      <div class="tags">${WORK[j.work_mode] ? `<span class="tag ${WORK[j.work_mode][0]}">${WORK[j.work_mode][1]}</span>` : ""}${placeTag(j)}${isFresh(j) ? '<span class="tag fresh">New today</span>' : ""}${j.emails.length ? '<span class="tag mail">Has email</span>' : ""}<span class="tag ${tc}">${tl}</span></div>
    </div>`;
  }).join("");
  $$(".jrow", box).forEach(r => { r.onclick = () => openJob(+r.dataset.id); r.onkeydown = e => e.key === "Enter" && openJob(+r.dataset.id); });
}

function closeDrawer() { $("#drawer").hidden = true; $("#scrim").hidden = true; }
$("#scrim").onclick = closeDrawer;
document.addEventListener("keydown", e => e.key === "Escape" && closeDrawer());

function statusBox(j, sent) {
  const src = srcName(j.source);
  const map = {
    ready: ["ready", "Ready to send", `It fits you and the post has an email (${esc(j.emails[0] || "")}). ${STATUS && STATUS.mode === "auto" ? "JobHunter sends it automatically on the next round, unless test mode is on or today's limit is reached." : "It's waiting for you: press <b>Review and send email</b> to check it and send it."}`],
    apply_manually: j.source.endsWith("_post")
      ? ["manual", "Apply by message", `It fits you, but the post has no email. It asks you to apply by message or comment: open the author's profile, send your CV, then press "Mark as applied".`]
      : ["manual", "Apply on the website", `It fits you, but the post has no email to send to. Open it on ${src}, apply there, then press "Mark as applied".`],
    applied: ["applied", "Applied", sent.length ? `Sent ${sent.map(a => a.method === "manual" ? "on the website" : "by email to " + esc(a.to_email)).join(", ")} ${ago(sent[0].sent_at)}.` : "Marked as applied."],
    skipped: ["skip", "Not a fit", `Why: ${esc(j.score_reason || "low match")}. JobHunter won't apply to it.`],
    duplicate: ["", "Already emailed", "You already emailed this address in the last 30 days, so it wasn't sent again."],
    ignored: ["", "Hidden by you", "You marked this one as not for you."],
  };
  const m = map[j.status]; if (!m) return "";
  return `<div class="status-box ${m[0]}"><b>${m[1]}</b>${m[2]}</div>`;
}

async function openJob(id) {
  const j = await api("/jobs/" + id);
  const d = $("#drawer");
  const sent = j.applications.filter(a => a.status !== "failed");
  d.innerHTML = `
    <button class="dr-close" aria-label="Close">×</button>
    <div class="dr-head"><h2>${esc(j.title)}</h2>
      <div class="m"><span>${esc(j.company)}</span>${j.location ? `<span>${esc(j.location)}</span>` : ""}<span>${srcName(j.source)}</span><span>Found ${ago(j.found_at)}</span></div></div>
    <div class="dr-body">
      ${statusBox(j, sent)}
      <div class="why"><b>Fit ${j.score ?? "–"}/100.</b> ${esc(j.score_reason || "")}</div>
      <p class="m" style="color:var(--muted)">${WORK[j.work_mode] ? WORK[j.work_mode][1] + ", " : ""}${esc(j.place || "")}</p>
      ${j.emails.length ? `<p><b>Email in post:</b> ${j.emails.map(esc).join(", ")}</p>` : `<p class="hint">No email in this post. Apply on ${srcName(j.source)}, then mark it as applied.</p>`}
      ${sent.length ? `<p><b>Applied:</b> ${sent.map(a => `${a.method === "manual" ? "on the website" : "emailed " + esc(a.to_email)} ${ago(a.sent_at)}${a.status === "test" ? " (test mode)" : ""}`).join("; ")}</p>` : ""}
      ${j.applications.filter(a => a.status === "failed").map(a => `<p class="tag bad">Last send failed: ${esc(a.error)}</p>`).join("")}
      <div id="compose-slot"></div>
      <h3>Job description</h3>
      <div class="desc">${esc(j.description || "No description captured. Open the job page to read it.")}</div>
    </div>
    <div class="dr-foot">
      ${j.emails.length ? `<button class="btn primary" id="dr-write">${sent.length ? "Email again" : "Review and send email"}</button>` : ""}
      ${j.url ? `<a class="btn ${j.emails.length ? "ghost" : "primary"}" href="${esc(j.url)}" target="_blank" rel="noopener">${j.source.endsWith("_post") && !j.url.includes("/feed/update/") ? "Open author's profile" : "Open job page"}</a>` : ""}
      ${j.status !== "applied" ? `<button class="btn ghost" id="dr-mark">Mark as applied</button>` : ""}
      ${!["ignored", "applied"].includes(j.status) ? `<button class="btn ghost" id="dr-ignore">Not for me</button>` : ""}
    </div>`;
  d.hidden = false; $("#scrim").hidden = false;
  $(".dr-close", d).onclick = closeDrawer;
  $(".dr-close", d).focus();
  $("#dr-mark", d) && ($("#dr-mark", d).onclick = async () => { await api(`/jobs/${id}/mark-applied`, { method: "POST" }); toast("Marked as applied"); closeDrawer(); loadJobs(); refreshStatus(); });
  $("#dr-ignore", d) && ($("#dr-ignore", d).onclick = async () => { await api(`/jobs/${id}/ignore`, { method: "POST" }); toast("Hidden from your matches"); closeDrawer(); loadJobs(); });
  $("#dr-write", d) && ($("#dr-write", d).onclick = async (ev) => {
    ev.target.disabled = true; ev.target.textContent = "Writing email…";
    try {
      const dr = await api(`/jobs/${id}/draft`, { method: "POST" });
      $("#compose-slot").innerHTML = `<div class="compose"><h3>Your email</h3>
        <label>To<input id="c-to" value="${esc(dr.to)}"></label>
        <label>Subject<input id="c-sub" value="${esc(dr.subject)}"></label>
        <label>Message <span class="opt">your CV is attached automatically</span><textarea id="c-body">${esc(dr.body)}</textarea></label>
        <div class="actions left"><button class="btn primary" id="c-send">Send email</button></div></div>`;
      ev.target.hidden = true;
      $("#c-send").onclick = async (e2) => {
        e2.target.disabled = true; e2.target.textContent = "Sending…";
        try {
          await api(`/jobs/${id}/send`, { method: "POST", body: { to: $("#c-to").value, subject: $("#c-sub").value, body: $("#c-body").value } });
          toast("Email sent"); closeDrawer(); loadJobs(); refreshStatus();
        } catch (err) { toast(err.message, true); e2.target.disabled = false; e2.target.textContent = "Send email"; }
      };
    } catch (err) { toast(err.message, true); ev.target.disabled = false; ev.target.textContent = "Review and send email"; }
  });
}

$("#btn-paste").onclick = () => { $("#paste-text").value = ""; $("#paste-url").value = ""; $("#paste-dlg").showModal(); };
$("#paste-go").onclick = async (e) => {
  e.preventDefault();
  try {
    const j = await api("/jobs/paste", { method: "POST", body: { text: $("#paste-text").value, url: $("#paste-url").value } });
    $("#paste-dlg").close();
    toast(j.emails.length ? `Added. Found ${j.emails[0]}` : "Added, but no email was found in the post");
    loadJobs(); openJob(j.id);
  } catch (err) { toast(err.message, true); }
};

/* ---------- applications ---------- */
const APP_TAG = { sent: ["", "Sent"], replied: ["reply", "Replied"], bounced: ["bad", "Bounced"], failed: ["bad", "Failed"], test: ["", "Test only"] };
async function loadApps() {
  const rows = await api("/applications");
  const t = $("#apps-table");
  if (!rows.length) { t.innerHTML = `<tr><td><div class="empty"><b>No applications yet</b>Once Gmail and your CV are set up, emails JobHunter sends show up here.</div></td></tr>`; return; }
  t.innerHTML = `<thead><tr><th>Job</th><th>Sent to</th><th>When</th><th>Status</th></tr></thead><tbody>` + rows.map(a => {
    const [c, l] = APP_TAG[a.status] || ["", a.status];
    return `<tr data-job="${a.job_id}" style="cursor:pointer"><td><b>${esc(a.title || "")}</b><div class="m">${esc(a.company || "")} on ${srcName(a.source)}</div></td>
      <td>${a.method === "manual" ? '<span class="m">Applied on the website</span>' : esc(a.to_email)}${a.error ? `<div class="m" style="color:var(--bad)">${esc(a.error).slice(0, 120)}</div>` : ""}</td>
      <td class="m">${ago(a.sent_at)}</td><td><span class="tag ${c}">${l}</span></td></tr>`;
  }).join("") + "</tbody>";
  $$("tr[data-job]", t).forEach(r => r.onclick = () => openJob(+r.dataset.job));
}

/* ---------- replies ---------- */
const CAT = { interview: ["fresh", "Interview / next step"], rejection: ["", "Not moving forward"], question: ["mail", "Question for you"], "auto-reply": ["", "Automatic reply"], bounce: ["bad", "Email bounced"], other: ["mail", "Reply"] };
async function loadReplies() {
  const rows = await api("/replies");
  const box = $("#replies-list");
  if (!STATUS?.setup.gmail) $("#replies-sub").textContent = "Connect Gmail in Settings so JobHunter can watch for replies.";
  if (!rows.length) { box.innerHTML = `<div class="panel"><div class="empty"><b>No replies yet</b>JobHunter checks your inbox every 10 minutes and tells you when a company answers.</div></div>`; return; }
  box.innerHTML = rows.map(r => {
    const [c, l] = CAT[r.category] || CAT.other;
    return `<div class="reply-card ${r.seen ? "" : "unseen"}" data-id="${r.id}">
      <div class="from">${esc(r.from_name || r.from_addr)} <span class="m" style="font-weight:400;color:var(--muted)">${esc(r.from_name ? r.from_addr : "")}</span></div>
      <div class="when m" style="color:var(--faint)">${ago(r.received_at)}</div>
      <div class="subj">${esc(r.subject)}</div>
      <div class="snip">${esc(r.snippet)}</div>
      <div class="foot"><span class="tag ${c}">${l}</span><span>About: ${esc(r.title || "")}${r.company ? " at " + esc(r.company) : ""}</span>
        <a style="margin-left:auto" href="https://mail.google.com/mail/u/0/#search/${encodeURIComponent('rfc822msgid:' + (r.msg_id || '').replace(/[<>]/g, ''))}" target="_blank" rel="noopener">Open in Gmail</a></div>
    </div>`;
  }).join("");
  // mark as seen once viewed
  rows.filter(r => !r.seen).forEach(r => api(`/replies/${r.id}/seen`, { method: "POST" }));
  setTimeout(refreshStatus, 600);
}
$("#btn-check-replies").onclick = async (e) => {
  e.target.disabled = true;
  try { const r = await api("/check-replies", { method: "POST" }); toast(r.new ? `${r.new} new repl${r.new > 1 ? "ies" : "y"}` : "No new replies"); loadReplies(); }
  catch (err) { toast(err.message, true); } finally { e.target.disabled = false; }
};

/* ---------- settings ---------- */
let roles = [];
function renderRoles() {
  $("#roles-chips").innerHTML = roles.map((r, i) => `<span class="chip">${esc(r)}<button type="button" aria-label="Remove ${esc(r)}" data-i="${i}">×</button></span>`).join("");
  $$("#roles-chips button").forEach(b => b.onclick = () => { roles.splice(+b.dataset.i, 1); renderRoles(); });
}
$("#role-input").onkeydown = e => {
  if (e.key === "Enter" || e.key === ",") {
    e.preventDefault();
    const v = e.target.value.trim().replace(/,$/, "");
    if (v && !roles.includes(v)) { roles.push(v); renderRoles(); }
    e.target.value = "";
  }
};

async function loadSettings() {
  SETTINGS = await api("/settings");
  const s = SETTINGS, p = s.profile;
  roles = [...(p.roles || [])]; renderRoles();
  $("#f-prompt").value = p.prompt || ""; $("#f-location").value = p.location || ""; $("#f-seniority").value = p.seniority || "any";
  $("#f-remote").checked = !!p.remote_ok; $("#f-maxyears").value = p.max_years ?? 5; $("#f-keywords").value = p.keywords || ""; $("#f-exclude").value = p.exclude || "";
  $("#f-name").value = p.full_name || ""; $("#f-headline").value = p.headline || ""; $("#f-phone").value = p.phone || ""; $("#f-links").value = p.links || "";
  // cv
  const drop = $("#cv-drop");
  drop.classList.toggle("has", !!s.cv.filename);
  $("#cv-label").textContent = s.cv.filename ? `${s.cv.filename} (uploaded ${ago(s.cv.uploaded_at)}). Drop a new file to replace it.` : "Drop your CV here or click to choose (PDF or Word)";
  $("#cv-skills").innerHTML = (s.cv.skills || []).map(k => `<span class="chip">${esc(k)}</span>`).join("");
  // gmail
  $("#gmail-connected").hidden = !s.gmail.connected; $("#gmail-form").hidden = !!s.gmail.connected;
  $("#gmail-addr").textContent = s.gmail.address;
  // sources
  $$("[data-src]").forEach(i => i.checked = !!s.sources[i.dataset.src]);
  // social
  $("#f-li-posts").checked = !!s.social.linkedin_posts; $("#f-fb-posts").checked = !!s.social.facebook_posts;
  $("#f-groups").value = (s.social.groups || []).join("\n"); $("#f-show-browser").checked = !!s.social.show_browser;
  setSocialState();
  // automation
  const a = s.automation;
  $("#a-enabled").checked = !!a.enabled; $("#a-interval").value = String(a.interval_min); $("#a-limit").value = a.daily_limit;
  $("#a-score").value = a.min_score; $("#a-score-out").textContent = a.min_score;
  $$("input[name=mode]").forEach(r => r.checked = r.value === a.mode);
  $("#a-notify").checked = a.notify !== false; $("#a-dry").checked = !!a.dry_run;
  // template
  $("#t-subject").value = s.template.subject; $("#t-body").value = s.template.body;
  // ai
  $("#ai-provider").value = s.ai.provider; $("#ai-model").value = s.ai.model || "";
  $("#ai-key").placeholder = s.ai.has_key ? "Saved. Paste a new key to change it" : "Paste your API key";
  loadLog();
}
function setSocialState() {
  const st = STATUS?.social || {};
  $("#li-state").textContent = st.linkedin ? "Signed in" : "Not signed in"; $("#li-state").classList.toggle("on", !!st.linkedin);
  $("#fb-state").textContent = st.facebook ? "Signed in" : "Not signed in"; $("#fb-state").classList.toggle("on", !!st.facebook);
  const stop = $("#social-stopped");
  stop.hidden = !st.stopped_reason; stop.textContent = st.stopped_reason || "";
  const lr = (st.last_runs || []).map(x => ago(x));
  $("#social-last").textContent = lr.length ? `Last read: ${lr.reverse().join(", ")}` : "Posts haven't been read yet.";
  $$("[data-login]").forEach(b => { b.textContent = st[b.dataset.login] ? "Sign in again" : "Sign in"; b.disabled = !!st.login_in_progress; });
}
async function loadLog() {
  const rows = await api("/logs?limit=150");
  $("#log").innerHTML = rows.map(r => `<div><span class="ts">${new Date(r.ts).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}</span><span class="${r.level}-l">${esc(r.msg)}</span></div>`).join("") || `<div><span></span><span>Nothing yet.</span></div>`;
}

async function saveSettings(part, msg = "Saved") {
  try { SETTINGS = await api("/settings", { method: "PUT", body: part }); toast(msg); refreshStatus(); return true; }
  catch (e) { toast(e.message, true); return false; }
}

$("#s-target").onsubmit = e => {
  e.preventDefault();
  const pending = $("#role-input").value.trim(); if (pending && !roles.includes(pending)) { roles.push(pending); $("#role-input").value = ""; renderRoles(); }
  if (!roles.length) return toast("Add at least one job title", true);
  saveSettings({ profile: { roles, prompt: $("#f-prompt").value, location: $("#f-location").value, seniority: $("#f-seniority").value, remote_ok: $("#f-remote").checked, max_years: +$("#f-maxyears").value || 5, keywords: $("#f-keywords").value, exclude: $("#f-exclude").value, full_name: $("#f-name").value, headline: $("#f-headline").value, phone: $("#f-phone").value, links: $("#f-links").value } });
};
$("#btn-ai-roles").onclick = async e => {
  const text = $("#f-prompt").value.trim(); if (!text) return toast("Describe the job you want first", true);
  e.target.disabled = true;
  try {
    const r = await api("/ai/roles", { method: "POST", body: { prompt: text } });
    (r.roles || []).forEach(x => !roles.includes(x) && roles.push(x)); renderRoles();
    if (r.location) $("#f-location").value = r.location;
    if (r.keywords?.length) $("#f-keywords").value = r.keywords.join(", ");
    if (r.exclude?.length) $("#f-exclude").value = r.exclude.join(", ");
    toast("Job titles added. Review them and save.");
  } catch (err) { toast(err.message, true); } finally { e.target.disabled = false; }
};

// CV upload
const drop = $("#cv-drop");
["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", e => e.dataTransfer.files[0] && uploadCV(e.dataTransfer.files[0]));
$("#cv-file").onchange = e => e.target.files[0] && uploadCV(e.target.files[0]);
async function uploadCV(file) {
  const fd = new FormData(); fd.append("file", file);
  $("#cv-label").textContent = "Reading your CV…";
  try { await api("/cv", { method: "POST", body: fd }); toast("CV uploaded"); loadSettings(); refreshStatus(); }
  catch (e) { toast(e.message, true); loadSettings(); }
}

// Gmail
$("#gmail-form").onsubmit = async e => {
  e.preventDefault();
  const b = $("button[type=submit]", e.target); b.disabled = true; b.textContent = "Checking with Gmail…";
  try { await api("/gmail/connect", { method: "POST", body: { address: $("#g-addr").value, app_password: $("#g-pass").value } }); $("#g-pass").value = ""; toast("Gmail connected"); loadSettings(); refreshStatus(); }
  catch (err) { toast(err.message, true); } finally { b.disabled = false; b.textContent = "Connect Gmail"; }
};
$("#btn-gmail-test").onclick = async e => {
  e.target.disabled = true;
  try { const r = await api("/gmail/test", { method: "POST" }); toast("Test email sent to " + r.to); } catch (err) { toast(err.message, true); } finally { e.target.disabled = false; }
};
$("#btn-gmail-disc").onclick = async () => { if (!confirm("Disconnect Gmail? JobHunter will stop sending and reading replies.")) return; await api("/gmail/disconnect", { method: "POST" }); toast("Gmail disconnected"); loadSettings(); refreshStatus(); };

$("#s-sites").onsubmit = e => { e.preventDefault(); const src = {}; $$("[data-src]").forEach(i => src[i.dataset.src] = i.checked); saveSettings({ sources: src }); };

$("#s-posts").onsubmit = e => {
  e.preventDefault();
  saveSettings({ social: { linkedin_posts: $("#f-li-posts").checked, facebook_posts: $("#f-fb-posts").checked, show_browser: $("#f-show-browser").checked, groups: $("#f-groups").value.split(/\n+/).map(x => x.trim()).filter(Boolean) } });
};
$$("[data-login]").forEach(b => b.onclick = async () => {
  try { await api(`/social/${b.dataset.login}/login`, { method: "POST" }); toast("A browser window opened. Sign in there, then close it."); pollSocial(); }
  catch (err) { toast(err.message, true); }
});
function pollSocial() {
  let n = 0;
  const t = setInterval(async () => { await refreshStatus(); setSocialState(); if (!STATUS.social.login_in_progress || ++n > 300) { clearInterval(t); if (STATUS.social.linkedin || STATUS.social.facebook) toast("Sign-in saved"); } }, 2000);
}

$("#btn-read-posts").onclick = async e => {
  e.target.disabled = true;
  try { await api("/social/read-now", { method: "POST" }); toast("Reading posts now. Results show up in Jobs in a few minutes."); }
  catch (err) { toast(err.message, true); } finally { e.target.disabled = false; }
};
$("#a-score").oninput = e => $("#a-score-out").textContent = e.target.value;
$("#s-auto").onsubmit = e => {
  e.preventDefault();
  saveSettings({ automation: { enabled: $("#a-enabled").checked, interval_min: +$("#a-interval").value, daily_limit: +$("#a-limit").value || 15, min_score: +$("#a-score").value, mode: $("input[name=mode]:checked")?.value || "auto", notify: $("#a-notify").checked, dry_run: $("#a-dry").checked } });
};
$("#s-email").onsubmit = e => { e.preventDefault(); saveSettings({ template: { subject: $("#t-subject").value, body: $("#t-body").value } }); };
$("#s-ai").onsubmit = async e => {
  e.preventDefault();
  const ai = { provider: $("#ai-provider").value, model: $("#ai-model").value.trim() };
  if ($("#ai-key").value.trim()) ai.key = $("#ai-key").value.trim();
  if (await saveSettings({ ai })) { $("#ai-key").value = ""; loadSettings(); }
};
$("#btn-ai-test").onclick = async e => {
  const b = e.target, st = $("#ai-status");
  b.disabled = true; b.textContent = "Testing…";
  st.className = "ai-status"; st.textContent = "Talking to the AI, this can take up to a minute";
  try {
    const r = await api("/ai/test", { method: "POST" });
    st.className = "ai-status ok"; st.textContent = "AI is working" + (r.model ? ` (${r.model})` : "");
  } catch (err) { st.className = "ai-status bad"; st.textContent = err.message; }
  finally { b.disabled = false; b.textContent = "Test"; }
};
$$("#toc a").forEach(a => a.onclick = ev => { ev.preventDefault(); document.querySelector(a.getAttribute("href")).scrollIntoView({ behavior: "smooth" }); });

/* ---------- boot ---------- */
show(location.hash.slice(1) || "overview");
setInterval(() => {
  refreshStatus();
  if (!$("#view-overview").hidden && !document.hidden) loadOverview();
}, 15000);
