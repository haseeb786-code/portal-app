# 🎓 ODOCUST Academic Monitoring & Notification Agent

An intelligent, autonomous personal assistant that continuously monitors your **CUST Student Portal (ODOCUST / Tasjeel)** (`https://odoo.cust.edu.pk`), tracks all your courses, detects new assignments, projects, quizzes, and announcements, calculates approaching deadlines, tracks submission status, and delivers **smart WhatsApp alerts and reminders directly to your phone**.

[![CI](https://github.com/haseeb786-code/portal-app/actions/workflows/ci.yml/badge.svg)](https://github.com/haseeb786-code/portal-app/actions/workflows/ci.yml)
[![CodeQL](https://github.com/haseeb786-code/portal-app/actions/workflows/codeql.yml/badge.svg)](https://github.com/haseeb786-code/portal-app/actions/workflows/codeql.yml)
[![Release](https://img.shields.io/github/v/release/haseeb786-code/portal-app?color=blue)](https://github.com/haseeb786-code/portal-app/releases)
[![Contributors](https://img.shields.io/github/contributors/haseeb786-code/portal-app?color=brightgreen)](https://github.com/haseeb786-code/portal-app/graphs/contributors)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Good First Issues](https://img.shields.io/github/issues/haseeb786-code/portal-app/good%20first%20issue?color=7057ff&label=good%20first%20issues)](https://github.com/haseeb786-code/portal-app/labels/good%20first%20issue)

## ⚡ Try It in 10 Seconds (Zero-Credential Offline Demo)

No student account, `.env` file, or external API key required! Run the built-in offline simulation using only Python 3.10+ stdlib:

```sh
python demo.py
```

It creates a temporary SQLite database, seeds synthetic courses and deadlines, evaluates reminder thresholds, computes final-exam grade targets, checks sessional margin alerts, and prints a sample daily briefing.

---

## 🤝 Contribute without a student account

All core parsers, GPA calculators, reminder schedules, priority classifiers, and database modules can be tested **100% offline** with synthetic data—no portal login, phone number, or API keys needed.

* Browse open **[`good first issue`](https://github.com/haseeb786-code/portal-app/labels/good%20first%20issue)** and **[`help wanted`](https://github.com/haseeb786-code/portal-app/labels/help%20wanted)** tickets—each includes a 3–5 line offline reproduction snippet.
* Read **[CONTRIBUTING.md](CONTRIBUTING.md)** for test commands and PR guidelines.

Check open pull requests before starting so work isn't duplicated. Use synthetic inputs, include a focused regression test, and keep real credentials or student records out of public commits.

---

## 🚀 Key Features

* **Continuous Automated Monitoring**: Checks the portal in the background every X minutes (default: 15 min, fully configurable) with near-zero memory footprint (< 30 MB).
* **Multi-Course Auto-Discovery**: Automatically extracts and maps all currently enrolled subjects from your dashboard (e.g. Design Project, Database Systems, Software Engineering).
* **Smart Deduplication**: Persistent SQLite database tracks every seen activity, hash, and status. **Zero duplicate spam.**
* **Intelligent Deadline Reminders**: Configurable countdown reminders (e.g. 72h, 48h, 24h, 12h, 6h, 3h, 1h). **Automatically ceases reminders once a task is submitted.**
* **Submission Status Verification**: Distinguishes between `Not Submitted`, `Submitted`, `Late Submitted`, and `Graded`. Alerts you immediately when a submission is successfully recorded or if an unsubmitted deadline approaches.
* **Smart Priority Engine**:
  * 🔴 **CRITICAL**: Deadlines < 24h, submission failure alerts, deadline moved earlier, urgent announcements.
  * 🟠 **HIGH**: Deadlines within 2–3 days, new projects (FYP, Capstone), new assignments.
  * 🟡 **NORMAL**: New assignments with plenty of time, general announcements.
  * 🟢 **LOW**: Informational lecture notes, course materials, slides.
* **Daily Academic Morning Briefing**: Automated morning summary on WhatsApp summarizing new items, upcoming deadlines, pending submissions, and completed tasks.
* **Interactive Local Dashboard**: Modern web UI running on `http://127.0.0.1:8080` with KPI cards, deadline countdown timeline, course grid, activity table, WhatsApp dispatch logs, and live settings management.
* **Multiple WhatsApp Gateways**: Built-in support for:
  1. **CallMeBot** (100% Free for personal WhatsApp, setup in 30 seconds)
  2. **Twilio WhatsApp API** (Enterprise-grade sandbox & official API)
  3. **Green-API** (Cloud gateway for personal/business accounts)
  4. **Console / Dashboard Log** (Local testing & zero-API verification)
* **🤖 Autonomous AI Document Summarizer**: Parses any uploaded PDF, Word document, or Excel spreadsheet (`pypdf`, `python-docx`, `openpyxl`) and generates a crisp **2–3 line executive brief** explaining the core task, deliverables, and due date. Powered by **Gemini 3.8 Flash** with instant offline heuristic fallback.
* **📊 CUST Degree & GPA Simulator Engine**: Simulates graduating CGPA, calculates exactly what scores you need in final exams to hit target letter grades (A, A-, B+), and provides strategic advising for high-leverage courses like FYP.
* **💬 Interactive AI Academic Copilot**: Embedded conversational assistant in the web dashboard answering questions about upcoming deadlines, course strategies, and document contents in real-time.

---

## 🛠️ Technical Architecture

```text
       ODOCUST Student Portal (Odoo 15 @ odoo.cust.edu.pk)
                                │
                 [Authenticated Session Handler]
                 (CSRF extraction, auto re-login,
                  90-day cookie cache persistence)
                                │
                                ▼
                    [Academic Monitor Agent]
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
[Dashboard Course Discovery]               [Course Scraper & Parser]
  - Discovers all enrolled subjects          - /student/course/info (News)
  - Detects course codes & hashes            - /student/course/submission (Tasks)
                                             - /student/course/assessment (Quizzes)
                                                        │
                                                        ▼
                                            [State & Diff Analyzer]
                                            (Compares against SQLite DB)
                                                        │
                                                        ▼
                                             [Academic Activity DB]
                                             (WAL Mode SQLite Persistence)
                                                        │
                      ┌─────────────────────────────────┴────────────────────────┐
                      ▼                                                          ▼
          [Deadline & Priority Engine]                               [FastAPI Local Dashboard]
          - Evaluates remaining hours                                 - Overview KPIs & stats
          - Matches 72h/48h/24h/12h checkpoints                       - Interactive timeline
          - Halts alerts on submission                                - Course cards & task table
                      │                                               - Live Settings Manager
                      ▼                                                          │
          [WhatsApp Dispatcher] ─────────────────────────────────────────────────┘
          (CallMeBot / Twilio / Green-API)
                      │
                      ▼
               Student's Phone
```

---

## 📦 Setup & Installation

### 1. Prerequisites
- Python 3.10+ (Python 3.14+ supported)
- Windows / macOS / Linux

### 2. Configure Environment
Copy `.env.example` to `.env`:
```powershell
cp .env.example .env
```
Open `.env` and fill in your details:
```ini
# Portal Credentials
ODOCUST_BASE_URL=https://odoo.cust.edu.pk
ODOCUST_USERNAME=BSEXXXXXX
ODOCUST_PASSWORD=YourPortalPassword

# Optional: If you prefer browser cookie instead of password:
ODOCUST_SESSION_ID=

# Monitoring Frequency & Checkpoints
CHECK_INTERVAL_MINUTES=15
REMINDER_HOURS=72,48,24,12,6,3,1

# WhatsApp Configuration (Pick one provider)
WHATSAPP_PROVIDER=callmebot
WHATSAPP_TO_NUMBER=+923001234567

# If using CallMeBot (Easiest free option for personal numbers):
CALLMEBOT_PHONE=+923001234567
CALLMEBOT_API_KEY=your_callmebot_api_key
```

### 3. Quick Free WhatsApp Setup (CallMeBot)
1. Add the phone number **`+34 941 83 04 22`** to your phone contacts (name it "CallMeBot").
2. Send this exact message to it on WhatsApp:
   ```text
   I allow callmebot to send me messages
   ```
3. CallMeBot will reply within seconds with your unique **`apikey`** (e.g. `1234567`).
4. Paste that API key into your `.env` file under `CALLMEBOT_API_KEY`.

---

## 🏃 Running the Agent

### Windows (1-Click)
Double-click `start_agent.bat` or run:
```powershell
.\start_agent.bat
```

### Manual Command Line
```powershell
.\.venv\Scripts\python.exe main.py
```

Once running:
- Open your browser at **`http://127.0.0.1:8080`** to access the live dashboard!
- The background worker will run immediately, crawl your enrolled subjects, detect any new activities, and schedule all deadline countdowns.

---

## 🧪 Running the Test Suite

From the repository root, activate the virtual environment and install the dependencies from `requirements.txt`. Run all test modules with discovery so newly added files are included.

```sh
python -m unittest discover -s . -p "test*.py"
```

Look for `OK` and a nonzero test count. You can run the existing deadline test on its own while working on reminders.

```sh
python -m unittest test_suite.TestAcademicMonitor.test_deadline_reminders
```

Run these tests in a clean checkout without a personal `.env` file. You do not need to start the agent.


---

## 🌟 Community & Contributing

`portal-app` is maintained by [@haseeb786-code](https://github.com/haseeb786-code) and built with contributions from **40+ open-source developers** around the world!

* Looking for a beginner-friendly Python PR? Browse our [`good first issue`](https://github.com/haseeb786-code/portal-app/labels/good%20first%20issue) tickets — every issue is reproducible offline with stdlib `unittest` and no credentials.
* Have an idea or question? Join [GitHub Discussions](https://github.com/haseeb786-code/portal-app/discussions).
* **Stay Updated:** If this project helped you or you enjoyed contributing, feel free to **⭐ Star the repo** and follow **[@haseeb786-code](https://github.com/haseeb786-code)** to catch new releases and open-source projects!

---

## 📄 License

Distributed under the [MIT License](LICENSE).
