<p align="center"><img src="static/icon.png" width="96" alt="JobHunter"></p>

<h1 align="center">JobHunter</h1>

**A job-search assistant that runs on your own Windows laptop.** It searches job sites every few minutes, scores each job against your CV, emails a tailored application (with your CV attached) when a job lists an email, alerts you about jobs you have to apply to yourself, and tells you when companies reply.

Everything runs locally. Your CV, your data and your passwords stay on your machine.

⭐ **If JobHunter helps you, please star this repo.** It helps other job seekers find it.

> 📖 **Step-by-step guide (English + العربية):** [khaled1907.github.io/Job_Hunter/docs/guide.html](https://khaled1907.github.io/Job_Hunter/docs/guide.html)

---

## Features

- **Searches for you, all day.** LinkedIn Jobs (latest postings), Wuzzuf, Remotive, Jobicy, RemoteOK and Arbeitnow, plus hiring posts on LinkedIn and Facebook groups (optional).
- **Scores every job against your CV**: role, skills, seniority, location and work type. Senior or unrelated jobs are skipped.
- **Prepares an application email** written for that job, with your CV attached, and sends it when you approve it (or fully automatically, if you turn that on).
- **Alerts you on Windows** when a good job needs you to apply yourself (Easy Apply / website forms), so you're early.
- **Tracks replies** in your Gmail and labels them: interview, rejection, question or auto-reply.
- **Safety rails**: daily email limit, never emails the same address twice in a month, a final check before every automatic email, a test mode, and it refuses to send if your CV file is missing.
- **Optional AI writing** with Google Gemini (free key), Anthropic Claude or OpenAI.

## Requirements

- Windows 10 or 11
- Python 3.10+ (the installer installs it for you if it's missing)
- A Gmail account with 2-Step Verification (needed to send emails and read replies)
- Google Chrome or Microsoft Edge (only for the optional LinkedIn/Facebook posts feature)

## Install (one time)

1. **Download** this repository: green **Code** button → **Download ZIP**, then extract it somewhere permanent, e.g. `Documents\JobHunter`.
   Or with git:
   ```powershell
   git clone https://github.com/khaled1907/Job_Hunter.git
   ```
2. **Double-click `install.bat`.** It creates a private Python environment, installs the dependencies, adds Desktop / Start-menu shortcuts and turns on start-with-Windows. The first run takes 3–5 minutes.
3. Your dashboard opens at **http://127.0.0.1:8765**.

> Keep the folder where you installed it. If you move it later, run `install.bat` again to refresh the shortcuts.

## Set up (in the dashboard → **Settings**)

| Setting | Why | Where to get it |
|---|---|---|
| **What you're looking for** | Job titles, seniority, location, keywords to include/exclude | Type them, e.g. `Frontend Developer, React Developer` |
| **About you** | Name, headline, phone, links used to sign your emails | Type them |
| **Your CV** | Attached to every email and used for matching | Upload a PDF or Word (.docx) file with real text (not a scanned image) |
| **Gmail** | Sends applications and reads replies | Turn on [2-Step Verification](https://myaccount.google.com/security), then create an [App Password](https://myaccount.google.com/apppasswords) and paste it here |
| **AI writing** *(optional, recommended)* | Writes a tailored email for each job and scores jobs smarter | Free Gemini key from [Google AI Studio](https://aistudio.google.com/apikey), or an Anthropic / OpenAI key |
| **Hiring posts** *(optional)* | Reads hiring posts on LinkedIn and in Facebook groups you're a member of | Click **Sign in** and log in yourself in the window that opens |
| **Automation** | How often to search, emails per day, minimum score, auto-send vs. approve | Defaults are fine to start |

**Nothing is sent without you by default.** JobHunter prepares each email and waits: open **Jobs → Ready to send**, click a job, then **Review and send email**. When you trust it, switch **Settings → Automation** to *"Send my application automatically"*.

### Connect Gmail (step by step)

1. Open [myaccount.google.com/security](https://myaccount.google.com/security) and turn on **2-Step Verification**.
2. Open [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords), name it `JobHunter`, click **Create** and copy the 16 letters.
3. In **Settings → Gmail**, enter your Gmail address, paste the 16 letters, click **Connect Gmail**.
4. Click **Send a test email to myself** to check it works.

### Connect AI: Google Gemini (free)

1. Open [aistudio.google.com/apikey](https://aistudio.google.com/apikey), sign in with any Google account, click **Create API key** and copy it.
2. In **Settings → AI writing**, choose **Google Gemini**, paste the key in **API key**, leave **Model** empty.
3. Click **Test**, then **Save**.

Prefer Claude or ChatGPT? Choose **Anthropic Claude** ([get a key](https://console.anthropic.com/settings/keys)) or **OpenAI** ([get a key](https://platform.openai.com/api-keys)). Both are paid.

### Connect LinkedIn & Facebook (optional)

This lets JobHunter read *"we're hiring"* posts on LinkedIn and in your Facebook groups, take the email from the post and apply. Searching **LinkedIn Jobs** already works without signing in.

1. Go to **Settings → Hiring posts**.
2. Next to **LinkedIn posts** click **Sign in**. A browser window opens: log in yourself. It closes by itself a few seconds after you're in.
3. Turn on the **LinkedIn posts** switch.
4. For Facebook, do the same next to **Facebook groups**, then paste the links of groups you're a member of (one per line).
5. Click **Save**. To try it now, click **Read posts now**.

> **Why only twice a day?** LinkedIn and Facebook can restrict accounts that look automated. To keep your account safe, posts are read **at most twice a day** (between 10 AM and 10 PM, at least 5 hours apart), a couple of pages each time, at a human pace. If a site shows a security check or signs you out, JobHunter **turns post reading off by itself** and tells you. JobHunter never sees your password; only the login session is kept in your local `data` folder.

## Daily use

| You want to… | Do this |
|---|---|
| Open the dashboard | Double-click the **JobHunter** icon on your Desktop, or go to http://127.0.0.1:8765 |
| Run it | Nothing to do: it starts by itself when you sign in to Windows (blue icon near the clock) |
| Pause automatic emails | Right-click the tray icon → **Paused** |
| Search right now | Right-click the tray icon → **Search now** |
| Stop it completely | Right-click the tray icon → **Quit**, or run `stop.bat` |
| Add a job someone sent you on WhatsApp/Telegram | Dashboard → **Add a job post**, paste the text |

Closing the browser tab does **not** stop JobHunter; it keeps working in the background.

## Privacy and security

- **No server, no account, no telemetry.** JobHunter only talks to the job sites, Gmail, and the AI provider you choose.
- **Passwords and API keys** (Gmail App Password, AI key) are stored in **Windows Credential Manager**, never in the project folder.
- **Your data** (jobs database, CV copy, browser login for LinkedIn/Facebook, logs) lives in the `data/` folder, which is ignored by git. Don't share that folder.
- For LinkedIn/Facebook posts, **you** log in yourself in a real browser window; JobHunter never sees your password.

## Files

| File | What it does |
|---|---|
| `install.bat` | One-time setup (Python env, dependencies, shortcuts, start-with-Windows) |
| `start.bat` | Start JobHunter and open the dashboard (same as the Desktop icon) |
| `stop.bat` | Stop JobHunter |
| `uninstall.bat` | Remove the shortcuts and start-with-Windows (your `data/` folder is kept) |
| `run.py` | The launcher (web server + tray icon + background scheduler) |
| `jobhunter/` | The app: sources, matching, email, AI, storage |
| `static/` | The dashboard UI |
| `tests/` | Automated tests |

## Troubleshooting

- **Dashboard doesn't open:** run `start.bat`, then check `data\jobhunter.log`.
- **"Auto-apply is waiting":** connect Gmail and upload your CV in Settings.
- **"Your CV file is missing":** upload your CV again in Settings.
- **Gmail won't connect:** use an *App Password* (16 letters), not your normal Gmail password, and make sure 2-Step Verification is on.
- **Port 8765 is busy:** set the environment variable `JOBHUNTER_PORT` to another port.

## For developers

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest tests
```

Tests run against a temporary data folder and a local fake mail server. They never use your real Credential Manager, Gmail or data.

## Responsible use

JobHunter sends real emails from your account. Review your template and settings, keep the daily limit reasonable, and respect each website's terms of service. The LinkedIn/Facebook features read pages with your own logged-in session at a slow pace. Use them at your own discretion. You are responsible for the emails sent from your account.

## Support the project

If JobHunter saved you time or landed you an interview:

- ⭐ **Star this repo** so more people find it
- 🐛 Report bugs or ideas in [Issues](../../issues)
- 🔁 Share it with a friend who's job hunting

## License

[MIT](LICENSE)

---

<p align="center">Made with ❤️ by <b>Khaled Qandel</b></p>

---

## بالعربي باختصار

**JobHunter** برنامج بيشتغل على اللابتوب بتاعك (ويندوز). بيدوّر على وظايف طول اليوم، ويقارن كل وظيفة بالـ CV بتاعك. لو الوظيفة فيها إيميل، بيبعت لها إيميل مكتوب مخصوص للوظيفة ومعاه الـ CV. ولو لازم تقدّم بنفسك، بيبعتلك إشعار. وكمان بيتابع الجيميل ويقولك مين رد.

1. نزّل المشروع (**Code ← Download ZIP**) وفك الضغط.
2. دبل كليك على **`install.bat`**.
3. من صفحة **Settings**: اكتب الوظايف اللي بتدوّر عليها، وارفع الـ CV، ووصّل الجيميل بـ App Password، وضيف مفتاح Gemini المجاني (اختياري). ولو عايز، وصّل لينكدإن وفيسبوك من **Hiring posts**. البوستات بتتقري مرتين بس في اليوم عشان حسابك مايتقفلش.
4. البرنامج مش هيبعت حاجة من غير موافقتك: من **Jobs ← Ready to send** راجع الإيميل ودوس إرسال. ولما تطمن، تقدر تخليه يبعت أوتوماتيك من **Settings ← Automation**.

كل بياناتك والباسوردات بتفضل على جهازك، ومفيش أي حاجة بتترفع على أي سيرفر. الشرح الكامل خطوة بخطوة: [khaled1907.github.io/Job_Hunter/docs/guide.html](https://khaled1907.github.io/Job_Hunter/docs/guide.html)

لو البرنامج فادك، ادّيله ⭐ على GitHub عشان يوصل لناس أكتر.

<p align="center">اتعمل بـ ❤️ بواسطة <b>خالد قنديل</b></p>
