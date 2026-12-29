"""Zero-credential offline demo for ODOCUST Academic Monitoring & Notification Agent.

Run from the repository root with Python 3.10+ (stdlib only — no portal login,
no .env file, and no external API keys required):

    python demo.py
"""

from __future__ import annotations

import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from core.database import Database
from core.models import AcademicActivity, ActivityType, Course, PriorityLevel, SubmissionStatus
from engine.deadline import DeadlineEngine
from engine.gpa_engine import GPAEngine
from engine.margin_guard import CourseMarksEntry, MarginGuard
from engine.priority import PriorityClassifier
from notifier.formatter import NotificationFormatter


def run_demo() -> dict:
    """Execute a complete offline simulation in a temporary SQLite database."""
    now = datetime.now()
    with tempfile.TemporaryDirectory(prefix="portal-app-demo-") as tmp:
        db = Database(str(Path(tmp) / "demo.db"))

        courses = [
            Course("demo_se", "Software Engineering", code="SE3103", attendance_pct=88.0),
            Course("demo_db", "Database Systems", code="CS2203", attendance_pct=74.0),
            Course("demo_fyp", "Final Year Project", code="SE4912", attendance_pct=96.0),
        ]
        for course in courses:
            db.upsert_course(course)

        activities = [
            AcademicActivity(
                "act_hw1",
                "demo_se",
                "Software Engineering",
                ActivityType.ASSIGNMENT,
                "Architecture Trade-off Report",
                description="Compare layered and event-driven architectures with diagrams.",
                deadline=now + timedelta(hours=18),
                submission_status=SubmissionStatus.NOT_SUBMITTED,
            ),
            AcademicActivity(
                "act_lab2",
                "demo_db",
                "Database Systems",
                ActivityType.QUIZ,
                "Indexing & Query Plans Quiz",
                deadline=now + timedelta(hours=40),
                submission_status=SubmissionStatus.SUBMITTED,
            ),
            AcademicActivity(
                "act_fyp1",
                "demo_fyp",
                "Final Year Project",
                ActivityType.PROJECT,
                "Proposal Defense Slides",
                deadline=now + timedelta(hours=70),
                submission_status=SubmissionStatus.NOT_SUBMITTED,
            ),
        ]

        for act in activities:
            act.priority = PriorityClassifier.classify(act)
            db.upsert_activity(act)

        due_reminders = DeadlineEngine(db, reminder_hours=[72, 48, 24, 12, 6, 3, 1]).evaluate_reminders()

        final_target = GPAEngine.calculate_marks_needed_in_final(
            sessional_obtained=48.0,
            sessional_total=60.0,
            final_exam_total=40.0,
            target_letter="A",
        )
        cgpa_projection = GPAEngine.project_cgpa(
            current_cgpa=3.20,
            completed_credits=96,
            semester_courses=[
                {"course_name": "Software Engineering", "credits": 3, "expected_grade": "A"},
                {"course_name": "Database Systems", "credits": 3, "expected_grade": "A-"},
                {"course_name": "Final Year Project", "credits": 3, "expected_grade": "A"},
            ],
        )
        margin_entries = [
            CourseMarksEntry("demo_se", "Software Engineering", "Quiz 1", 8.0, 10.0, "quiz", now.isoformat()),
            CourseMarksEntry("demo_se", "Software Engineering", "Midterm", 16.0, 20.0, "midterm", now.isoformat()),
        ]
        margin = MarginGuard.compute_margin(margin_entries, sessional_total=60.0)
        summary_msg = NotificationFormatter.format_daily_summary(
            new_items=activities,
            upcoming_items=[a for a in activities if a.submission_status == SubmissionStatus.NOT_SUBMITTED],
            unsubmitted_items=[a for a in activities if a.submission_status == SubmissionStatus.NOT_SUBMITTED],
            submitted_items=[a for a in activities if a.submission_status == SubmissionStatus.SUBMITTED],
            dashboard_url="",
        )
        advising = GPAEngine.get_strategic_advising(
            [{"name": c.name, "attendance_pct": c.attendance_pct, "is_fyp": c.is_fyp} for c in courses]
        )

        return {
            "courses": len(courses),
            "activities": len(activities),
            "due_reminders": [(a.title, h) for a, h in due_reminders],
            "critical_count": sum(1 for a in activities if a.priority == PriorityLevel.CRITICAL),
            "final_target": final_target,
            "cgpa_projection": cgpa_projection,
            "margin": margin,
            "advising": advising,
            "summary": summary_msg,
        }


def main() -> None:
    report = run_demo()
    print("=== ODOCUST Portal Monitor — Offline Demo ===\n")
    print(f"Courses loaded: {report['courses']} | Activities: {report['activities']} | Critical: {report['critical_count']}")
    print(f"Due reminders triggered: {report['due_reminders']}")
    print(f"Final exam target (A): {report['final_target']['status_message']}")
    print(f"Projected CGPA: {report['cgpa_projection']['projected_cgpa']} (max: {report['cgpa_projection']['max_possible_cgpa']})")
    print(f"Sessional Margin Guard: [{report['margin']['alert_level'].upper()}] {report['margin']['message']}")
    print("\nStrategic Advising:")
    for tip in report["advising"]:
        print(f"  - {tip}")
    print("\nSample Daily Briefing:\n" + report["summary"])


if __name__ == "__main__":
    main()
