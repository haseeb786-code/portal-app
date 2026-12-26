import unittest
from datetime import datetime, timedelta
import os

from core.models import Course, AcademicActivity, ActivityType, SubmissionStatus, PriorityLevel, NotificationRecord
from core.database import Database
from core.extractor import OdoCustExtractor
from engine.priority import PriorityClassifier
from engine.deadline import DeadlineEngine
from notifier.formatter import NotificationFormatter
from notifier.whatsapp import ConsoleLogNotifier

class TestAcademicMonitor(unittest.TestCase):
    def setUp(self):
        import uuid
        self.test_db_path = f"test_odocust_{uuid.uuid4().hex[:8]}.db"
        self.db = Database(self.test_db_path)
        self.extractor = OdoCustExtractor("https://odoo.cust.edu.pk")

    def tearDown(self):
        import gc
        gc.collect()
        try:
            if os.path.exists(self.test_db_path):
                os.remove(self.test_db_path)
        except Exception:
            pass

    def test_activity_description_and_attachment_changes(self):
        self.db.upsert_course(Course("c1", "Design"))
        activity = AcademicActivity(
            "a1", "c1", "Design", ActivityType.ASSIGNMENT, "Draft",
            description="Outline", attachment_url=None,
        )
        self.db.upsert_activity(activity)
        activity.description = "Final brief"
        activity.attachment_url = ""
        _, is_new, changes = self.db.upsert_activity(activity)
        self.assertFalse(is_new)
        self.assertEqual(changes, {"description": {"old": "Outline", "new": "Final brief"}})

        url = "https://example.org/brief.pdf"
        activity.attachment_url = url
        self.assertEqual(self.db.upsert_activity(activity)[2],
                         {"attachment_url": {"old": "", "new": url}})
        self.assertEqual(self.db.upsert_activity(activity)[2], {})

        activity.description = ""
        activity.attachment_url = ""
        self.assertEqual(self.db.upsert_activity(activity)[2], {
            "description": {"old": "Final brief", "new": ""},
            "attachment_url": {"old": url, "new": ""},
        })

    def test_database_and_deduplication(self):
        """Verify that activities are deduplicated and changes are detected."""
        course = Course(course_id="bNVZvmOP6oqNqgQ9wRY7", name="Design Project (Part-I)", code="SE4912")
        self.db.upsert_course(course)

        deadline = datetime.now() + timedelta(days=4)
        activity = AcademicActivity(
            activity_id="act_001",
            course_id=course.course_id,
            course_name=course.name,
            activity_type=ActivityType.ASSIGNMENT,
            title="Proposal Report & Presentation",
            deadline=deadline,
            submission_status=SubmissionStatus.NOT_SUBMITTED
        )

        # 1st insertion: Must be new
        saved, is_new, changes = self.db.upsert_activity(activity)
        self.assertTrue(is_new)
        self.assertEqual(len(changes), 0)

        # 2nd insertion with same data: Must NOT be new and NO changes (no duplicate alerts)
        saved2, is_new2, changes2 = self.db.upsert_activity(activity)
        self.assertFalse(is_new2)
        self.assertEqual(len(changes2), 0)

        # 3rd insertion: Student submits assignment on portal!
        activity.submission_status = SubmissionStatus.SUBMITTED
        saved3, is_new3, changes3 = self.db.upsert_activity(activity)
        self.assertFalse(is_new3)
        self.assertIn("submission_status", changes3)
        self.assertEqual(changes3["submission_status"]["old"], "Not Submitted")
        self.assertEqual(changes3["submission_status"]["new"], "Submitted")

    def test_deadline_reminders(self):
        """Verify that deadline countdown triggers appropriately and halts when submitted."""
        course = Course(course_id="c_db", name="Database Systems")
        self.db.upsert_course(course)

        # Task due in 20 hours (within 24h threshold)
        act = AcademicActivity(
            activity_id="act_db_1",
            course_id="c_db",
            course_name="Database Systems",
            activity_type=ActivityType.ASSIGNMENT,
            title="ER Diagram Task",
            deadline=datetime.now() + timedelta(hours=20),
            submission_status=SubmissionStatus.NOT_SUBMITTED
        )
        self.db.upsert_activity(act)

        engine = DeadlineEngine(self.db, reminder_hours=[72, 48, 24, 12, 6, 3, 1])
        due = engine.evaluate_reminders()

        # Should trigger 24h reminder
        self.assertEqual(len(due), 1)
        activity, threshold = due[0]
        self.assertEqual(threshold, 24)

        # Mark 24h reminder sent
        self.db.record_reminder_sent(activity.activity_id, 24)

        # Re-evaluate: Should not trigger 24h again!
        due_again = engine.evaluate_reminders()
        self.assertEqual(len(due_again), 0)

        # Once submitted, no reminders should ever fire
        act.submission_status = SubmissionStatus.SUBMITTED
        self.db.upsert_activity(act)
        due_submitted = engine.evaluate_reminders()
        self.assertEqual(len(due_submitted), 0)

    def test_priority_classifier(self):
        """Verify smart priority assignment."""
        act_critical = AcademicActivity(
            activity_id="1", course_id="c", course_name="C",
            activity_type=ActivityType.ASSIGNMENT, title="Urgent Task",
            deadline=datetime.now() + timedelta(hours=8),
            submission_status=SubmissionStatus.NOT_SUBMITTED
        )
        p1 = PriorityClassifier.classify(act_critical)
        self.assertEqual(p1, PriorityLevel.CRITICAL)

        act_high = AcademicActivity(
            activity_id="2", course_id="c", course_name="C",
            activity_type=ActivityType.PROJECT, title="Course Term Project",
            deadline=datetime.now() + timedelta(days=5),
            submission_status=SubmissionStatus.NOT_SUBMITTED
        )
        p2 = PriorityClassifier.classify(act_high)
        self.assertEqual(p2, PriorityLevel.HIGH)

    def test_html_parser_with_user_sample(self):
        """Verify parsing of ODOCUST table structure matching user's real course page."""
        sample_html = """
        <html>
        <body>
            <a href="/student/course/info/bNVZvmOP6oqNqgQ9wRY7">Design Project (Part-I) (SE4912-263-BSE-233-1)</a>
            <table class="table">
                <thead>
                    <tr>
                        <th>Sr No.</th>
                        <th>Subject</th>
                        <th>Date</th>
                        <th>Description</th>
                        <th>Attachment</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>1</td>
                        <td>FYP Orientation</td>
                        <td>2026-09-21</td>
                        <td>Dear students, FYP Orientation will be held on Tuesday...</td>
                        <td></td>
                    </tr>
                    <tr>
                        <td>2</td>
                        <td>FYP Registrations - Final List</td>
                        <td>2026-09-24</td>
                        <td>The registration process is complete...</td>
                        <td><a href="/student/news/download/L8025K4gpYo5rboVw1vG">Download</a></td>
                    </tr>
                </tbody>
            </table>
        </body>
        </html>
        """
        courses = self.extractor.parse_dashboard_courses(sample_html)
        self.assertEqual(len(courses), 1)
        self.assertEqual(courses[0].course_id, "bNVZvmOP6oqNqgQ9wRY7")
        self.assertIn("Design Project", courses[0].name)

        announcements = self.extractor.parse_announcements(sample_html, courses[0])
        self.assertEqual(len(announcements), 2)
        self.assertEqual(announcements[0].title, "FYP Orientation")
        self.assertEqual(announcements[1].title, "FYP Registrations - Final List")
        self.assertTrue(announcements[1].attachment_url.endswith("/student/news/download/L8025K4gpYo5rboVw1vG"))

    def test_whatsapp_formatting(self):
        """Verify WhatsApp message formatting."""
        act = AcademicActivity(
            activity_id="test",
            course_id="c1",
            course_name="Database Systems",
            activity_type=ActivityType.ASSIGNMENT,
            title="ER Diagram Task",
            posted_date=datetime.now(),
            deadline=datetime.now() + timedelta(days=2, hours=14),
            submission_status=SubmissionStatus.NOT_SUBMITTED,
            portal_url="https://odoo.cust.edu.pk/student/course/submission/c1"
        )
        msg = NotificationFormatter.format_new_activity(act)
        self.assertIn("New Assignment Detected", msg)
        self.assertIn("Database Systems", msg)
        self.assertIn("ER Diagram Task", msg)
        self.assertIn("Not Submitted", msg)

    def test_fyp_highest_priority(self):
        """Verify that any activity belonging to FYP is escalated to CRITICAL priority."""
        fyp_act = AcademicActivity(
            activity_id="fyp_1",
            course_id="bNVZvmOP6oqNqgQ9wRY7",
            course_name="Design Project (Part-I)",
            activity_type=ActivityType.ANNOUNCEMENT,
            title="FYP Proposal Symposium Schedule",
            posted_date=datetime.now()
        )
        self.assertTrue(fyp_act.is_fyp)
        priority = PriorityClassifier.classify(fyp_act)
        self.assertEqual(priority, PriorityLevel.CRITICAL)

        msg = NotificationFormatter.format_new_activity(fyp_act)
        self.assertIn("FYP — HIGHEST PRIORITY", msg)

    def test_attendance_drop_alerting(self):
        """Verify attendance tracking and alert generation on decline or < 75%."""
        course = Course(
            course_id="c_iot",
            name="Internet of Things",
            code="SE4743",
            attendance_pct=85.0
        )
        self.db.upsert_course(course)

        # Attendance drops to 70%
        course.attendance_pct = 70.0
        c, old_att, new_att = self.db.upsert_course(course)
        self.assertEqual(old_att, 85.0)
        self.assertEqual(new_att, 70.0)

        alert_msg = NotificationFormatter.format_attendance_alert(course, old_att, new_att)
        self.assertIn("Internet of Things", alert_msg)
        self.assertIn("70.0%", alert_msg)
        self.assertIn("85.0%", alert_msg)
        self.assertIn("75%", alert_msg)

    def test_downloader_logic(self):
        """Verify DocumentDownloader filename sanitization and folder routing."""
        from engine.downloader import DocumentDownloader
        downloader = DocumentDownloader("test_downloads")
        
        # FYP routing
        fyp_act = AcademicActivity(
            activity_id="1", course_id="c", course_name="Design Project (Part-I)",
            activity_type=ActivityType.MATERIAL, title="Proposal Template.docx"
        )
        self.assertTrue(fyp_act.is_fyp)
        clean_name = downloader._sanitize_filename("Proposal: Version 1.0 (Final)?.docx")
        self.assertNotIn(":", clean_name)
        self.assertNotIn("?", clean_name)

        # Cleanup test dir
        if os.path.exists("test_downloads"):
            import shutil
            shutil.rmtree("test_downloads", ignore_errors=True)

    def test_gpa_engine_calculations(self):
        """Verify CUST GPA mapping, final exam calculator, and CGPA projection."""
        from engine.gpa_engine import GPAEngine
        
        # Grade mapping
        letter, point = GPAEngine.percentage_to_grade(85.5)
        self.assertEqual(letter, "A")
        self.assertEqual(point, 4.00)

        letter_b, point_b = GPAEngine.percentage_to_grade(72.0)
        self.assertEqual(letter_b, "B")
        self.assertEqual(point_b, 3.00)

        # Marks needed in final
        calc = GPAEngine.calculate_marks_needed_in_final(
            sessional_obtained=40.0,
            sessional_total=50.0,
            final_exam_total=50.0,
            target_letter="A"
        )
        self.assertTrue(calc["is_achievable"])
        self.assertEqual(calc["marks_needed"], 45.0)

        # Cumulative CGPA projection
        sem_courses = [
            {"course_name": "FYP", "credits": 3, "expected_grade": "A"},
            {"course_name": "Web Eng", "credits": 3, "expected_grade": "A"},
        ]
        proj = GPAEngine.project_cgpa(current_cgpa=3.20, completed_credits=100, semester_courses=sem_courses)
        self.assertEqual(proj["semester_gpa"], 4.00)
        self.assertGreater(proj["projected_cgpa"], 3.20)

    def test_ai_agent_and_doc_parser(self):
        """Verify text extraction from document parser and AI summarizer brief."""
        from engine.doc_parser import DocumentParser
        from engine.ai_agent import AcademicAIAgent

        # Test text extraction
        test_file = "test_sample_assignment.txt"
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("Assignment 2: Develop a responsive web portal using Python.\n"
                    "Submit your code on GitHub and upload a PDF report before Friday 11:59 PM.\n"
                    "Plagiarism strictly prohibited. Marks: 10.")
        
        try:
            extracted = DocumentParser.extract_text(test_file)
            self.assertIn("Assignment 2", extracted)
            self.assertIn("GitHub", extracted)

            course = Course(course_id="c_test", name="Software Engineering")
            self.db.upsert_course(course)

            act = AcademicActivity(
                activity_id="ai_test_1",
                course_id=course.course_id,
                course_name=course.name,
                activity_type=ActivityType.ASSIGNMENT,
                title="Assignment 2 Web Portal",
                local_file_path=test_file
            )

            agent = AcademicAIAgent()
            summary = agent.analyze_document_and_summarize(act)
            self.assertTrue(len(summary) > 20)
            self.assertTrue("Task:" in summary or "Deliverable:" in summary or len(summary) > 30)

            # Test database persistence of ai_summary
            act.ai_summary = summary
            self.db.upsert_activity(act)
            loaded = self.db.get_activity("ai_test_1")
            self.assertEqual(loaded.ai_summary, summary)

            # Test notification formatter inclusion
            formatted = NotificationFormatter.format_new_activity(loaded)
            self.assertIn("AI Executive Brief", formatted)
            self.assertIn(summary, formatted)
        finally:
            if os.path.exists(test_file):
                os.remove(test_file)

    def test_sessional_margin_guard(self):
        """Test MarginGuard computation at safe, warning, and critical levels."""
        from engine.margin_guard import MarginGuard, CourseMarksEntry

        def make_entries(data):
            return [
                CourseMarksEntry(
                    course_id="c1", course_name="Test Course",
                    component=name, obtained=obt, total=tot,
                    component_type="quiz", entered_at=datetime.now().isoformat()
                )
                for name, obt, tot in data
            ]

        # 50/60 after all components cannot reach the 51/60 A threshold.
        entries_finished = make_entries([("Quiz 1", 18, 20), ("Assignment 1", 17, 20), ("Midterm", 15, 20)])
        result_finished = MarginGuard.compute_margin(entries_finished, sessional_total=60)
        self.assertEqual(result_finished["obtained_total"], 50)
        self.assertEqual(result_finished["marks_buffer"], 0)
        self.assertEqual(result_finished["alert_level"], "critical")

        # Test that empty entries → safe with full buffer
        result_empty = MarginGuard.compute_margin([])
        self.assertEqual(result_empty["alert_level"], "safe")
        self.assertEqual(result_empty["obtained_total"], 0)

        # Test that near-zero buffer → critical
        entries_critical = make_entries([("Quiz 1", 2, 10), ("Quiz 2", 1, 10), ("Midterm", 3, 10)])
        result_critical = MarginGuard.compute_margin(entries_critical, sessional_total=60)
        self.assertLess(result_critical["current_pct"], 30)
        self.assertEqual(result_critical["alert_level"], "critical")
        self.assertEqual(result_critical["marks_buffer"], 0)

        # Test DB persistence for course marks
        self.db.upsert_course_mark("c1", "Test Course", "Quiz 1", "quiz", 18.0, 20.0)
        self.db.upsert_course_mark("c1", "Test Course", "Assignment 1", "assignment", 17.0, 20.0)
        marks = self.db.get_course_marks("c1")
        self.assertEqual(len(marks), 2)
        self.assertEqual(marks[0]["obtained"], 18.0)

        # Delete a mark
        mark_id = marks[0]["id"]
        self.db.delete_course_mark(mark_id)
        marks_after = self.db.get_course_marks("c1")
        self.assertEqual(len(marks_after), 1)

        print("[PASS] test_sessional_margin_guard PASSED")

    def test_pre_submission_rubric_auditor(self):
        """Test RubricAuditor heuristic mode (no API key needed)."""
        import tempfile
        from engine.rubric_auditor import RubricAuditor

        # Create a minimal draft text file
        draft_content = (
            "Introduction\n"
            "This report covers the methodology for the software project.\n"
            "Results and Analysis section shows the output of the experiment.\n"
            "Conclusion: The approach was effective based on results.\n"
            "References: [1] IEEE Standards, [2] CUST Guidelines.\n"
        )

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(draft_content)
            draft_path = f.name

        try:
            auditor = RubricAuditor(api_key="")  # force heuristic (no API key)
            result = auditor.audit_draft(
                draft_path=draft_path,
                assignment_description="Implement an algorithm and provide results with references.",
                course_name="Software Engineering",
                assignment_title="Assignment 1"
            )

            self.assertIn("coverage_score", result)
            self.assertIn("missing_items", result)
            self.assertIn("formatting_issues", result)
            self.assertIn("audit_result", result)
            self.assertIsInstance(result["coverage_score"], int)
            self.assertIsInstance(result["missing_items"], list)
            self.assertIsInstance(result["formatting_issues"], list)
            self.assertEqual(result["method"], "heuristic")

            # Score should be > 0 since draft has main sections
            self.assertGreater(result["coverage_score"], 0)

            # Test Telegram alert formatter
            alert = RubricAuditor.format_telegram_alert(result)
            self.assertIn("Rubric Audit", alert)
            self.assertIn(str(result["coverage_score"]), alert)

            # Test DB persistence
            row_id = self.db.save_rubric_audit(
                result,
                activity_id="",
                course_name="Software Engineering",
                assignment_title="Assignment 1"
            )
            self.assertGreater(row_id, 0)

            audits = self.db.get_recent_audits(limit=5)
            self.assertGreater(len(audits), 0)
            self.assertIsInstance(audits[0]["missing_items"], list)

            print("[PASS] test_pre_submission_rubric_auditor PASSED")
        finally:
            if os.path.exists(draft_path):
                os.remove(draft_path)

    def test_rubric_telegram_alert_escapes_markdown(self):
        """Dynamic fields in format_telegram_alert must escape *, _, and `."""
        from engine.rubric_auditor import RubricAuditor

        audit = {
            "draft_file": "my_final*report`_v1.docx",
            "coverage_score": 65,
            "missing_items": ["Missing *Methodology* section_2"],
            "formatting_issues": ["Check_header `formatting`"],
            "audit_result": "Needs_work on *section* `2`",
        }
        alert = RubricAuditor.format_telegram_alert(audit)
        self.assertIn(r"my\_final\*report\`\_v1.docx", alert)
        self.assertIn(r"Missing \*Methodology\* section\_2", alert)
        self.assertIn(r"Check\_header \`formatting\`", alert)
        self.assertIn(r"Needs\_work on \*section\* \`2\`", alert)

    def test_academic_results_extractor(self):
        """Test extraction of official semester results and CGPA from portal HTML."""
        sample_results_html = """
        <table>
            <tr><th>Term</th><th>Grade Points</th><th>Cumulative GP</th><th>Attempted CH</th><th>Earned CH</th><th>Cumulative CH</th><th>SGPA</th><th>CGPA</th></tr>
            <tr><td>Fall 2023</td><td>41.99</td><td>41.99</td><td>15.0</td><td>15.0</td><td>15.0</td><td>2.8</td><td>2.8</td></tr>
            <tr><td>Course</td><td>Credit Hours</td><td>Grade Pts</td><td>Final Grade</td></tr>
            <tr><td>Applied Physics</td><td>3.0</td><td>6.0</td><td>C</td></tr>
            <tr><td>Spring 2024</td><td>54.03</td><td>96.02</td><td>18.0</td><td>18.0</td><td>33.0</td><td>3.0</td><td>2.91</td></tr>
            <tr><td>Summer 2026</td><td>12.00</td><td>262.99</td><td>3.0</td><td>3.0</td><td>104.0</td><td>4.0</td><td>2.53</td></tr>
            <tr><td>Human Computer Interaction</td><td>3.0</td><td>12.0</td><td>A</td></tr>
        </table>
        """
        extracted = self.extractor.parse_academic_results(sample_results_html)
        self.assertIn("current_cgpa", extracted)
        self.assertEqual(extracted["current_cgpa"], 2.53)
        self.assertEqual(extracted["latest_sgpa"], 4.0)
        self.assertEqual(extracted["completed_credits"], 104)
        self.assertEqual(extracted["latest_term"], "Summer 2026")
        self.assertEqual(len(extracted["terms"]), 3)
        self.assertEqual(len(extracted["terms"][0]["courses"]), 1)
        self.assertEqual(extracted["terms"][0]["courses"][0]["grade"], "C")
        print("[PASS] test_academic_results_extractor PASSED")

    def test_academic_results_uppercase_headers(self):
        """Keep uppercase headers out of the semester and course results."""
        sample_results_html = """
        <table>
            <tr><th>TERM</th><th>Grade Points</th><th>Cumulative GP</th><th>Attempted CH</th><th>Earned CH</th><th>Cumulative CH</th><th>SGPA</th><th>CGPA</th></tr>
            <tr><td>Fall 2026</td><td>45.00</td><td>45.00</td><td>15.0</td><td>15.0</td><td>15.0</td><td>3.00</td><td>3.00</td></tr>
            <tr><th>COURSE</th><th>Credit Hours</th><th>Grade Pts</th><th>Final Grade</th></tr>
            <tr><td>Software Engineering</td><td>3.0</td><td>12.0</td><td>A</td></tr>
        </table>
        """
        extracted = self.extractor.parse_academic_results(sample_results_html)
        self.assertEqual(extracted["latest_term"], "Fall 2026")
        self.assertEqual(len(extracted["terms"]), 1)
        self.assertEqual(extracted["terms"][0]["courses"], [
            {"course": "Software Engineering", "credit_hours": 3.0, "grade_points": 12.0, "grade": "A"}
        ])

    def test_academic_results_comma_formatted_numbers(self):
        """Parse grouped numeric cells rather than silently dropping the term."""
        sample_results_html = """
        <table>
            <tr><th>TERM</th><th>Grade Points</th><th>Cumulative GP</th><th>Attempted CH</th><th>Earned CH</th><th>Cumulative CH</th><th>SGPA</th><th>CGPA</th></tr>
            <tr><td>Fall 2026</td><td>45.00</td><td>1,045.00</td><td>15.0</td><td>15.0</td><td>104.0</td><td>3.00</td><td>2.95</td></tr>
            <tr><th>COURSE</th><th>Credit Hours</th><th>Grade Pts</th><th>Final Grade</th></tr>
            <tr><td>Software Engineering</td><td>3.0</td><td>12.0</td><td>A</td></tr>
        </table>
        """
        extracted = self.extractor.parse_academic_results(sample_results_html)
        self.assertEqual(extracted["current_cgpa"], 2.95)
        self.assertEqual(extracted["latest_sgpa"], 3.0)
        self.assertEqual(extracted["completed_credits"], 104)
        self.assertEqual(extracted["terms"][0]["cumulative_gp"], 1045.0)
        self.assertEqual(extracted["terms"][0]["courses"][0]["course"], "Software Engineering")

    def test_markdown_cgpa_change_sign(self):
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from dashboard.app import create_dashboard_app
        from engine.gpa_engine import GPAEngine

        client = TestClient(create_dashboard_app(self.db))
        for grade, expected in [("B", "(-0.05)"), ("A", "(+0.05)")]:
            with self.subTest(grade=grade):
                projection = GPAEngine.project_cgpa(
                    3.5, 27, [{"course_name": "Example", "credits": 3, "expected_grade": grade}]
                )
                with patch.object(GPAEngine, "project_cgpa", return_value=projection):
                    response = client.get("/api/export/academic-summary?format=markdown")
                self.assertEqual(response.status_code, 200)
                self.assertIn(expected, response.text)

    def test_rubric_upload_and_audit_api(self):
        """Test direct draft upload and rubric audit via FastAPI endpoint."""
        from fastapi.testclient import TestClient
        from dashboard.app import create_dashboard_app
        import io

        client = TestClient(create_dashboard_app(self.db))
        draft_content = b"Introduction: System Overview\nMethodology: Agile Iterations\nSystem Design: Architecture\nConclusion: Successful implementation."
        file_tuple = ("draft_assignment.txt", io.BytesIO(draft_content), "text/plain")

        res = client.post(
            "/api/rubric/upload-and-audit",
            files={"draft_file": file_tuple},
            data={
                "course_name": "Software Engineering",
                "assignment_title": "Sprint 1 Report",
                "assignment_description": "Must include Introduction, Methodology, System Design, and Conclusion."
            }
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("coverage_score", data)
        self.assertIn("missing_items", data)
        self.assertIn("audit_id", data)
        self.assertGreater(data["audit_id"], 0)
        print("[PASS] test_rubric_upload_and_audit_api PASSED")

    def test_margin_report_all_courses_api(self):
        """Test that margin report lists all enrolled courses with and without marks."""
        from fastapi.testclient import TestClient
        from dashboard.app import create_dashboard_app

        c1 = Course(course_id="c_ml", name="Machine Learning")
        c2 = Course(course_id="c_cloud", name="Cloud Computing")
        self.db.upsert_course(c1)
        self.db.upsert_course(c2)

        # Log marks only for c1
        self.db.upsert_course_mark("c_ml", "Machine Learning", "Quiz 1", "quiz", 9.0, 10.0)

        client = TestClient(create_dashboard_app(self.db))
        res = client.get("/api/margin/report")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("courses", data)
        courses = data["courses"]
        self.assertEqual(len(courses), 2)

        ml_entry = next(c for c in courses if c["course_id"] == "c_ml")
        cloud_entry = next(c for c in courses if c["course_id"] == "c_cloud")
        self.assertTrue(ml_entry["has_marks"])
        self.assertEqual(len(ml_entry["components"]), 1)
        self.assertEqual(ml_entry["marks_buffer"], 8)
        self.assertEqual(ml_entry["alert_level"], "warning")
        self.assertFalse(cloud_entry["has_marks"])
        self.assertEqual(cloud_entry["alert_level"], "safe")
        self.assertGreater(cloud_entry["marks_buffer"], 0)
        print("[PASS] test_margin_report_all_courses_api PASSED")

    def test_academic_summary_export_api(self):
        """Test executive academic summary export in JSON and Markdown formats."""
        from fastapi.testclient import TestClient
        from dashboard.app import create_dashboard_app
        from unittest.mock import patch

        self.db.set_student_profile("student_id", "TEST-STUDENT-001")
        self.db.set_student_profile("student_name", "Example Student")
        self.db.set_student_profile("current_cgpa", "2.53")
        self.db.set_student_profile("completed_credits", "104")
        self.db.set_student_profile("latest_sgpa", "4.00")
        self.db.set_student_profile("latest_term", "Summer 2026")

        client = TestClient(create_dashboard_app(self.db))

        # A saved profile takes priority over configured username.
        with patch("config.ODOCUST_USERNAME", "CONFIG-STUDENT"):
            for endpoint in ("/api/overview", "/api/transcript"):
                with self.subTest(endpoint=endpoint):
                    response = client.get(endpoint)
                    self.assertEqual(response.status_code, 200)
                    data = response.json()
                    identity = data["profile"] if endpoint == "/api/overview" else data
                    self.assertEqual(identity["student_id"], "TEST-STUDENT-001")

            # Test JSON format
            res_json = client.get("/api/export/academic-summary?format=json")
            self.assertEqual(res_json.status_code, 200)
            data = res_json.json()
            self.assertEqual(data["student"]["student_id"], "TEST-STUDENT-001")
            self.assertEqual(data["student"]["name"], "Example Student")
            self.assertEqual(data["student"]["current_cgpa"], 2.53)
            self.assertIn("gpa_projection", data)

            # Test Markdown format and download path
            for query in ("format=markdown", "download=true"):
                with self.subTest(query=query):
                    res_md = client.get(f"/api/export/academic-summary?{query}")
                    self.assertEqual(res_md.status_code, 200)
                    self.assertIn("# 🎓 ODOCUST Academic Health & Intelligence Report", res_md.text)
                    self.assertIn("**Student:** Example Student (`TEST-STUDENT-001`)", res_md.text)
                    self.assertIn("2.53", res_md.text)
        print("[PASS] test_academic_summary_export_api PASSED")

    def test_student_identity_fallbacks(self):
        """Missing or empty profile values use configuration, then safe placeholders."""
        from fastapi.testclient import TestClient
        from dashboard.app import create_dashboard_app
        from unittest.mock import patch

        client = TestClient(create_dashboard_app(self.db))
        for profile_empty in (False, True):
            if profile_empty:
                self.db.set_student_profile("student_id", "")
                self.db.set_student_profile("student_name", "")
            for configured_id, expected_id in (("CONFIG-STUDENT", "CONFIG-STUDENT"), ("", "STUDENT")):
                with self.subTest(profile_empty=profile_empty, configured=bool(configured_id)):
                    with patch("config.ODOCUST_USERNAME", configured_id):
                        overview = client.get("/api/overview")
                        transcript = client.get("/api/transcript")
                        summary = client.get("/api/export/academic-summary?format=json")
                        markdown = client.get("/api/export/academic-summary?format=markdown")
                        for response in (overview, transcript, summary, markdown):
                            self.assertEqual(response.status_code, 200)
                        self.assertEqual(overview.json()["profile"]["student_id"], expected_id)
                        self.assertEqual(transcript.json()["student_id"], expected_id)
                        self.assertEqual(summary.json()["student"]["student_id"], expected_id)
                        self.assertEqual(summary.json()["student"]["name"], "Student")
                        self.assertIn(f"**Student:** Student (`{expected_id}`)", markdown.text)

    def test_ai_agent_quota_backoff(self):
        """Test that AI agent respects quota_exhausted_until and falls back smoothly."""
        import time
        from engine.ai_agent import AcademicAIAgent
        from core.models import AcademicActivity, ActivityType

        agent = AcademicAIAgent()
        # Simulate active quota exhaustion backoff
        agent.quota_exhausted_until = time.time() + 600.0

        act = AcademicActivity(
            activity_id="test_act",
            course_id="c_se",
            course_name="Software Engineering",
            activity_type=ActivityType.ASSIGNMENT,
            title="Design Patterns Assignment",
            description="Develop a singleton pattern and factory pattern in Python. Submit pdf by Friday."
        )

        summary = agent.analyze_document_and_summarize(act)
        self.assertIsNotNone(summary)
        self.assertIn("Task", summary)
        print("[PASS] test_ai_agent_quota_backoff PASSED")

if __name__ == "__main__":
    unittest.main()


