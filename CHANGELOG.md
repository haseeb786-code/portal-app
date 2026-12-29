# Changelog

All notable changes to **ODOCUST Academic Portal Monitor (`portal-app`)** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-12-29

### Fixed
- Handled malformed `reminders_sent` JSON and non-integer reminder intervals safely in `core/database.py` and `engine/deadline.py` (#137, #158, #173).
- Sanitized backticks/brackets and `None` fields in Telegram margin and rubric alerts (#138, #141, #171).
- Skipped `__MACOSX/` metadata and empty ZIP members in `DocumentParser._extract_from_zip` (#148) and non-positive `max_chars` limits (#152).
- Persisted `activity_type` and `posted_date` updates in `Database.upsert_activity` (#147), returned `False`/HTTP 404 on missing mark deletes (#179), clamped/validated `attendance_pct` bounds (#162), and returned empty lists for non-positive limits (#150).
- Hardened `/api/rubric/upload-and-audit` filename handling (#163) and improved offline document summary / rubric parsing (#154, #161, #164, #174).
- Validated non-finite/non-positive inputs across `GPAEngine` and `MarginGuard` (#144, #149, #153, #176, #183).
- Classified `LATE_SUBMITTED` and negated portal statuses accurately across `PriorityClassifier`, `NotificationFormatter`, `OdoCustExtractor`, and `AcademicMonitorAgent` (#151, #159, #160, #166).
- Improved notification link omission, truncation whitespace trimming, and `Due Now` reminder labels (#145, #165, #181, #182).
- Hardened Twilio, Telegram, CallMeBot, and Green-API recipient/prefix normalization plus dashboard error checks (#178, #180, #185).
- Preserved literal regex characters during `.env` session ID updates in `OdoCustAuth._update_env_session_id` (#184).

### Community Contributors (40 External Contributors!)
Huge thank you to all 40 external open-source contributors who have shipped fixes and tests to `portal-app`:
`@AAD0098`, `@Alok345`, `@Anshieee`, `@AyushPaul26`, `@BloomCreativeGB`, `@Dezijer`, `@Kartikey22196`, `@KecenLi`, `@Kridha24`, `@Lohith2117`, `@Luffyfan789`, `@SHREYASJHA148`, `@Saadia751`, `@ShahadatTest`, `@Shiva-Chunbuk`, `@Thisismeyassine`, `@Viraj-Anand`, `@Xeron1337`, `@YousufJumani`, `@aaqilmohamedkt`, `@anushkasingh-commits`, `@blazze-dev`, `@cyber-suraj`, `@danielchristiancazares`, `@elmehdibajji45-lang`, `@freesialuo`, `@jayantkjais`, `@jeremyjpj0916`, `@k48561276-a11y`, `@karabarez`, `@kasapdev`, `@leofratu`, `@piyushkumarr16`, `@praveenkumar010`, `@renbudeOVO`, `@senarais`, `@shi1720`, `@sogav21`, `@stevef24`, `@sws168`.

## [1.1.0] - 2026-12-26

### Fixed
- Persisted classified activity priorities in SQLite before returning from `AcademicMonitorAgent.run_check_cycle` (#121).
- Calculated true droppable `marks_buffer` when `MarginGuard.compute_margin` receives empty grade entries (#124).
- Included Markdown (`.md`) drafts in ordered submission folder scans in `RubricAuditor.scan_submissions_folder` (#125).
- Kept completed/submitted/late-submitted assignments out of deadline-moved-earlier escalation in `PriorityClassifier.classify` (#131).
- Handled timezone-aware `datetime` deadlines cleanly in `AcademicActivity.remaining_hours`, `is_overdue`, and `remaining_str()` (#132).
- Preserved `assignment_description` fallback in `RubricAuditor.audit_draft` when an attached file yields empty text (#133).
- Returned `None` cleanly for non-string grades in `GPAEngine.grade_point_to_min_percentage` (#134).

### Documentation & Tooling
- Enabled GitHub Discussions and added CodeQL, Release, and Contributors status badges to `README.md` (#123).
- Updated GitHub Actions workflows via Dependabot (#118, #119, #120).

### Community Contributors (21 External Contributors Merged!)
Huge thank you to all 21 external contributors who have shipped fixes and tests to `portal-app`:
`@AAD0098`, `@BloomCreativeGB`, `@Dezijer`, `@KecenLi`, `@SHREYASJHA148`, `@Saadia751`, `@Shiva-Chunbuk`, `@Thisismeyassine`, `@YousufJumani`, `@aaqilmohamedkt`, `@anushkasingh-commits`, `@elmehdibajji45-lang`, `@jayantkjais`, `@jeremyjpj0916`, `@k48561276-a11y`, `@karabarez`, `@kasapdev`, `@leofratu`, `@piyushkumarr16`, `@senarais`, and `@shi1720`.

## [1.0.0] - 2026-12-26

First tagged community release featuring 30+ merged fixes and regression suites from 16+ open-source contributors, automated GitHub Actions CI, CodeQL security scanning, and full offline testability.

### Added
- **Open-Source Governance & CI:** Added MIT `LICENSE`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, GitHub Actions CI (`Python 3.11` & `3.12`), CodeQL Python analysis, Dependabot, `pyproject.toml`, and offline bug report templates.
- **Offline Regression Suite:** Comprehensive stdlib and FastAPI unit test coverage across GPA simulation, deadline reminders, HTML extraction, SQLite diffing, margin guard, rubric auditing, and notification formatting.

### Fixed
- **GPA & Final-Exam Calculator (`engine/gpa_engine.py`):**
  - Preserved exact decimal cutoffs, fractional exam totals, and small positive mark deficits in advice messages (#8, #40 — @AAD0098, @karabarez).
  - Rejected unknown target grades, negative totals, and invalid credits/grades in `project_cgpa`, while keeping `F` and case/whitespace inputs valid (#10, #38, #48, #49, #50, #105 — @AAD0098, @karabarez, @kasapdev, @k48561276-a11y).
  - Included all passing CUST grades (`C-`, `D+`, `D`) in `simulate_all_targets_for_course` (#39 — @karabarez).
- **Portal Extraction & Parsing (`core/extractor.py`):**
  - Classified `Not Submitted`, `Unsubmitted`, `Not Completed`, `Incomplete`, `Not Graded`, and `Ungraded` accurately (#9, #46 — @Shiva-Chunbuk, @karabarez).
  - Preserved 12-hour `AM/PM` timestamps and `Sept` abbreviations in `_parse_datetime` (#37 — @karabarez).
  - Prevented header column collisions in `parse_submissions`, resolved relative attachment URLs, and supported case-insensitive/comma-grouped academic result tables (#47, #55, #78 — @karabarez, @kasapdev, @Thisismeyassine).
- **SQLite Persistence, Deadlines & Priorities (`core/database.py`, `engine/deadline.py`, `engine/priority.py`, `core/models.py`):**
  - Fixed midnight ISO-timestamp comparisons, counted `Late Submitted` as complete in dashboard totals, and stopped deadline reminders for late submissions (#6, #76, #77 — @haseeb786-code, @karabarez).
  - Tracked `description` and `attachment_url` updates in `upsert_activity` changes dict (#36 — @karabarez).
  - Filtered duplicate/non-positive reminder intervals and fixed sub-second overdue consistency (#35, #43 — @karabarez).
  - Matched urgency keywords on word boundaries and skipped deadline escalation for completed quizzes/tasks (#41, #42 — @karabarez).
- **Sessional Margin Guard, Rubric Auditor & Downloads (`engine/margin_guard.py`, `engine/rubric_auditor.py`, `engine/doc_parser.py`, `engine/downloader.py`):**
  - Fixed inverted sessional marks buffer calculation (#34 — @Dezijer).
  - Isolated ZIP extraction in a temporary directory to prevent sibling file overwrites/deletions (#53 — @kasapdev).
  - Clamped rubric coverage scores, ignored empty placeholders, clarified truncated finding counts, and escaped Telegram Markdown control characters (#54, #74, #75 — @kasapdev, @elmehdibajji45-lang, @senarais).
  - Avoided Windows reserved device filenames and duplicate uppercase extensions in `DocumentDownloader` (#44, #45 — @karabarez).
- **Notifications, Config, AI Agent & Dashboard (`notifier/`, `config.py`, `engine/ai_agent.py`, `engine/monitor.py`, `dashboard/app.py`):**
  - Handled missing/blank notification providers and blank Twilio recipients safely (#79, #84 — @jeremyjpj0916, @Saadia751).
  - Improved status-change, attendance-trend, and daily-summary wording (#51, #52, #80, #82 — @kasapdev, @KecenLi, @AAD0098).
  - Handled empty `REMINDER_HOURS` / `ODOCUST_USERNAME`, validated `HH:MM` summary times, fixed word-boundary AI intent routing and decimal credit counts, resolved configurable student identity, and fixed negative CGPA sign formatting in Markdown export (#72, #73, #81, #83, #97, #98, #106 — @aaqilmohamedkt, @AAD0098, @piyushkumarr16, @leofratu, @anushkasingh-commits, @Thisismeyassine).

### Community Contributors
Huge thank you to everyone who contributed to `v1.0.0`:
@AAD0098, @Dezijer, @KecenLi, @Saadia751, @Shiva-Chunbuk, @Thisismeyassine, @aaqilmohamedkt, @anushkasingh-commits, @elmehdibajji45-lang, @jeremyjpj0916, @k48561276-a11y, @karabarez, @kasapdev, @leofratu, @piyushkumarr16, @senarais!
