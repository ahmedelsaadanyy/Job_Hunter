/* JobHunter UI - vanilla JS, no build step */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/* ---------- theme + language (UI only: reports and emails stay as-is) ---------- */
const STR = {
en: {
  "nav.overview": "Overview", "nav.jobs": "Jobs", "nav.apps": "Applications", "nav.replies": "Replies", "nav.settings": "Settings",
  "ov.title": "Overview", "ov.pause": "Pause", "ov.resume": "Resume", "ov.search": "Search now", "ov.searching": "Searching…",
  "pipe.found": "Jobs found, all saved", "pipe.matched": "Match your CV", "pipe.applied": "Applied", "pipe.replied": "Companies replied",
  "needs.title": "Needs you", "chart.title": "Last 14 days", "legend.found": "Found", "legend.sent": "Sent", "legend.replies": "Replies", "runs.title": "Recent searches",
  "jobs.title": "Jobs", "jobs.sub": "Every job JobHunter found is saved here. Best matches first.", "jobs.add": "Add a post",
  "f.matches": "Matches", "f.ready": "Ready to send", "f.manual": "Apply on site", "f.applied": "Applied", "f.notfit": "Not a fit", "f.all": "All",
  "work.any": "Any work type", "work.remote": "Remote", "work.hybrid": "Hybrid", "work.onsite": "On-site",
  "where.any": "Anywhere", "where.egypt": "In Egypt", "where.egypt_remote": "Egypt or remote", "where.remote_open": "Remote, open to Egypt", "where.abroad": "Outside Egypt",
  "src.all": "All sources", "search.ph": "Search title or company",
  "apps.title": "Applications", "apps.sub": "Every email sent and every job you marked as applied.",
  "replies.title": "Replies", "replies.sub": "Answers from companies, read from your Gmail inbox.", "replies.check": "Check inbox now",
  "set.title": "Settings", "set.sub": "Everything stays on this laptop. Passwords go to Windows Credential Manager.",
  "toc.target": "What you're looking for", "toc.cv": "Your CV", "toc.gmail": "Gmail", "toc.sites": "Job sites", "toc.posts": "Hiring posts", "toc.auto": "Automation", "toc.email": "Email template", "toc.ai": "AI writing", "toc.log": "Activity log",
  "set.target": "What you're looking for", "set.aiRoles": "Turn this into job titles with AI",
  "set.cv": "Your CV", "set.cvHint": "Attached to every application email and used to judge which jobs fit you.",
  "set.sites": "Job sites", "set.sitesHint": "Searched without logging in, so your accounts are never touched.",
  "set.posts": "Hiring posts", "set.postsHint": "Reads new \"we're hiring\" posts on Facebook groups and LinkedIn, pulls the email out of the post and applies. You sign in yourself in a separate window; JobHunter never sees your password.",
  "set.auto": "Automation", "set.email": "Email template", "set.ai": "AI writing", "set.optional": "optional", "set.log": "Activity log",
  "set.connectGmail": "Connect Gmail", "set.gmailTest": "Send a test email to myself", "set.gmailDisc": "Disconnect", "set.readPosts": "Read posts now",
  "act.save": "Save", "act.cancel": "Cancel", "act.test": "Test",
  "paste.title": "Add a job post", "paste.hint": "Paste a post from anywhere (WhatsApp, Telegram, a group). JobHunter pulls out the email and scores it.", "paste.add": "Add post",
  "theme.dark": "Dark mode", "theme.light": "Light mode", "lang.name": "عربي",
  "time.now": "just now", "time.min": "min ago", "time.h": "h ago", "time.d": "d ago", "time.moment": "any moment", "time.inMin": "in {n} min",
  "st.starting": "Starting…", "st.paused": "Paused", "st.offline": "Offline, waiting for internet", "st.firstSearch": "Starting the first search", "st.preparing": "Getting ready to work…",
  "st.auto": "Automatic search is paused.", "st.noNet": "No internet right now. JobHunter resumes when you're back online.",
  "st.lastNever": "not yet", "st.last": "Last search {x}", "st.next": "next {x}", "st.autoSearch": "Searching automatically. {x}.",
  "st.sentToday": "{n} of {l} emails sent today", "st.ready": "{n} ready to send", "st.manual": "{n} to apply on the site",
  "setup.title": "Finish setting up to start applying", "setup.profile": "Add the jobs you want", "setup.cv": "Upload your CV", "setup.gmail": "Connect Gmail", "setup.ai": "Connect AI for tailored emails",
  "needs.emptyT": "Nothing waiting on you", "needs.emptyS": "New replies and jobs you need to apply to on a website show up here.",
  "runs.empty": "The first search starts a few seconds after JobHunter opens.", "runs.now": "Running now", "runs.err": "Error: ",
  "jobs.emptyT": "No jobs here yet", "jobs.emptyNone": "JobHunter is searching. Matching jobs appear here within a few minutes.", "jobs.emptyFilter": "Try another filter.",
  "tag.ready": "Ready to send", "tag.manual": "Apply on site", "tag.applied": "Applied", "tag.skipped": "Not a fit", "tag.ignored": "Hidden by you", "tag.duplicate": "Already emailed", "tag.new": "New",
  "tag.sent": "Sent", "tag.replied": "Replied", "tag.bounced": "Bounced", "tag.failed": "Failed", "tag.test": "Test only",
  "cat.interview": "Interview / next step", "cat.rejection": "Not moving forward", "cat.question": "Question for you", "cat.autoreply": "Automatic reply", "cat.bounce": "Email bounced", "cat.other": "Reply",
  "workTag.remote": "Remote", "workTag.hybrid": "Hybrid", "workTag.onsite": "On-site",
  "mailTag": "Has email", "freshTag": "New today", "whyNot": "Why not: ",
  "apps.emptyT": "No applications yet", "apps.emptyS": "Once Gmail and your CV are set up, emails JobHunter sends show up here.",
  "apps.manual": "Applied on the website", "apps.job": "Job", "apps.to": "Sent to", "apps.when": "When", "apps.status": "Status",
  "replies.emptyT": "No replies yet", "replies.emptyS": "JobHunter checks your inbox every 10 minutes and tells you when a company answers.",
  "replies.gmail": "Connect Gmail in Settings so JobHunter can watch for replies.", "replies.about": "About: ", "replies.openGmail": "Open in Gmail",
  "dr.review": "Review and send email", "dr.again": "Email again", "dr.writing": "Writing email…", "dr.openJob": "Open job page", "dr.openAuthor": "Open author's profile",
  "dr.mark": "Mark as applied", "dr.notme": "Not for me", "dr.close": "Close", "dr.fit": "Fit {n}/100.", "dr.emailIn": "Email in post:", "dr.noEmail": "No email in this post. Apply on {s}, then mark it as applied.",
  "dr.applied": "Applied:", "dr.testMode": " (test mode)", "dr.sendFail": "Last send failed: ", "dr.jobDesc": "Job description", "dr.noDesc": "No description captured. Open the job page to read it.",
  "dr.yourMail": "Your email", "dr.to": "To", "dr.subject": "Subject", "dr.message": "Message", "dr.cvNote": "your CV is attached automatically", "dr.send": "Send email", "dr.sending": "Sending…",
  "dr.sentByMail": "emailed {e} {w}", "dr.onSite": "on the website", "dr.sent": "Sent {x}", "dr.markedApplied": "Marked as applied.",
  "sb.readyT": "Ready to send", "sb.readyA": "It fits you and the post has an email ({e}). {x}",
  "sb.readyAuto": "JobHunter sends it automatically on the next round, unless test mode is on or today's limit is reached.",
  "sb.readyReview": "It's waiting for you: press Review and send email to check it and send it.",
  "sb.manualT": "Apply on the website", "sb.manualMsgT": "Apply by message",
  "sb.manualA": "It fits you, but the post has no email to send to. Open it on {s}, apply there, then press \"Mark as applied\".",
  "sb.manualMsg": "It fits you, but the post has no email. It asks you to apply by message or comment: open the author's profile, send your CV, then press \"Mark as applied\".",
  "sb.appliedT": "Applied", "sb.skipT": "Not a fit", "sb.skipB": "Why: {x}. JobHunter won't apply to it.",
  "sb.dupT": "Already emailed", "sb.dupB": "You already emailed this address in the last 30 days, so it wasn't sent again.",
  "sb.hideT": "Hidden by you", "sb.hideB": "You marked this one as not for you.",
  "toast.searching": "Searching now. Results appear as they come in.", "toast.resumed": "Automatic search resumed", "toast.paused": "Automatic search paused",
  "toast.marked": "Marked as applied", "toast.hidden": "Hidden from your matches", "toast.sent": "Email sent",
  "toast.added": "Added. Found {e}", "toast.addedNoMail": "Added, but no email was found in the post",
  "toast.newReplies": "{n} new {x}", "toast.reply1": "reply", "toast.replyN": "replies", "toast.noReplies": "No new replies",
  "toast.titlesAdded": "Job titles added. Review them and save.", "toast.needTitle": "Add at least one job title", "toast.describe": "Describe the job you want first",
  "toast.cvUp": "CV uploaded", "toast.gmailOk": "Gmail connected", "toast.gmailOff": "Gmail disconnected", "toast.gmailTest": "Test email sent to ",
  "toast.reading": "Reading posts now. Results show up in Jobs in a few minutes.", "toast.savedLogin": "Sign-in saved",
  "toast.disc": "Disconnect Gmail? JobHunter will stop sending and reading replies.", "toast.checking": "Checking with Gmail…", "toast.connectBtn": "Connect Gmail", "toast.testing": "Testing…",
  "toast.aiTalk": "Talking to the AI, this can take up to a minute", "toast.aiOk": "AI is working", "toast.saved": "Saved",
  "soc.in": "Signed in", "soc.out": "Not signed in", "soc.again": "Sign in again", "soc.signin": "Sign in",
  "cv.reading": "Reading your CV…", "log.nothing": "Nothing yet.",
  "chart.today": "Today",
  "posts.warn": "Facebook and LinkedIn can limit accounts that look automated. To stay safe, posts are read only twice a day (between 10 AM and 10 PM, at least 5 hours apart), two pages at a time. If a site asks for a security check, JobHunter turns post reading off by itself.",
  "posts.li": "LinkedIn posts", "posts.fb": "Facebook groups", "posts.groups": "Facebook groups to watch",
  "posts.groupsHint": "one link per line, you must be a member", "posts.show": "Show the browser window while it reads",
  "posts.last": "Last read:", "posts.none": "Posts haven't been read yet.",
  "posts.opened": "A browser window opened. Sign in there, then close it.",
  "auto.enabled": "Search automatically while this laptop is on", "auto.every": "Search every",
  "auto.m10": "10 minutes", "auto.m15": "15 minutes", "auto.m20": "20 minutes", "auto.m30": "30 minutes", "auto.h1": "1 hour",
  "auto.limit": "Max emails per day", "auto.score": "Only jobs scoring at least",
  "auto.when": "When a matching job has an email", "auto.send": "Send my application automatically",
  "auto.review": "Prepare it and wait for me to approve",
  "auto.notify": "Windows notifications for new jobs and replies",
  "auto.dry": "Test mode: write the emails but don't send them",
  "ai.hint": "With an API key, JobHunter writes a tailored email for every job and judges fit more accurately. Gemini has a free tier (get a key at aistudio.google.com).",
  "ai.provider": "Provider", "ai.off": "Off", "ai.model": "Model", "ai.blank": "blank = default",
  "ai.key": "API key", "ai.keyNew": "Paste your API key", "ai.keySaved": "Saved. Paste a new key to change it", "ai.pasteChange": "Paste to change",
  "tgt.titles": "Job titles to search", "tgt.titlesPh": "Type a title and press Enter, e.g. Backend Developer",
  "tgt.desc": "Describe it in your own words", "tgt.descPh": "e.g. Frontend roles with React or Next.js, in Cairo or remote, not senior",
  "tgt.location": "Location", "tgt.seniority": "Seniority",
  "tgt.any": "Any", "tgt.junior": "Junior", "tgt.mid": "Mid-level", "tgt.senior": "Senior",
  "tgt.maxyears": "Max years of experience a job can ask for", "tgt.remote": "Include remote jobs",
  "tgt.must": "Must-have skills", "tgt.comma": "comma separated", "tgt.skip": "Skip jobs that mention",
  "tgt.about": "About you", "tgt.used": "used in emails",
  "tgt.full": "Full name", "tgt.headline": "One-line headline", "tgt.phone": "Phone", "tgt.links": "Links",
  "gmail.as": "Connected as",
  "gmail.s1": "Turn on 2-Step Verification for your Google account.",
  "gmail.s2": "Open <a href=\"https://myaccount.google.com/apppasswords\" target=\"_blank\" rel=\"noopener\">myaccount.google.com/apppasswords</a>, create one named \"JobHunter\", and copy the 16 letters.",
  "gmail.s3": "Paste it below. JobHunter uses it to send applications and read replies, nothing else.",
  "gmail.addr": "Gmail address", "gmail.pass": "App password",
  "sites.liD": "Newest jobs first, including ones with an applicant limit", "sites.wzD": "Egypt's biggest job board",
  "sites.remoteD": "Remote jobs worldwide", "sites.roD": "Remote jobs, mostly senior", "sites.arD": "Europe, many with visa sponsorship",
  "mail.hint": "Used when AI writing is off. Placeholders: {title} {company} {name} {headline} {skills} {phone} {links}",
  "mail.subject": "Subject", "mail.body": "Body",
  "paste.text": "Post text", "paste.link": "Link",
  "misc.notResp": "App not responding", "misc.remove": "Remove",
  "misc.runs": "{n} new, {m} matched, {s} sent",
  "misc.replied": "replied", "misc.applyOn": "apply on", "misc.on": "on", "misc.at": "at",
  "misc.cvDrop": "Drop your CV here or click to choose (PDF or Word)",
  "misc.cvHas": "{f} (uploaded {x}). Drop a new file to replace it.",
  "misc.tip": "{d}: {f} found, {s} sent, {r} replies",
  "src.fbPosts": "Facebook posts", "src.liPosts": "LinkedIn posts", "src.added": "Added by you",
  "tgt.locPh": "Egypt",
  "misc.reqFail": "Request failed ({s})", "chart.aria": "Jobs found and emails sent per day"
},
ar: {
  "nav.overview": "نظرة عامة", "nav.jobs": "الوظائف", "nav.apps": "الطلبات", "nav.replies": "الردود", "nav.settings": "الإعدادات",
  "ov.title": "نظرة عامة", "ov.pause": "إيقاف", "ov.resume": "استئناف", "ov.search": "ابحث الآن", "ov.searching": "جارٍ البحث…",
  "pipe.found": "وظائف تم العثور عليها، محفوظة كلها", "pipe.matched": "تطابق سيرتك الذاتية", "pipe.applied": "تم التقديم", "pipe.replied": "شركات ردت",
  "needs.title": "تحتاج انتباهك", "chart.title": "آخر 14 يوم", "legend.found": "تم العثور", "legend.sent": "تم الإرسال", "legend.replies": "الردود", "runs.title": "عمليات البحث الأخيرة",
  "jobs.title": "الوظائف", "jobs.sub": "كل وظيفة وجدها JobHunter محفوظة هنا. الأفضل تطابقا أولا.", "jobs.add": "أضف منشورا",
  "f.matches": "المناسبة", "f.ready": "جاهزة للإرسال", "f.manual": "قدّم على الموقع", "f.applied": "تم التقديم", "f.notfit": "غير مناسبة", "f.all": "الكل",
  "work.any": "أي نوع عمل", "work.remote": "عن بُعد", "work.hybrid": "هجين", "work.onsite": "من المقر",
  "where.any": "في أي مكان", "where.egypt": "في مصر", "where.egypt_remote": "مصر أو عن بُعد", "where.remote_open": "عن بُعد، يقبل مصر", "where.abroad": "خارج مصر",
  "src.all": "كل المصادر", "search.ph": "ابحث بالعنوان أو الشركة",
  "apps.title": "الطلبات", "apps.sub": "كل إيميل تم إرساله وكل وظيفة علمتها كمقدم عليها.",
  "replies.title": "الردود", "replies.sub": "ردود الشركات، تُقرأ من بريد Gmail الخاص بك.", "replies.check": "افحص البريد الآن",
  "set.title": "الإعدادات", "set.sub": "كل شيء يبقى على هذا الجهاز. كلمات المرور في Windows Credential Manager.",
  "toc.target": "ما تبحث عنه", "toc.cv": "سيرتك الذاتية", "toc.gmail": "Gmail", "toc.sites": "مواقع الوظائف", "toc.posts": "منشورات التوظيف", "toc.auto": "الأتمتة", "toc.email": "قالب الإيميل", "toc.ai": "الكتابة بالذكاء الاصطناعي", "toc.log": "سجل النشاط",
  "set.target": "ما تبحث عنه", "set.aiRoles": "حوّل هذا إلى مسميات وظيفية بالذكاء الاصطناعي",
  "set.cv": "سيرتك الذاتية", "set.cvHint": "تُرفق مع كل إيميل تقديم وتُستخدم لتقييم مدى مناسبة الوظائف لك.",
  "set.sites": "مواقع الوظائف", "set.sitesHint": "يُبحث فيها بدون تسجيل دخول، فلا تُمس حساباتك أبدا.",
  "set.posts": "منشورات التوظيف", "set.postsHint": "يقرأ منشورات التوظيف الجديدة على مجموعات فيسبوك ولينكدإن، ويستخرج الإيميل ويقدّم. تسجّل الدخول بنفسك في نافذة منفصلة؛ JobHunter لا يرى كلمتك أبدا.",
  "set.auto": "الأتمتة", "set.email": "قالب الإيميل", "set.ai": "الكتابة بالذكاء الاصطناعي", "set.optional": "اختياري", "set.log": "سجل النشاط",
  "set.connectGmail": "اربط Gmail", "set.gmailTest": "أرسل إيميل تجريبي لنفسي", "set.gmailDisc": "افصل الاتصال", "set.readPosts": "اقرأ المنشورات الآن",
  "act.save": "حفظ", "act.cancel": "إلغاء", "act.test": "اختبار",
  "paste.title": "أضف منشور وظيفة", "paste.hint": "الصق منشورا من أي مكان (واتساب، تيليجرام، مجموعة). JobHunter يستخرج الإيميل ويقيّمه.", "paste.add": "أضف المنشور",
  "theme.dark": "الوضع الداكن", "theme.light": "الوضع الفاتح", "lang.name": "EN",
  "time.now": "الآن", "time.min": "منذ {n} د", "time.h": "منذ {n} س", "time.d": "منذ {n} ي", "time.moment": "بأي لحظة", "time.inMin": "بعد {n} د",
  "st.starting": "جارٍ البدء…", "st.paused": "متوقف", "st.offline": "غير متصل، بانتظار الإنترنت", "st.firstSearch": "جارٍ بدء أول بحث", "st.preparing": "جارٍ الاستعداد للعمل…",
  "st.auto": "البحث التلقائي متوقف.", "st.noNet": "لا يوجد إنترنت الآن. يستأنف JobHunter عند عودتك.",
  "st.lastNever": "أبدا", "st.last": "آخر بحث {x}", "st.next": "التالي {x}", "st.autoSearch": "بحث تلقائي. {x}.",
  "st.sentToday": "تم إرسال {n} من {l} إيميل اليوم", "st.ready": "{n} جاهزة للإرسال", "st.manual": "{n} للتقديم على الموقع",
  "setup.title": "أكمل الإعداد لبدء التقديم", "setup.profile": "أضف الوظائف التي تريدها", "setup.cv": "ارفع سيرتك الذاتية", "setup.gmail": "اربط Gmail", "setup.ai": "اربط الذكاء الاصطناعي لإيميلات مخصصة",
  "needs.emptyT": "لا شيء بانتظارك", "needs.emptyS": "الردود الجديدة والوظائف التي تحتاج التقديم عليها من الموقع تظهر هنا.",
  "runs.empty": "يبدأ أول بحث بعد ثوانٍ من فتح JobHunter.", "runs.now": "يعمل الآن", "runs.err": "خطأ: ",
  "jobs.emptyT": "لا وظائف هنا بعد", "jobs.emptyNone": "JobHunter يبحث الآن. الوظائف المناسبة تظهر هنا خلال دقائق.", "jobs.emptyFilter": "جرّب فلترا آخر.",
  "tag.ready": "جاهزة للإرسال", "tag.manual": "قدّم على الموقع", "tag.applied": "تم التقديم", "tag.skipped": "غير مناسبة", "tag.ignored": "أخفيتها بنفسك", "tag.duplicate": "تمت المراسلة", "tag.new": "جديدة",
  "tag.sent": "تم الإرسال", "tag.replied": "تم الرد", "tag.bounced": "ارتد", "tag.failed": "فشل", "tag.test": "تجريبي فقط",
  "cat.interview": "مقابلة / خطوة تالية", "cat.rejection": "لن نكمل", "cat.question": "سؤال لك", "cat.autoreply": "رد تلقائي", "cat.bounce": "ارتد الإيميل", "cat.other": "رد",
  "workTag.remote": "عن بُعد", "workTag.hybrid": "هجين", "workTag.onsite": "من المقر",
  "mailTag": "بها إيميل", "freshTag": "جديدة اليوم", "whyNot": "السبب: ",
  "apps.emptyT": "لا طلبات بعد", "apps.emptyS": "بعد إعداد Gmail والسيرة الذاتية، تظهر هنا الإيميلات المرسلة.",
  "apps.manual": "تم التقديم على الموقع", "apps.job": "الوظيفة", "apps.to": "أُرسل إلى", "apps.when": "متى", "apps.status": "الحالة",
  "replies.emptyT": "لا ردود بعد", "replies.emptyS": "يفحص JobHunter بريدك كل 10 دقائق ويخبرك عندما ترد شركة.",
  "replies.gmail": "اربط Gmail في الإعدادات ليتابع JobHunter الردود.", "replies.about": "بخصوص: ", "replies.openGmail": "افتح في Gmail",
  "dr.review": "راجع وأرسل الإيميل", "dr.again": "أرسل الإيميل مجددا", "dr.writing": "جارٍ كتابة الإيميل…", "dr.openJob": "افتح صفحة الوظيفة", "dr.openAuthor": "افتح صفحة الناشر",
  "dr.mark": "علّم كمقدم عليها", "dr.notme": "ليست لي", "dr.close": "إغلاق", "dr.fit": "التطابق {n}/100.", "dr.emailIn": "الإيميل في المنشور:", "dr.noEmail": "لا يوجد إيميل في هذا المنشور. قدّم على {s} ثم علّم كمقدم عليها.",
  "dr.applied": "تم التقديم:", "dr.testMode": " (وضع تجريبي)", "dr.sendFail": "آخر إرسال فشل: ", "dr.jobDesc": "وصف الوظيفة", "dr.noDesc": "لا يوجد وصف محفوظ. افتح صفحة الوظيفة لقراءته.",
  "dr.yourMail": "إيميلك", "dr.to": "إلى", "dr.subject": "الموضوع", "dr.message": "الرسالة", "dr.cvNote": "سيرتك الذاتية تُرفق تلقائيا", "dr.send": "أرسل الإيميل", "dr.sending": "جارٍ الإرسال…",
  "dr.sentByMail": "أُرسل {e} {w}", "dr.onSite": "على الموقع", "dr.sent": "تم الإرسال {x}", "dr.markedApplied": "تم التعليم كمقدم عليها.",
  "sb.readyT": "جاهزة للإرسال", "sb.readyA": "تناسبك والمنشور به إيميل ({e}). {x}",
  "sb.readyAuto": "يرسله JobHunter تلقائيا في الجولة القادمة، إلا إذا كان الوضع التجريبي مفعّلا أو تم بلوغ حد اليوم.",
  "sb.readyReview": "بانتظارك: اضغط راجع وأرسل الإيميل لمراجعته وإرساله.",
  "sb.manualT": "قدّم على الموقع", "sb.manualMsgT": "قدّم برسالة",
  "sb.manualA": "تناسبك لكن المنشور بلا إيميل. افتحها على {s} وقدّم هناك ثم اضغط علّم كمقدم عليها.",
  "sb.manualMsg": "تناسبك لكن المنشور بلا إيميل. يطلب التقديم برسالة أو تعليق: افتح صفحة الناشر وأرسل سيرتك ثم اضغط علّم كمقدم عليها.",
  "sb.appliedT": "تم التقديم", "sb.skipT": "غير مناسبة", "sb.skipB": "السبب: {x}. لن يقدّم عليها JobHunter.",
  "sb.dupT": "تمت المراسلة", "sb.dupB": "راسلت هذا العنوان خلال آخر 30 يوما، فلم يُرسل مجددا.",
  "sb.hideT": "أخفيتها بنفسك", "sb.hideB": "علّمتها كغير مناسبة لك.",
  "toast.searching": "جارٍ البحث الآن. النتائج تظهر أولا بأول.", "toast.resumed": "تم استئناف البحث التلقائي", "toast.paused": "تم إيقاف البحث التلقائي",
  "toast.marked": "تم التعليم كمقدم عليها", "toast.hidden": "أُخفيت من المناسبة لك", "toast.sent": "تم إرسال الإيميل",
  "toast.added": "تمت الإضافة. وُجد {e}", "toast.addedNoMail": "تمت الإضافة لكن لم يُعثر على إيميل في المنشور",
  "toast.newReplies": "{n} {x} جديدة", "toast.reply1": "رد", "toast.replyN": "ردود", "toast.noReplies": "لا ردود جديدة",
  "toast.titlesAdded": "أُضيفت المسميات. راجعها واحفظ.", "toast.needTitle": "أضف مسمى وظيفيا واحدا على الأقل", "toast.describe": "صِف الوظيفة التي تريدها أولا",
  "toast.cvUp": "تم رفع السيرة الذاتية", "toast.gmailOk": "تم ربط Gmail", "toast.gmailOff": "تم فصل Gmail", "toast.gmailTest": "تم إرسال إيميل تجريبي إلى ",
  "toast.reading": "جارٍ قراءة المنشورات الآن. النتائج تظهر في الوظائف خلال دقائق.", "toast.savedLogin": "تم حفظ تسجيل الدخول",
  "toast.disc": "أفصل Gmail؟ سيتوقف JobHunter عن الإرسال وقراءة الردود.", "toast.checking": "جارٍ التحقق مع Gmail…", "toast.connectBtn": "اربط Gmail", "toast.testing": "جارٍ الاختبار…",
  "toast.aiTalk": "يتحدث مع الذكاء الاصطناعي، قد يستغرق دقيقة", "toast.aiOk": "الذكاء الاصطناعي يعمل", "toast.saved": "تم الحفظ",
  "soc.in": "مسجّل الدخول", "soc.out": "غير مسجّل", "soc.again": "سجّل الدخول مجددا", "soc.signin": "تسجيل الدخول",
  "cv.reading": "جارٍ قراءة سيرتك…", "log.nothing": "لا شيء بعد.",
  "chart.today": "اليوم",
  "posts.warn": "فيسبوك ولينكدإن قد يقيّدان الحسابات التي تبدو آلية. للأمان، تُقرأ المنشورات مرتين فقط يوميا (بين 10 صباحا و10 مساء، بفارق 5 ساعات على الأقل)، صفحتين في كل مرة. لو طلب الموقع تحققا أمنيا، يوقف JobHunter قراءة المنشورات بنفسه.",
  "posts.li": "منشورات لينكدإن", "posts.fb": "مجموعات فيسبوك", "posts.groups": "مجموعات فيسبوك للمتابعة",
  "posts.groupsHint": "رابط واحد في كل سطر، ويجب أن تكون عضوا", "posts.show": "إظهار نافذة المتصفح أثناء القراءة",
  "posts.last": "آخر قراءة:", "posts.none": "لم تُقرأ المنشورات بعد.",
  "posts.opened": "فُتحت نافذة متصفح. سجّل الدخول هناك ثم أغلقها.",
  "auto.enabled": "ابحث تلقائيا طالما هذا اللابتوب يعمل", "auto.every": "ابحث كل",
  "auto.m10": "10 دقائق", "auto.m15": "15 دقيقة", "auto.m20": "20 دقيقة", "auto.m30": "30 دقيقة", "auto.h1": "ساعة",
  "auto.limit": "أقصى إيميلات يوميا", "auto.score": "فقط الوظائف بتقييم لا يقل عن",
  "auto.when": "عندما تحتوي الوظيفة المناسبة على إيميل", "auto.send": "أرسل تقديمي تلقائيا",
  "auto.review": "جهّزه وانتظر موافقتي",
  "auto.notify": "إشعارات ويندوز للوظائف والردود الجديدة",
  "auto.dry": "وضع التجربة: اكتب الإيميلات دون إرسالها",
  "ai.hint": "بمفتاح API، يكتب JobHunter إيميلا مخصصا لكل وظيفة ويقيّم المناسبة بدقة أكبر. جيميناي له فئة مجانية (احصل على مفتاح من aistudio.google.com).",
  "ai.provider": "المزود", "ai.off": "متوقف", "ai.model": "الموديل", "ai.blank": "فارغ = الافتراضي",
  "ai.key": "مفتاح API", "ai.keyNew": "الصق مفتاح API", "ai.keySaved": "محفوظ. الصق مفتاحا جديدا لتغييره", "ai.pasteChange": "الصق للتغيير",
  "tgt.titles": "المسميات الوظيفية للبحث", "tgt.titlesPh": "اكتب مسمى واضغط Enter، مثلا Backend Developer",
  "tgt.desc": "صِفه بكلماتك", "tgt.descPh": "مثلا وظائف فرونت إند بـ React أو Next.js في القاهرة أو عن بُعد، غير سينيور",
  "tgt.location": "الموقع", "tgt.seniority": "المستوى",
  "tgt.any": "أي مستوى", "tgt.junior": "جونيور", "tgt.mid": "متوسط", "tgt.senior": "سينيور",
  "tgt.maxyears": "أقصى سنوات خبرة قد تطلبها الوظيفة", "tgt.remote": "شامل الوظائف عن بُعد",
  "tgt.must": "مهارات مطلوبة", "tgt.comma": "مفصولة بفاصلة", "tgt.skip": "تجاهل الوظائف التي تذكر",
  "tgt.about": "عنك", "tgt.used": "تُستخدم في الإيميلات",
  "tgt.full": "الاسم الكامل", "tgt.headline": "سطر تعريفي", "tgt.phone": "الهاتف", "tgt.links": "روابط",
  "gmail.as": "متصل باسم",
  "gmail.s1": "فعّل التحقق بخطوتين لحساب جوجل.",
  "gmail.s2": "افتح <a href=\"https://myaccount.google.com/apppasswords\" target=\"_blank\" rel=\"noopener\">myaccount.google.com/apppasswords</a> وأنشئ واحدا باسم \"JobHunter\" وانسخ الحروف الـ16.",
  "gmail.s3": "الصقه بالأسفل. يستخدمه JobHunter لإرسال التقديمات وقراءة الردود فقط.",
  "gmail.addr": "عنوان Gmail", "gmail.pass": "كلمة مرور التطبيق",
  "sites.liD": "الأحدث أولا، بما فيها ذات حد للمتقدمين", "sites.wzD": "أكبر موقع وظائف في مصر",
  "sites.remoteD": "وظائف عن بُعد حول العالم", "sites.roD": "وظائف عن بُعد، معظمها سينيور", "sites.arD": "أوروبا، كثير منها برعاية فيزا",
  "mail.hint": "يُستخدم عند إيقاف الكتابة بالذكاء الاصطناعي. المتغيرات: {title} {company} {name} {headline} {skills} {phone} {links}",
  "mail.subject": "الموضوع", "mail.body": "المتن",
  "paste.text": "نص المنشور", "paste.link": "الرابط",
  "misc.notResp": "التطبيق لا يستجيب", "misc.remove": "إزالة",
  "misc.runs": "{n} جديدة، {m} مناسبة، {s} مُرسلة",
  "misc.replied": "رد", "misc.applyOn": "قدّم على", "misc.on": "على", "misc.at": "في",
  "misc.cvDrop": "أسقط سيرتك هنا أو اضغط للاختيار (PDF أو Word)",
  "misc.cvHas": "{f} (رُفع {x}). أسقط ملفا جديدا لاستبداله.",
  "misc.tip": "{d}: {f} تم العثور، {s} تم الإرسال، {r} ردود",
  "src.fbPosts": "منشورات فيسبوك", "src.liPosts": "منشورات لينكدإن", "src.added": "أضفتها بنفسك",
  "tgt.locPh": "مصر",
  "misc.reqFail": "فشل الطلب ({s})", "chart.aria": "الوظائف الموجودة والإيميلات المرسلة يوميا"
}};
let LANG = "en", THEME = "light";
try {
  const l = localStorage.getItem("jh-lang"); if (l === "ar" || l === "en") LANG = l;
  const m = localStorage.getItem("jh-theme"); if (m === "dark" || m === "light") THEME = m;
} catch {}
function t(k, vars) {
  let s = (STR[LANG] && STR[LANG][k]) ?? STR.en[k] ?? k;
  if (vars) for (const [kk, vv] of Object.entries(vars)) s = s.replace("{" + kk + "}", vv);
  return s;
}
function themeIcon() { return THEME === "dark" ? "☀️" : "🌙"; }
function themeWord() { return t(THEME === "dark" ? "theme.light" : "theme.dark"); }
function paintToggles() {
  $$(".js-theme-toggle").forEach(b => { b.textContent = themeIcon() + " " + themeWord(); b.setAttribute("aria-label", themeWord()); });
  $$(".js-lang-toggle").forEach(b => { b.textContent = t("lang.name"); b.setAttribute("aria-label", t("lang.name")); });
}
function applyI18n() {
  document.documentElement.lang = LANG;
  document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
  $$("[data-i18n]").forEach(el => { const v = t(el.dataset.i18n); if (typeof v === "string") { if (v.includes("<a")) el.innerHTML = v; else el.textContent = v; } });
  $$("[data-i18n-ph]").forEach(el => el.setAttribute("placeholder", t(el.dataset.i18nPh)));
  $$("[data-i18n-aria]").forEach(el => el.setAttribute("aria-label", t(el.dataset.i18nAria)));
  paintToggles();
}
function setLang(l) {
  LANG = l === "ar" ? "ar" : "en";
  try { localStorage.setItem("jh-lang", LANG); } catch {}
  applyI18n();
  const h = (location.hash || "").slice(1);
  if (h.startsWith("s-")) {
    try {
      if (SETTINGS?.cv && $("#cv-label")) $("#cv-label").textContent = SETTINGS.cv.filename ? t("misc.cvHas", { f: SETTINGS.cv.filename, x: ago(SETTINGS.cv.uploaded_at) }) : t("misc.cvDrop");
      if (SETTINGS?.ai && $("#ai-key")) $("#ai-key").placeholder = SETTINGS.ai.has_key ? t("ai.keySaved") : t("ai.keyNew");
      setSocialState();
    } catch {}
    return;
  }
  ({ overview: loadOverview, jobs: loadJobs, applications: loadApps, replies: loadReplies, settings: loadSettings })[(h || "overview")]?.();
  refreshStatus();
}
function setTheme(m) {
  THEME = m === "dark" ? "dark" : "light";
  try { localStorage.setItem("jh-theme", THEME); } catch {}
  document.documentElement.dataset.theme = THEME;
  paintToggles();
}
function toggleTheme() { setTheme(THEME === "dark" ? "light" : "dark"); }
function toggleLang() { setLang(LANG === "ar" ? "en" : "ar"); }

async function api(path, opts = {}) {
  const o = { headers: {}, ...opts };
  if (o.body && !(o.body instanceof FormData)) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(o.body); }
  const r = await fetch("/api" + path, o);
  let data = null;
  try { data = await r.json(); } catch { }
  if (!r.ok) throw new Error((data && data.detail) || t("misc.reqFail", { s: r.status }));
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
  if (s < 60) return t("time.now");
  if (s < 3600) return t("time.min", { n: Math.floor(s / 60) });
  if (s < 86400) return t("time.h", { n: Math.floor(s / 3600) });
  if (s < 86400 * 7) return t("time.d", { n: Math.floor(s / 86400) });
  try { return d.toLocaleDateString(LANG === "ar" ? "ar-EG" : undefined); } catch { return d.toLocaleDateString(); }
}
function until(iso) {
  if (!iso) return "";
  const s = (new Date(iso) - Date.now()) / 1000;
  if (s <= 30) return t("time.moment");
  return t("time.inMin", { n: Math.ceil(s / 60) });
}
const SRC = { linkedin: "LinkedIn", wuzzuf: "Wuzzuf", remotive: "Remotive", jobicy: "Jobicy", remoteok: "RemoteOK", arbeitnow: "Arbeitnow", linkedin_post: "LinkedIn post", facebook_post: "Facebook post", pasted: "Added by you" };
const srcName = s => {
  if (s === "facebook_post") return t("src.fbPosts");
  if (s === "linkedin_post") return t("src.liPosts");
  if (s === "pasted") return t("src.added");
  return SRC[s] || s;
};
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
  try { STATUS = await api("/status"); } catch { $("#engine-pill").innerHTML = `<span class="dot off"></span>${esc(t("misc.notResp"))}`; return; }
  const e = STATUS.engine, c = STATUS.counts;
  let line, dot;
  if (e.running) { line = e.phase || t("st.starting"); dot = "live"; }
  else if (e.paused) { line = t("st.paused"); dot = ""; }
  else if (e.online === false) { line = t("st.offline"); dot = "off"; }
  else { line = e.next_run ? until(e.next_run) : e.last_run ? t("st.preparing") : t("st.firstSearch"); dot = "live"; }
  $("#engine-pill").innerHTML = `<span class="dot ${dot}"></span>${esc(line)}`;
  $("#engine-line").textContent = e.running ? (e.phase || t("st.starting")) + "…" :
    (e.paused ? t("st.auto") : e.online === false ? t("st.noNet") :
      t("st.autoSearch", { x: `${t("st.last", { x: e.last_run ? ago(e.last_run) : t("st.lastNever") })}${e.next_run ? ", " + t("st.next", { x: until(e.next_run) }) : ""}` }));
  $("#btn-pause").textContent = e.paused ? t("ov.resume") : t("ov.pause");
  $("#btn-run").disabled = e.running;
  $("#btn-run").textContent = e.running ? t("ov.searching") : t("ov.search");
  $("#n-jobs").textContent = c.ready + c.manual || "";
  $("#n-apps").textContent = c.applied || "";
  $("#n-replies").textContent = c.unseen_replies || "";
  for (const k of ["found", "matched", "applied", "replied"]) $("#p-" + k).textContent = c[k];
  $("#today-line").textContent = t("st.sentToday", { n: c.sent_today, l: STATUS.daily_limit }) + (c.ready ? `, ${t("st.ready", { n: c.ready })}` : "") + (c.manual ? `, ${t("st.manual", { n: c.manual })}` : "");
  renderSetup();
}

function renderSetup() {
  const s = STATUS.setup;
  const items = [
    [t("setup.profile"), s.profile, "#s-target"],
    [t("setup.cv"), s.cv, "#s-cv"],
    [t("setup.gmail"), s.gmail, "#s-gmail"],
    [t("setup.ai"), s.ai, "#s-ai"],
  ];
  const need = items.filter(i => !i[1]).length;
  const box = $("#setup");
  box.hidden = !(need > 1 || !s.cv || !s.gmail);
  box.innerHTML = `<h2>${t("setup.title")}</h2><ul>${items.map(([tt, d, h]) =>
    `<li class="${d ? "done" : ""}"><a href="${h}" data-goto="${h}"><span class="tick"></span>${esc(tt)}${h === "#s-ai" ? ' <span class="opt">' + esc(t("set.optional")) + '</span>' : ""}</a></li>`).join("")}</ul>`;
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
    ...unseen.slice(0, 6).map(r => ({ cls: "reply", ic: r.category === "interview" ? "Int" : "Re", t: `${r.from_name || r.from_addr} ${t("misc.replied")}`, m: r.subject, when: r.received_at, go: () => { location.hash = "replies"; } })),
    ...ready.map(j => ({ cls: "ready", ic: j.score, t: `${t("tag.ready")}: ${j.title}`, m: [j.company, j.emails[0]].filter(Boolean).join(", "), when: j.found_at, go: () => openJob(j.id) })),
    ...manual.slice(0, 6).map(j => ({ cls: "site", ic: j.score, t: j.title, m: `${j.company || srcName(j.source)}, ${t("misc.applyOn")} ${srcName(j.source)}`, when: j.posted_at && !isNaN(new Date(j.posted_at)) ? j.posted_at : j.found_at, go: () => openJob(j.id) })),
  ];
  const box = $("#needs");
  box.innerHTML = needs.length ? needs.map((n, i) => `<div class="item" data-i="${i}"><div class="ic ${n.cls}">${esc(n.ic)}</div><div class="body"><div class="t">${esc(n.t)}</div><div class="m">${esc(n.m)}</div></div><div class="when">${ago(n.when)}</div></div>`).join("")
    : `<div class="empty"><b>${t("needs.emptyT")}</b>${t("needs.emptyS")}</div>`;
  $$(".item", box).forEach(el => el.onclick = () => needs[+el.dataset.i].go());

  $("#runs").innerHTML = runs.length ? runs.slice(0, 6).map(r => `<div class="run ${r.error ? "err" : ""}"><span>${r.finished_at ? ago(r.started_at) : t("runs.now")}</span><span>${r.error ? t("runs.err") + esc(r.error).slice(0, 60) : esc(t("misc.runs", { n: r.new, m: r.matched, s: r.sent }))}</span></div>`).join("")
    : `<div class="empty">${t("runs.empty")}</div>`;
  drawChart(act);
}

function drawChart(rows) {
  const W = 420, H = 120, pad = 18, n = rows.length, bw = (W - 8) / n;
  const max = Math.max(4, ...rows.map(r => r.found));
  const y = v => H - pad - (v / max) * (H - pad - 8);
  let bars = "";
  rows.forEach((r, i) => {
    const x = 4 + i * bw;
    bars += `<rect x="${x + 2}" y="${y(r.found)}" width="${bw - 4}" height="${H - pad - y(r.found)}" rx="2" fill="var(--k-found)"><title>${esc(t("misc.tip", { d: r.date, f: r.found, s: r.sent, r: r.replies }))}</title></rect>`;
    if (r.sent) bars += `<rect x="${x + bw * .25}" y="${y(r.sent)}" width="${bw * .5}" height="${H - pad - y(r.sent)}" rx="1.5" fill="var(--primary)"/>`;
    if (r.replies) bars += `<circle cx="${x + bw / 2}" cy="${y(r.sent) - 6}" r="3.5" fill="var(--signal)"/>`;
  });
  const d0 = new Date(rows[0].date), d1 = new Date(rows[n - 1].date);
  const f = d => { try { return d.toLocaleDateString(LANG === "ar" ? "ar-EG" : undefined, { day: "numeric", month: "short" }); } catch { return d.toLocaleDateString(undefined, { day: "numeric", month: "short" }); } };
  $("#chart").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${t("chart.aria")}"><line x1="4" x2="${W - 4}" y1="${H - pad}" y2="${H - pad}" stroke="var(--line)"/>${bars}<text x="4" y="${H - 3}" font-size="10" fill="var(--faint)">${f(d0)}</text><text x="${W - 4}" y="${H - 3}" font-size="10" fill="var(--faint)" text-anchor="end">${t("chart.today")}</text></svg>`;
}

$("#btn-run").onclick = async () => { await api("/run-now", { method: "POST" }); toast(t("toast.searching")); setTimeout(refreshStatus, 800); };
$("#btn-pause").onclick = async () => { const r = await api("/pause", { method: "POST", body: { enabled: STATUS.engine.paused } }); STATUS.engine.paused = !r.enabled; toast(r.enabled ? t("toast.resumed") : t("toast.paused")); refreshStatus(); };

/* ---------- jobs ---------- */
let jobFilter = "ready,apply_manually,applied,duplicate";
$$("#job-filter button").forEach(b => b.onclick = () => { $$("#job-filter button").forEach(x => x.classList.remove("on")); b.classList.add("on"); jobFilter = b.dataset.f; loadJobs(); });
$("#job-source").onchange = () => loadJobs();
$("#job-work").onchange = () => loadJobs();
$("#job-where").onchange = () => loadJobs();
$$("a.stage[data-f]").forEach(a => a.onclick = () => { jobFilter = a.dataset.f; $$("#job-filter button").forEach(x => x.classList.toggle("on", x.dataset.f === jobFilter)); });
let qTimer; $("#job-q").oninput = () => { clearTimeout(qTimer); qTimer = setTimeout(loadJobs, 250); };

const STATUS_TAG = () => ({ ready: ["mail", t("tag.ready")], apply_manually: ["fresh", t("tag.manual")], applied: ["applied", t("tag.applied")], skipped: ["bad", t("tag.skipped")], ignored: ["", t("tag.ignored")], duplicate: ["", t("tag.duplicate")], new: ["", t("tag.new")] });
const WORK = () => ({ remote: ["remote", t("workTag.remote")], hybrid: ["hybrid", t("workTag.hybrid")], onsite: ["onsite", t("workTag.onsite")] });
function placeTag(j) {
  if (!j.place) return "";
  const cls = j.place_scope === "egypt" || j.place_scope === "remote_open" ? "eg" : j.place_scope === "unknown" ? "" : "away";
  return `<span class="tag ${cls}">${esc(j.place)}</span>`;
}
function whyLine(j) {
  if (!j.score_reason) return "";
  if (j.status === "skipped") return `<div class="why bad">${t("whyNot")}${esc(j.score_reason)}</div>`;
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
      const label = b.dataset.i18n ? t(b.dataset.i18n) : b.textContent;
      b.innerHTML = `${esc(label)}<span class="c">${n}</span>`;
    });
  } catch { }
}

async function loadJobs() {
  loadCounts();
  const list = await api(`/jobs?status=${jobFilter}&${filterQS()}`);
  const box = $("#jobs-list");
  if (!list.length) {
    box.innerHTML = `<div class="empty"><b>${t("jobs.emptyT")}</b>${STATUS && STATUS.counts.found ? t("jobs.emptyFilter") : t("jobs.emptyNone")}</div>`;
    return;
  }
  const ST = STATUS_TAG(), WK = WORK();
  box.innerHTML = list.map(j => {
    const [tc, tl] = ST[j.status] || ["", j.status];
    return `<div class="jrow" data-id="${j.id}" tabindex="0">
      <div class="score ${scoreCls(j.score)}" title="Fit score">${j.score ?? "–"}</div>
      <div><div class="t">${esc(j.title)}</div>
        <div class="m"><span>${esc(j.company || "")}</span><span>${srcName(j.source)}</span><span>${ago(j.posted_at && !isNaN(new Date(j.posted_at)) ? j.posted_at : j.found_at) || esc(j.posted_at)}</span></div>
        ${whyLine(j)}</div>
      <div class="tags">${WK[j.work_mode] ? `<span class="tag ${WK[j.work_mode][0]}">${WK[j.work_mode][1]}</span>` : ""}${placeTag(j)}${isFresh(j) ? `<span class="tag fresh">${t("freshTag")}</span>` : ""}${j.emails.length ? `<span class="tag mail">${t("mailTag")}</span>` : ""}<span class="tag ${tc}">${esc(tl)}</span></div>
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
    ready: ["ready", t("sb.readyT"), t("sb.readyA", { e: esc(j.emails[0] || ""), x: STATUS && STATUS.mode === "auto" ? t("sb.readyAuto") : t("sb.readyReview") })],
    apply_manually: j.source.endsWith("_post")
      ? ["manual", t("sb.manualMsgT"), t("sb.manualMsg")]
      : ["manual", t("sb.manualT"), t("sb.manualA", { s: src })],
    applied: ["applied", t("sb.appliedT"), sent.length ? `${t("dr.sent", { x: sent.map(a => a.method === "manual" ? t("dr.onSite") : t("dr.sentByMail", { e: esc(a.to_email), w: ago(a.sent_at) })).join(", ") })}` : t("dr.markedApplied")],
    skipped: ["skip", t("sb.skipT"), t("sb.skipB", { x: esc(j.score_reason || "low match") })],
    duplicate: ["", t("sb.dupT"), t("sb.dupB")],
    ignored: ["", t("sb.hideT"), t("sb.hideB")],
  };
  const m = map[j.status]; if (!m) return "";
  return `<div class="status-box ${m[0]}"><b>${m[1]}</b>${m[2]}</div>`;
}

async function openJob(id) {
  const j = await api("/jobs/" + id);
  const d = $("#drawer");
  const sent = j.applications.filter(a => a.status !== "failed");
  d.innerHTML = `
    <button class="dr-close" aria-label="${t("dr.close")}">×</button>
    <div class="dr-head"><h2>${esc(j.title)}</h2>
      <div class="m"><span>${esc(j.company)}</span>${j.location ? `<span>${esc(j.location)}</span>` : ""}<span>${srcName(j.source)}</span><span>${ago(j.found_at)}</span></div></div>
    <div class="dr-body">
      ${statusBox(j, sent)}
      <div class="why"><b>${t("dr.fit", { n: j.score ?? "–" })}</b> ${esc(j.score_reason || "")}</div>
      <p class="m" style="color:var(--muted)">${WORK()[j.work_mode] ? WORK()[j.work_mode][1] + ", " : ""}${esc(j.place || "")}</p>
      ${j.emails.length ? `<p><b>${t("dr.emailIn")}</b> ${j.emails.map(esc).join(", ")}</p>` : `<p class="hint">${t("dr.noEmail", { s: srcName(j.source) })}</p>`}
      ${sent.length ? `<p><b>${t("dr.applied")}</b> ${sent.map(a => `${a.method === "manual" ? t("dr.onSite") : t("dr.sentByMail", { e: esc(a.to_email), w: ago(a.sent_at) })}${a.status === "test" ? t("dr.testMode") : ""}`).join("; ")}</p>` : ""}
      ${j.applications.filter(a => a.status === "failed").map(a => `<p class="tag bad">${t("dr.sendFail")}${esc(a.error)}</p>`).join("")}
      <div id="compose-slot"></div>
      <h3>${t("dr.jobDesc")}</h3>
      <div class="desc">${esc(j.description || t("dr.noDesc"))}</div>
    </div>
    <div class="dr-foot">
      ${j.emails.length ? `<button class="btn primary" id="dr-write">${sent.length ? t("dr.again") : t("dr.review")}</button>` : ""}
      ${j.url ? `<a class="btn ${j.emails.length ? "ghost" : "primary"}" href="${esc(j.url)}" target="_blank" rel="noopener">${j.source.endsWith("_post") && !j.url.includes("/feed/update/") ? t("dr.openAuthor") : t("dr.openJob")}</a>` : ""}
      ${j.status !== "applied" ? `<button class="btn ghost" id="dr-mark">${t("dr.mark")}</button>` : ""}
      ${!["ignored", "applied"].includes(j.status) ? `<button class="btn ghost" id="dr-ignore">${t("dr.notme")}</button>` : ""}
    </div>`;
  d.hidden = false; $("#scrim").hidden = false;
  $(".dr-close", d).onclick = closeDrawer;
  $(".dr-close", d).focus();
  $("#dr-mark", d) && ($("#dr-mark", d).onclick = async () => { await api(`/jobs/${id}/mark-applied`, { method: "POST" }); toast(t("toast.marked")); closeDrawer(); loadJobs(); refreshStatus(); });
  $("#dr-ignore", d) && ($("#dr-ignore", d).onclick = async () => { await api(`/jobs/${id}/ignore`, { method: "POST" }); toast(t("toast.hidden")); closeDrawer(); loadJobs(); });
  $("#dr-write", d) && ($("#dr-write", d).onclick = async (ev) => {
    ev.target.disabled = true; ev.target.textContent = t("dr.writing");
    try {
      const dr = await api(`/jobs/${id}/draft`, { method: "POST" });
      $("#compose-slot").innerHTML = `<div class="compose"><h3>${t("dr.yourMail")}</h3>
        <label>${t("dr.to")}<input id="c-to" value="${esc(dr.to)}"></label>
        <label>${t("dr.subject")}<input id="c-sub" value="${esc(dr.subject)}"></label>
        <label>${t("dr.message")} <span class="opt">${t("dr.cvNote")}</span><textarea id="c-body">${esc(dr.body)}</textarea></label>
        <div class="actions left"><button class="btn primary" id="c-send">${t("dr.send")}</button></div></div>`;
      ev.target.hidden = true;
      $("#c-send").onclick = async (e2) => {
        e2.target.disabled = true; e2.target.textContent = t("dr.sending");
        try {
          await api(`/jobs/${id}/send`, { method: "POST", body: { to: $("#c-to").value, subject: $("#c-sub").value, body: $("#c-body").value } });
          toast(t("toast.sent")); closeDrawer(); loadJobs(); refreshStatus();
        } catch (err) { toast(err.message, true); e2.target.disabled = false; e2.target.textContent = t("dr.send"); }
      };
    } catch (err) { toast(err.message, true); ev.target.disabled = false; ev.target.textContent = t("dr.review"); }
  });
}

$("#btn-paste").onclick = () => { $("#paste-text").value = ""; $("#paste-url").value = ""; $("#paste-dlg").showModal(); };
$("#paste-go").onclick = async (e) => {
  e.preventDefault();
  try {
    const j = await api("/jobs/paste", { method: "POST", body: { text: $("#paste-text").value, url: $("#paste-url").value } });
    $("#paste-dlg").close();
    toast(j.emails.length ? t("toast.added", { e: j.emails[0] }) : t("toast.addedNoMail"));
    loadJobs(); openJob(j.id);
  } catch (err) { toast(err.message, true); }
};

/* ---------- applications ---------- */
const APP_TAG = () => ({ sent: ["", t("tag.sent")], replied: ["reply", t("tag.replied")], bounced: ["bad", t("tag.bounced")], failed: ["bad", t("tag.failed")], test: ["", t("tag.test")] });
async function loadApps() {
  const rows = await api("/applications");
  const tbl = $("#apps-table");
  const AT = APP_TAG();
  if (!rows.length) { tbl.innerHTML = `<tr><td><div class="empty"><b>${t("apps.emptyT")}</b>${t("apps.emptyS")}</div></td></tr>`; return; }
  tbl.innerHTML = `<thead><tr><th>${t("apps.job")}</th><th>${t("apps.to")}</th><th>${t("apps.when")}</th><th>${t("apps.status")}</th></tr></thead><tbody>` + rows.map(a => {
    const [c, l] = AT[a.status] || ["", a.status];
    return `<tr data-job="${a.job_id}" style="cursor:pointer"><td><b>${esc(a.title || "")}</b><div class="m">${esc(a.company || "")} ${t("misc.on")} ${srcName(a.source)}</div></td>
      <td>${a.method === "manual" ? `<span class="m">${t("apps.manual")}</span>` : esc(a.to_email)}${a.error ? `<div class="m" style="color:var(--bad)">${esc(a.error).slice(0, 120)}</div>` : ""}</td>
      <td class="m">${ago(a.sent_at)}</td><td><span class="tag ${c}">${esc(l)}</span></td></tr>`;
  }).join("") + "</tbody>";
  $$("tr[data-job]", tbl).forEach(r => r.onclick = () => openJob(+r.dataset.job));
}

/* ---------- replies ---------- */
const CAT = () => ({ interview: ["fresh", t("cat.interview")], rejection: ["", t("cat.rejection")], question: ["mail", t("cat.question")], "auto-reply": ["", t("cat.autoreply")], bounce: ["bad", t("cat.bounce")], other: ["mail", t("cat.other")] });
async function loadReplies() {
  const rows = await api("/replies");
  const box = $("#replies-list");
  const CT = CAT();
  if (!STATUS?.setup.gmail) $("#replies-sub").textContent = t("replies.gmail");
  if (!rows.length) { box.innerHTML = `<div class="panel"><div class="empty"><b>${t("replies.emptyT")}</b>${t("replies.emptyS")}</div></div>`; return; }
  box.innerHTML = rows.map(r => {
    const [c, l] = CT[r.category] || CT.other;
    return `<div class="reply-card ${r.seen ? "" : "unseen"}" data-id="${r.id}">
      <div class="from">${esc(r.from_name || r.from_addr)} <span class="m" style="font-weight:400;color:var(--muted)">${esc(r.from_name ? r.from_addr : "")}</span></div>
      <div class="when m" style="color:var(--faint)">${ago(r.received_at)}</div>
      <div class="subj">${esc(r.subject)}</div>
      <div class="snip">${esc(r.snippet)}</div>
      <div class="foot"><span class="tag ${c}">${esc(l)}</span><span>${t("replies.about")}${esc(r.title || "")}${r.company ? " " + t("misc.at") + " " + esc(r.company) : ""}</span>
        <a style="margin-inline-start:auto" href="https://mail.google.com/mail/u/0/#search/${encodeURIComponent('rfc822msgid:' + (r.msg_id || '').replace(/[<>]/g, ''))}" target="_blank" rel="noopener">${t("replies.openGmail")}</a></div>
    </div>`;
  }).join("");
  // mark as seen once viewed
  rows.filter(r => !r.seen).forEach(r => api(`/replies/${r.id}/seen`, { method: "POST" }));
  setTimeout(refreshStatus, 600);
}
$("#btn-check-replies").onclick = async (e) => {
  e.target.disabled = true;
  try { const r = await api("/check-replies", { method: "POST" }); toast(r.new ? t("toast.newReplies", { n: r.new, x: r.new > 1 ? t("toast.replyN") : t("toast.reply1") }) : t("toast.noReplies")); loadReplies(); }
  catch (err) { toast(err.message, true); } finally { e.target.disabled = false; }
};

/* ---------- settings ---------- */
let roles = [];
function renderRoles() {
  $("#roles-chips").innerHTML = roles.map((r, i) => `<span class="chip">${esc(r)}<button type="button" aria-label="${t("misc.remove")} ${esc(r)}" data-i="${i}">×</button></span>`).join("");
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
  $("#cv-label").textContent = s.cv.filename ? t("misc.cvHas", { f: s.cv.filename, x: ago(s.cv.uploaded_at) }) : t("misc.cvDrop");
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
  $("#ai-key").placeholder = s.ai.has_key ? t("ai.keySaved") : t("ai.keyNew");
  loadLog();
}
function setSocialState() {
  const st = STATUS?.social || {};
  $("#li-state").textContent = st.linkedin ? t("soc.in") : t("soc.out"); $("#li-state").classList.toggle("on", !!st.linkedin);
  $("#fb-state").textContent = st.facebook ? t("soc.in") : t("soc.out"); $("#fb-state").classList.toggle("on", !!st.facebook);
  const stop = $("#social-stopped");
  stop.hidden = !st.stopped_reason; stop.textContent = st.stopped_reason || "";
  const lr = (st.last_runs || []).map(x => ago(x));
  $("#social-last").textContent = lr.length ? `${t("posts.last")} ${lr.reverse().join(", ")}` : t("posts.none");
  $$("[data-login]").forEach(b => { b.textContent = st[b.dataset.login] ? t("soc.again") : t("soc.signin"); b.disabled = !!st.login_in_progress; });
}
async function loadLog() {
  const rows = await api("/logs?limit=150");
  $("#log").innerHTML = rows.map(r => `<div><span class="ts">${(d => { try { return d.toLocaleString(LANG === "ar" ? "ar-EG" : undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }); } catch { return d.toLocaleString(); } })(new Date(r.ts))}</span><span class="${r.level}-l">${esc(r.msg)}</span></div>`).join("") || `<div><span></span><span>${t("log.nothing")}</span></div>`;
}

async function saveSettings(part, msg) {
  try { SETTINGS = await api("/settings", { method: "PUT", body: part }); toast(msg || t("toast.saved")); refreshStatus(); return true; }
  catch (e) { toast(e.message, true); return false; }
}

$("#s-target").onsubmit = e => {
  e.preventDefault();
  const pending = $("#role-input").value.trim(); if (pending && !roles.includes(pending)) { roles.push(pending); $("#role-input").value = ""; renderRoles(); }
  if (!roles.length) return toast(t("toast.needTitle"), true);
  saveSettings({ profile: { roles, prompt: $("#f-prompt").value, location: $("#f-location").value, seniority: $("#f-seniority").value, remote_ok: $("#f-remote").checked, max_years: +$("#f-maxyears").value || 5, keywords: $("#f-keywords").value, exclude: $("#f-exclude").value, full_name: $("#f-name").value, headline: $("#f-headline").value, phone: $("#f-phone").value, links: $("#f-links").value } });
};
$("#btn-ai-roles").onclick = async e => {
  const text = $("#f-prompt").value.trim(); if (!text) return toast(t("toast.describe"), true);
  e.target.disabled = true;
  try {
    const r = await api("/ai/roles", { method: "POST", body: { prompt: text } });
    (r.roles || []).forEach(x => !roles.includes(x) && roles.push(x)); renderRoles();
    if (r.location) $("#f-location").value = r.location;
    if (r.keywords?.length) $("#f-keywords").value = r.keywords.join(", ");
    if (r.exclude?.length) $("#f-exclude").value = r.exclude.join(", ");
    toast(t("toast.titlesAdded"));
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
  $("#cv-label").textContent = t("cv.reading");
  try { await api("/cv", { method: "POST", body: fd }); toast(t("toast.cvUp")); loadSettings(); refreshStatus(); }
  catch (e) { toast(e.message, true); loadSettings(); }
}

// Gmail
$("#gmail-form").onsubmit = async e => {
  e.preventDefault();
  const b = $("button[type=submit]", e.target); b.disabled = true; b.textContent = t("toast.checking");
  try { await api("/gmail/connect", { method: "POST", body: { address: $("#g-addr").value, app_password: $("#g-pass").value } }); $("#g-pass").value = ""; toast(t("toast.gmailOk")); loadSettings(); refreshStatus(); }
  catch (err) { toast(err.message, true); } finally { b.disabled = false; b.textContent = t("set.connectGmail"); }
};
$("#btn-gmail-test").onclick = async e => {
  e.target.disabled = true;
  try { const r = await api("/gmail/test", { method: "POST" }); toast(t("toast.gmailTest") + r.to); } catch (err) { toast(err.message, true); } finally { e.target.disabled = false; }
};
$("#btn-gmail-disc").onclick = async () => { if (!confirm(t("toast.disc"))) return; await api("/gmail/disconnect", { method: "POST" }); toast(t("toast.gmailOff")); loadSettings(); refreshStatus(); };

$("#s-sites").onsubmit = e => { e.preventDefault(); const src = {}; $$("[data-src]").forEach(i => src[i.dataset.src] = i.checked); saveSettings({ sources: src }); };

$("#s-posts").onsubmit = e => {
  e.preventDefault();
  saveSettings({ social: { linkedin_posts: $("#f-li-posts").checked, facebook_posts: $("#f-fb-posts").checked, show_browser: $("#f-show-browser").checked, groups: $("#f-groups").value.split(/\n+/).map(x => x.trim()).filter(Boolean) } });
};
$$("[data-login]").forEach(b => b.onclick = async () => {
  try { await api(`/social/${b.dataset.login}/login`, { method: "POST" }); toast(t("posts.opened")); pollSocial(); }
  catch (err) { toast(err.message, true); }
});
function pollSocial() {
  let n = 0;
  const tt = setInterval(async () => { await refreshStatus(); setSocialState(); if (!STATUS.social.login_in_progress || ++n > 300) { clearInterval(tt); if (STATUS.social.linkedin || STATUS.social.facebook) toast(t("toast.savedLogin")); } }, 2000);
}

$("#btn-read-posts").onclick = async e => {
  e.target.disabled = true;
  try { await api("/social/read-now", { method: "POST" }); toast(t("toast.reading")); }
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
  b.disabled = true; b.textContent = t("toast.testing");
  st.className = "ai-status"; st.textContent = t("toast.aiTalk");
  try {
    const r = await api("/ai/test", { method: "POST" });
    st.className = "ai-status ok"; st.textContent = t("toast.aiOk") + (r.model ? ` (${r.model})` : "");
  } catch (err) { st.className = "ai-status bad"; st.textContent = err.message; }
  finally { b.disabled = false; b.textContent = t("act.test"); }
};
$$("#toc a").forEach(a => a.onclick = ev => { ev.preventDefault(); document.querySelector(a.getAttribute("href")).scrollIntoView({ behavior: "smooth" }); });

/* ---------- boot ---------- */
document.documentElement.dataset.theme = THEME;
applyI18n();
$$(".js-theme-toggle").forEach(b => b.onclick = toggleTheme);
$$(".js-lang-toggle").forEach(b => b.onclick = toggleLang);
show(location.hash.slice(1) || "overview");
setInterval(() => {
  refreshStatus();
  if (!$("#view-overview").hidden && !document.hidden) loadOverview();
}, 15000);
