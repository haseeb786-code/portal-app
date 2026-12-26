# Changelog

All notable changes to **ODOCUST Academic Portal Monitor (`portal-app`)** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
