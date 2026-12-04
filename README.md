<p align="center"><img src="static/icon.png" width="96" alt="JobHunter"></p>

<h1 align="center">JobHunter</h1>

<p align="center"><b><a href="#english">English</a></b> · <b><a href="#العربية">العربية</a></b></p>

<p align="center">📖 <a href="https://khaled1907.github.io/Job_Hunter/docs/guide.html">Step-by-step guide · الشرح خطوة بخطوة</a></p>

---

## English

**A job-search assistant that runs on your own Windows laptop.** It searches job sites all day, scores each job against your CV, prepares a tailored application email (with your CV attached) when a job lists an email, alerts you about jobs you have to apply to yourself, and tells you when companies reply.

Everything runs locally. Your CV, your data and your passwords stay on your machine.

⭐ **If JobHunter helps you, please star this repo.** It helps other job seekers find it.

### Features

- **Searches for you, all day.** LinkedIn Jobs (latest postings), Wuzzuf, Remotive, Jobicy, RemoteOK and Arbeitnow, plus hiring posts on LinkedIn and Facebook groups (optional).
- **Scores every job against your CV**: role, skills, seniority, location and work type. Senior or unrelated jobs are skipped.
- **Prepares an application email** written for that job, with your CV attached, and sends it when you approve it (or fully automatically, if you turn that on).
- **Alerts you on Windows** when a good job needs you to apply yourself (Easy Apply / website forms), so you're early.
- **Tracks replies** in your Gmail and labels them: interview, rejection, question or auto-reply.
- **Safety rails**: daily email limit, never emails the same address twice in a month, a final check before every automatic email, a test mode, and it refuses to send if your CV file is missing.
- **Optional AI writing** with Google Gemini (free key), Anthropic Claude or OpenAI.

### Requirements

- Windows 10 or 11
- Python 3.10+ (the installer installs it for you if it's missing)
- A Gmail account with 2-Step Verification (needed to send emails and read replies)
- Google Chrome or Microsoft Edge (only for the optional LinkedIn/Facebook posts feature)

### Install (one time)

1. **Download** this repository: green **Code** button → **Download ZIP**, then extract it somewhere permanent, e.g. `Documents\JobHunter`.
   Or with git:
   ```powershell
   git clone https://github.com/khaled1907/Job_Hunter.git
   ```
2. **Double-click `install.bat`.** It creates a private Python environment, installs the dependencies, adds Desktop / Start-menu shortcuts and turns on start-with-Windows. The first run takes 3–5 minutes.
3. Your dashboard opens at **http://127.0.0.1:8765**.

> Keep the folder where you installed it. If you move it later, run `install.bat` again to refresh the shortcuts.

### Set up (in the dashboard → **Settings**)

| Setting | Why | Where to get it |
|---|---|---|
| **What you're looking for** | Job titles, seniority, location, keywords to include/exclude | Type them, e.g. `Frontend Developer, React Developer` |
| **About you** | Name, headline, phone, links used to sign your emails | Type them |
| **Your CV** | Attached to every email and used for matching | Upload a PDF or Word (.docx) file with real text (not a scanned image) |
| **Gmail** | Sends applications and reads replies | See *Connect Gmail* below |
| **AI writing** *(optional, recommended)* | Writes a tailored email for each job and scores jobs smarter | See *Connect AI* below |
| **Hiring posts** *(optional)* | Reads hiring posts on LinkedIn and in Facebook groups you're a member of | See *Connect LinkedIn & Facebook* below |
| **Automation** | How often to search, emails per day, minimum score, auto-send vs. approve | Defaults are fine to start |

**Nothing is sent without you by default.** JobHunter prepares each email and waits: open **Jobs → Ready to send**, click a job, then **Review and send email**. When you trust it, switch **Settings → Automation** to *"Send my application automatically"*.

#### Connect Gmail

1. Open [myaccount.google.com/security](https://myaccount.google.com/security) and turn on **2-Step Verification**.
2. Open [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords), name it `JobHunter`, click **Create** and copy the 16 letters.
3. In **Settings → Gmail**, enter your Gmail address, paste the 16 letters, click **Connect Gmail**.
4. Click **Send a test email to myself** to check it works.

#### Connect AI: Google Gemini (free)

1. Open [aistudio.google.com/apikey](https://aistudio.google.com/apikey), sign in with any Google account, click **Create API key** and copy it.
2. In **Settings → AI writing**, choose **Google Gemini**, paste the key in **API key**, leave **Model** empty.
3. Click **Test**, then **Save**.

Prefer Claude or ChatGPT? Choose **Anthropic Claude** ([get a key](https://console.anthropic.com/settings/keys)) or **OpenAI** ([get a key](https://platform.openai.com/api-keys)). Both are paid.

#### Connect LinkedIn & Facebook (optional)

This lets JobHunter read *"we're hiring"* posts on LinkedIn and in your Facebook groups, take the email from the post and apply. Searching **LinkedIn Jobs** already works without signing in.

1. Go to **Settings → Hiring posts**.
2. Next to **LinkedIn posts** click **Sign in**. A browser window opens: log in yourself. It closes by itself a few seconds after you're in.
3. Turn on the **LinkedIn posts** switch.
4. For Facebook, do the same next to **Facebook groups**, then paste the links of groups you're a member of (one per line).
5. Click **Save**. To try it now, click **Read posts now**.

> **Why only twice a day?** LinkedIn and Facebook can restrict accounts that look automated. To keep your account safe, posts are read **at most twice a day** (between 10 AM and 10 PM, at least 5 hours apart), a couple of pages each time, at a human pace. If a site shows a security check or signs you out, JobHunter **turns post reading off by itself** and tells you. JobHunter never sees your password; only the login session is kept in your local `data` folder.

### Daily use

| You want to… | Do this |
|---|---|
| Open the dashboard | Double-click the **JobHunter** icon on your Desktop, or go to http://127.0.0.1:8765 |
| Run it | Nothing to do: it starts by itself when you sign in to Windows (icon near the clock) |
| Pause automatic emails | Right-click the tray icon → **Paused** |
| Search right now | Right-click the tray icon → **Search now** |
| Stop it completely | Right-click the tray icon → **Quit**, or run `stop.bat` |
| Add a job someone sent you on WhatsApp/Telegram | Dashboard → **Add a job post**, paste the text |

Closing the browser tab does **not** stop JobHunter; it keeps working in the background.

### Privacy and security

- **No server, no account, no telemetry.** JobHunter only talks to the job sites, Gmail, and the AI provider you choose.
- **Passwords and API keys** (Gmail App Password, AI key) are stored in **Windows Credential Manager**, never in the project folder.
- **Your data** (jobs database, CV copy, browser login for LinkedIn/Facebook, logs) lives in the `data/` folder, which is ignored by git. Don't share that folder.
- For LinkedIn/Facebook posts, **you** log in yourself in a real browser window; JobHunter never sees your password.

### Files

| File | What it does |
|---|---|
| `install.bat` | One-time setup (Python env, dependencies, shortcuts, start-with-Windows) |
| `start.bat` | Start JobHunter and open the dashboard (same as the Desktop icon) |
| `stop.bat` | Stop JobHunter |
| `uninstall.bat` | Remove the shortcuts and start-with-Windows (your `data/` folder is kept) |
| `run.py` | The launcher (web server + tray icon + background scheduler) |
| `jobhunter/` | The app: sources, matching, email, AI, storage |
| `static/` | The dashboard UI (replace `static/icon.png` to change the app icon) |
| `tests/` | Automated tests |

### Troubleshooting

- **Dashboard doesn't open:** run `start.bat`, then check `data\jobhunter.log`.
- **"Auto-apply is waiting":** connect Gmail and upload your CV in Settings.
- **"Your CV file is missing":** upload your CV again in Settings.
- **Gmail won't connect:** use an *App Password* (16 letters), not your normal Gmail password, and make sure 2-Step Verification is on.
- **Port 8765 is busy:** set the environment variable `JOBHUNTER_PORT` to another port.

### For developers

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest tests
```

Tests run against a temporary data folder and a local fake mail server. They never use your real Credential Manager, Gmail or data.

### Responsible use

JobHunter sends real emails from your account. Review your template and settings, keep the daily limit reasonable, and respect each website's terms of service. The LinkedIn/Facebook features read pages with your own logged-in session at a slow pace. Use them at your own discretion. You are responsible for the emails sent from your account.

### Support the project

If JobHunter saved you time or landed you an interview:

- ⭐ **Star this repo** so more people find it
- 🐛 Report bugs or ideas in [Issues](../../issues)
- 🔁 Share it with a friend who's job hunting

### License

[MIT](LICENSE)

<p align="center">Made with ❤️ by <b>Khaled Qandel</b></p>

---

<div dir="rtl">

## العربية

**برنامج بيساعدك تدوّر على شغل، وبيشتغل على اللابتوب بتاعك (ويندوز).** بيدوّر على وظايف طول اليوم، ويقارن كل وظيفة بالـ CV بتاعك. لو الوظيفة فيها إيميل، بيجهّز إيميل مكتوب مخصوص ليها ومعاه الـ CV. ولو لازم تقدّم بنفسك، بيبعتلك إشعار. وكمان بيقولك لما الشركات ترد.

كل حاجة بتشتغل على جهازك. الـ CV وبياناتك والباسوردات بتفضل عندك.

⭐ **لو البرنامج فادك، ادّيله Star على GitHub** عشان يوصل لناس أكتر بيدوّروا على شغل.

### المميزات

- **بيدوّر بدالك طول اليوم** في LinkedIn Jobs (أحدث الوظايف) وWuzzuf وRemotive وJobicy وRemoteOK وArbeitnow، وكمان بوستات التوظيف على لينكدإن وجروبات فيسبوك (اختياري).
- **بيقارن كل وظيفة بالـ CV بتاعك**: المسمى الوظيفي، والمهارات، والمستوى، والمكان، ونوع الشغل. والوظايف السينيور أو اللي مالهاش علاقة بيستبعدها.
- **بيجهّز إيميل التقديم** مكتوب مخصوص للوظيفة ومعاه الـ CV، وبيبعته لما توافق (أو أوتوماتيك لو فعّلت ده).
- **بيبعتلك إشعار ويندوز** لما يلاقي وظيفة كويسة محتاجة تقدّم عليها بنفسك (Easy Apply أو فورم على الموقع)، عشان تلحقها بدري.
- **بيتابع الردود** في الجيميل ويصنّفها: مقابلة، رفض، سؤال، أو رد أوتوماتيك.
- **حماية**: حد أقصى للإيميلات في اليوم، ومش بيبعت لنفس الإيميل مرتين في نفس الشهر، وبيعمل مراجعة أخيرة قبل أي إيميل أوتوماتيك، وفيه Test mode، ومش بيبعت لو ملف الـ CV مش موجود.
- **كتابة بالـ AI (اختياري)** بـ Google Gemini (مفتاح ببلاش) أو Anthropic Claude أو OpenAI.

### المتطلبات

- ويندوز 10 أو 11
- Python 3.10 أو أحدث (البرنامج بينزّله لوحده لو مش موجود)
- حساب جيميل مفعّل عليه 2-Step Verification (عشان يبعت الإيميلات ويقرأ الردود)
- Google Chrome أو Microsoft Edge (لميزة بوستات لينكدإن وفيسبوك الاختيارية بس)

### التسطيب (مرة واحدة)

1. **نزّل المشروع**: الزرار الأخضر **Code** وبعدين **Download ZIP**، وفك الضغط في فولدر هتسيبه على طول، مثلاً `Documents\JobHunter`. أو بـ git:
   `git clone https://github.com/khaled1907/Job_Hunter.git`
2. **دبل كليك على `install.bat`.** بيعمل بيئة Python خاصة بالبرنامج، وبيسطّب المكتبات، وبيعمل اختصار على الديسكتوب وقائمة Start، وبيخلّيه يشتغل مع الويندوز. أول مرة بتاخد من ٣ لـ ٥ دقايق.
3. الداشبورد هيفتح على **http://127.0.0.1:8765**.

> سيب الفولدر في مكانه. لو نقلته بعدين، شغّل `install.bat` تاني عشان الاختصارات تتظبط.

### الإعدادات (من الداشبورد ← **Settings**)

| الإعداد | ليه | منين |
|---|---|---|
| **What you're looking for** | المسميات الوظيفية، والمستوى، والمكان، وكلمات تدخل أو تتشال | اكتبها، مثلاً `Frontend Developer, React Developer` |
| **About you** | اسمك ورقمك ولينكاتك، بتتكتب في آخر الإيميل | اكتبها |
| **Your CV** | بيتبعت مع كل إيميل وبيتقارن بكل وظيفة | ارفع PDF أو Word (.docx) فيه كلام حقيقي، مش صورة |
| **Gmail** | بيبعت الإيميلات ويقرأ الردود | شوف *وصّل الجيميل* تحت |
| **AI writing** *(اختياري، بس مهم)* | بيكتب إيميل مخصوص لكل وظيفة وبيقيّم الوظايف أحسن | شوف *وصّل الـ AI* تحت |
| **Hiring posts** *(اختياري)* | بيقرأ بوستات التوظيف على لينكدإن وفي جروبات فيسبوك اللي إنت عضو فيها | شوف *وصّل لينكدإن وفيسبوك* تحت |
| **Automation** | كل قد إيه يدوّر، وكام إيميل في اليوم، وأقل تقييم، وإرسال أوتوماتيك ولا بموافقتك | الإعدادات الافتراضية كويسة للبداية |

**البرنامج مش بيبعت حاجة من غير موافقتك.** بيجهّز كل إيميل ويستنى: افتح **Jobs ← Ready to send**، ودوس على الوظيفة، وبعدين **Review and send email**. ولما تطمن، غيّر **Settings ← Automation** لـ *"Send my application automatically"*.

#### وصّل الجيميل

1. افتح [myaccount.google.com/security](https://myaccount.google.com/security) وفعّل **2-Step Verification**.
2. افتح [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)، واكتب اسم `JobHunter`، ودوس **Create**، وانسخ الـ ١٦ حرف.
3. في **Settings ← Gmail**، اكتب إيميلك، والزق الـ ١٦ حرف، ودوس **Connect Gmail**.
4. دوس **Send a test email to myself** عشان تتأكد إنه شغال.

#### وصّل الـ AI: Google Gemini (ببلاش)

1. افتح [aistudio.google.com/apikey](https://aistudio.google.com/apikey)، وسجّل دخول بأي حساب جوجل، ودوس **Create API key**، وانسخ المفتاح.
2. في **Settings ← AI writing**، اختار **Google Gemini**، والزق المفتاح في **API key**، وسيب **Model** فاضي.
3. دوس **Test**، وبعدين **Save**.

بتفضّل Claude أو ChatGPT؟ اختار **Anthropic Claude** ([المفتاح من هنا](https://console.anthropic.com/settings/keys)) أو **OpenAI** ([المفتاح من هنا](https://platform.openai.com/api-keys)). الاتنين بفلوس.

#### وصّل لينكدإن وفيسبوك (اختياري)

ده بيخلّي البرنامج يقرأ بوستات *"we're hiring"* على لينكدإن وفي جروبات فيسبوك، وياخد الإيميل من البوست ويقدّم. البحث في **LinkedIn Jobs** شغال أصلاً من غير تسجيل دخول.

1. ادخل على **Settings ← Hiring posts**.
2. جنب **LinkedIn posts** دوس **Sign in**. هيفتح شباك متصفح: سجّل دخول بنفسك. الشباك هيقفل لوحده بعد ثواني من ما تدخل.
3. شغّل زرار **LinkedIn posts**.
4. لفيسبوك اعمل نفس الحاجة جنب **Facebook groups**، وبعدين الزق لينكات الجروبات اللي إنت عضو فيها (كل لينك في سطر).
5. دوس **Save**. ولو عايز تجرب دلوقتي، دوس **Read posts now**.

> **ليه مرتين بس في اليوم؟** لينكدإن وفيسبوك ممكن يقيّدوا الحسابات اللي شكلها أوتوماتيك. عشان حسابك يفضل في أمان، البوستات بتتقري **مرتين بالكتير في اليوم** (ما بين ١٠ الصبح و١٠ بالليل، وبين كل مرة والتانية ٥ ساعات على الأقل)، وكام صفحة بس كل مرة، وبسرعة شبه البني آدم. ولو أي موقع طلب security check أو عملك تسجيل خروج، البرنامج **بيقفل قراءة البوستات لوحده** ويقولك. البرنامج عمره ما بيشوف الباسورد بتاعك، واللي بيتحفظ بس هو جلسة الدخول في فولدر `data` عندك.

### الاستخدام اليومي

| عايز… | اعمل كده |
|---|---|
| تفتح الداشبورد | دبل كليك على أيقونة **JobHunter** على الديسكتوب، أو افتح http://127.0.0.1:8765 |
| تشغّله | مش محتاج تعمل حاجة: بيشتغل لوحده مع الويندوز (أيقونة جنب الساعة) |
| توقف الإرسال مؤقتاً | كليك يمين على الأيقونة جنب الساعة ← **Paused** |
| يدوّر دلوقتي | كليك يمين على الأيقونة ← **Search now** |
| تقفله خالص | كليك يمين على الأيقونة ← **Quit**، أو شغّل `stop.bat` |
| تضيف وظيفة حد بعتهالك على واتساب أو تيليجرام | من الداشبورد ← **Add a job post**، والزق الكلام |

قفل صفحة المتصفح **مش** بيقفل البرنامج، هو بيفضل شغال في الخلفية.

### الخصوصية والأمان

- **مفيش سيرفر ولا حساب ولا تتبع.** البرنامج بيكلّم بس مواقع الوظايف والجيميل وشركة الـ AI اللي إنت تختارها.
- **الباسوردات والمفاتيح** (App Password بتاع الجيميل ومفتاح الـ AI) متخزنة في **Windows Credential Manager**، عمرها ما بتتحط في فولدر المشروع.
- **بياناتك** (قاعدة بيانات الوظايف، ونسخة الـ CV، وجلسة دخول لينكدإن وفيسبوك، والسجلات) موجودة في فولدر `data/`، وgit بيتجاهله. ماتشاركهوش مع حد.
- في بوستات لينكدإن وفيسبوك، **إنت** اللي بتسجّل الدخول بنفسك في شباك متصفح حقيقي، والبرنامج عمره ما بيشوف الباسورد.

### الملفات

| الملف | بيعمل إيه |
|---|---|
| `install.bat` | التسطيب لأول مرة (بيئة Python، والمكتبات، والاختصارات، والتشغيل مع الويندوز) |
| `start.bat` | يشغّل البرنامج ويفتح الداشبورد (زي أيقونة الديسكتوب بالظبط) |
| `stop.bat` | يقفل البرنامج |
| `uninstall.bat` | يشيل الاختصارات والتشغيل مع الويندوز (فولدر `data/` بيفضل زي ما هو) |
| `run.py` | المشغّل (سيرفر الويب والأيقونة اللي جنب الساعة والجدولة في الخلفية) |
| `jobhunter/` | البرنامج نفسه: المصادر، والمقارنة، والإيميل، والـ AI، والتخزين |
| `static/` | واجهة الداشبورد (غيّر `static/icon.png` لو عايز تغيّر أيقونة البرنامج) |
| `tests/` | الاختبارات الأوتوماتيك |

### لو في مشكلة

- **الداشبورد مش بيفتح:** شغّل `start.bat`، وبعدين بص في `data\jobhunter.log`.
- **مكتوب "Auto-apply is waiting":** وصّل الجيميل وارفع الـ CV من Settings.
- **مكتوب "Your CV file is missing":** ارفع الـ CV تاني من Settings.
- **الجيميل مش بيتوصل:** استخدم *App Password* (١٦ حرف)، مش باسورد الجيميل العادي، واتأكد إن 2-Step Verification شغال.
- **البورت 8765 مشغول:** حط متغير البيئة `JOBHUNTER_PORT` على بورت تاني.

### للمطورين

`.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`

`.venv\Scripts\python.exe -m pytest tests`

الاختبارات بتشتغل على فولدر بيانات مؤقت وسيرفر إيميل وهمي، وعمرها ما بتلمس Credential Manager أو الجيميل أو بياناتك الحقيقية.

### الاستخدام بمسؤولية

البرنامج بيبعت إيميلات حقيقية من حسابك. راجع القالب والإعدادات، وخلي الحد اليومي معقول، واحترم شروط استخدام كل موقع. ميزة لينكدإن وفيسبوك بتقرأ الصفحات بجلسة الدخول بتاعتك وبسرعة بطيئة، واستخدامها على مسؤوليتك. وإنت المسؤول عن الإيميلات اللي بتتبعت من حسابك.

### ادعم المشروع

لو البرنامج وفّر وقتك أو جابلك مقابلة:

- ⭐ **ادّي المشروع Star** عشان يوصل لناس أكتر
- 🐛 بلّغ عن أي مشكلة أو فكرة في [Issues](../../issues)
- 🔁 شاركه مع صاحبك اللي بيدوّر على شغل

### الرخصة

[MIT](LICENSE)

<p align="center">اتعمل بـ ❤️ بواسطة <b>خالد قنديل</b></p>

</div>
