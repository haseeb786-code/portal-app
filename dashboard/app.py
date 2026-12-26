import os
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import FastAPI, BackgroundTasks, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, PlainTextResponse
from pydantic import BaseModel

from core.database import Database
from core.models import PriorityLevel, SubmissionStatus, ActivityType


def _student_id(profile: Dict[str, str]) -> str:
    import config

    return profile.get("student_id") or config.ODOCUST_USERNAME or "STUDENT"


def create_dashboard_app(database: Database, monitor_agent=None) -> FastAPI:
    app = FastAPI(title="ODOCUST Academic Monitor", version="1.0.0")

    static_dir = Path(__file__).resolve().parent / "static"
    static_dir.mkdir(parents=True, exist_ok=True)
    
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/", response_class=HTMLResponse)
    async def serve_index():
        index_file = static_dir / "index.html"
        if not index_file.exists():
            return HTMLResponse("<h1>ODOCUST Monitor Dashboard Loading...</h1>", status_code=200)
        return FileResponse(index_file)

    @app.get("/api/overview")
    async def get_overview():
        import config
        summary = database.get_dashboard_summary()
        summary["portal_status"] = database.get_setting("portal_status", "OK")
        summary["portal_last_checked"] = database.get_setting("portal_last_checked", "")
        summary["portal_last_error"] = database.get_setting("portal_last_error", "")

        profile = database.get_student_profile()
        courses = database.get_all_courses()
        avg_att = round(sum(c.attendance_pct for c in courses) / len(courses), 1) if courses else 100.0
        all_acts = database.get_all_activities()
        fyp_acts = [a for a in all_acts if a.is_fyp]

        transcript_raw = profile.get("academic_transcript", "[]")
        try:
            terms_data = json.loads(transcript_raw)
        except Exception:
            terms_data = []

        summary["profile"] = {
            "student_id": _student_id(profile),
            "current_cgpa": float(profile.get("current_cgpa", getattr(config, "STUDENT_CURRENT_CGPA", 2.53))),
            "completed_credits": int(round(float(profile.get("completed_credits", getattr(config, "STUDENT_COMPLETED_CREDITS", 104))))),
            "target_gpa": float(profile.get("target_gpa", getattr(config, "STUDENT_TARGET_GPA", 4.00))),
            "latest_sgpa": float(profile.get("latest_sgpa", 4.0)),
            "latest_term": profile.get("latest_term", "Summer 2026"),
            "terms": terms_data
        }
        summary["avg_attendance"] = avg_att
        summary["fyp_activities_count"] = len(fyp_acts)
        summary["fyp_pending_count"] = sum(1 for a in fyp_acts if a.submission_status not in (SubmissionStatus.SUBMITTED, SubmissionStatus.GRADED) and a.activity_type in (ActivityType.ASSIGNMENT, ActivityType.PROJECT))
        return summary

    @app.get("/api/transcript")
    async def get_transcript():
        profile = database.get_student_profile()
        transcript_raw = profile.get("academic_transcript", "[]")
        try:
            terms = json.loads(transcript_raw)
        except Exception:
            terms = []
        return {
            "student_id": _student_id(profile),
            "current_cgpa": float(profile.get("current_cgpa", 2.53)),
            "completed_credits": int(round(float(profile.get("completed_credits", 104)))),
            "latest_sgpa": float(profile.get("latest_sgpa", 4.0)),
            "latest_term": profile.get("latest_term", "Summer 2026"),
            "terms": terms
        }

    @app.get("/api/courses")
    async def get_courses():
        courses = database.get_all_courses()
        all_activities = database.get_all_activities()
        
        result = []
        for c in courses:
            c_acts = [a for a in all_activities if a.course_id == c.course_id]
            pending = sum(1 for a in c_acts if a.submission_status not in (SubmissionStatus.SUBMITTED, SubmissionStatus.GRADED) and a.activity_type in (ActivityType.ASSIGNMENT, ActivityType.PROJECT))
            result.append({
                "course_id": c.course_id,
                "name": c.name,
                "code": c.code,
                "instructor": c.instructor,
                "url": c.url,
                "attendance_pct": c.attendance_pct,
                "is_fyp": c.is_fyp,
                "last_synced": c.last_synced.isoformat() if c.last_synced else None,
                "total_activities": len(c_acts),
                "pending_tasks": pending
            })
        return result

    @app.get("/api/activities")
    async def get_activities(course_id: Optional[str] = None, activity_type: Optional[str] = None):
        activities = database.get_all_activities()
        if course_id:
            activities = [a for a in activities if a.course_id == course_id]
        if activity_type:
            activities = [a for a in activities if a.activity_type.value.lower() == activity_type.lower()]

        data = []
        for a in activities:
            data.append({
                "activity_id": a.activity_id,
                "course_id": a.course_id,
                "course_name": a.course_name,
                "activity_type": a.activity_type.value,
                "title": a.title,
                "description": a.description,
                "posted_date": a.posted_date.isoformat() if a.posted_date else None,
                "deadline": a.deadline.isoformat() if a.deadline else None,
                "remaining_str": a.remaining_str(),
                "remaining_hours": a.remaining_hours,
                "is_overdue": a.is_overdue,
                "is_fyp": a.is_fyp,
                "submission_status": a.submission_status.value,
                "marks": a.marks,
                "attachment_url": a.attachment_url,
                "attachment_name": a.attachment_name,
                "local_file_path": a.local_file_path,
                "ai_summary": a.ai_summary,
                "portal_url": a.portal_url,
                "priority": a.priority.value,
                "reminders_sent": a.reminders_sent
            })
        return data

    @app.get("/api/download-file")
    async def download_file(path: str):
        file_path = Path(path).resolve()
        downloads_base = (Path(__file__).resolve().parent.parent / "downloads").resolve()
        try:
            file_path.relative_to(downloads_base)
        except ValueError:
            raise HTTPException(status_code=403, detail="Access denied")
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(file_path, filename=file_path.name)

    @app.get("/api/notifications")
    async def get_notifications(limit: int = 50):
        return database.get_recent_notifications(limit)

    @app.get("/api/settings")
    async def get_settings():
        settings = database.get_all_settings()
        profile = database.get_student_profile()
        settings["current_cgpa"] = profile.get("current_cgpa", "2.50")
        settings["completed_credits"] = profile.get("completed_credits", "100")
        settings["target_gpa"] = profile.get("target_gpa", "4.00")
        return settings

    class SettingsUpdate(BaseModel):
        settings: Dict[str, str]

    @app.post("/api/settings")
    async def update_settings(payload: SettingsUpdate):
        for k, v in payload.settings.items():
            if k in ("current_cgpa", "completed_credits", "target_gpa"):
                database.set_student_profile(k, str(v))
            else:
                database.set_setting(k, str(v))
        return {"status": "success", "message": "Settings updated."}

    @app.get("/api/gpa/projection")
    async def get_gpa_projection():
        from engine.gpa_engine import GPAEngine
        profile = database.get_student_profile()
        current_cgpa = float(profile.get("current_cgpa", 2.50))
        completed_credits = int(profile.get("completed_credits", 100))
        target_gpa = float(profile.get("target_gpa", 4.00))

        courses = database.get_all_courses()
        sem_courses = [{"course_name": c.name, "credits": 3, "expected_grade": "A"} for c in courses]
        if not sem_courses:
            sem_courses = [
                {"course_name": "FYP - Design Project", "credits": 3, "expected_grade": "A"},
                {"course_name": "Software Architecture", "credits": 3, "expected_grade": "A"},
                {"course_name": "Course 3", "credits": 3, "expected_grade": "A-"},
                {"course_name": "Course 4", "credits": 3, "expected_grade": "B+"}
            ]

        projection = GPAEngine.project_cgpa(current_cgpa, completed_credits, sem_courses)
        
        # Course advising
        course_status = [{"name": c.name, "attendance_pct": c.attendance_pct, "is_fyp": c.is_fyp} for c in courses]
        advising = GPAEngine.get_strategic_advising(course_status)

        return {
            "profile": {
                "current_cgpa": current_cgpa,
                "completed_credits": completed_credits,
                "target_gpa": target_gpa
            },
            "projection": projection,
            "advising": advising,
            "scale": [
                {"grade": "A", "min_pct": 85, "gpa": 4.00},
                {"grade": "A-", "min_pct": 80, "gpa": 3.66},
                {"grade": "B+", "min_pct": 75, "gpa": 3.33},
                {"grade": "B", "min_pct": 71, "gpa": 3.00},
                {"grade": "B-", "min_pct": 68, "gpa": 2.66},
                {"grade": "C+", "min_pct": 64, "gpa": 2.33},
                {"grade": "C", "min_pct": 60, "gpa": 2.00},
            ]
        }

    class FinalCalcRequest(BaseModel):
        sessional_obtained: float
        sessional_total: float
        final_exam_total: float = 40.0
        target_grade: str = "A"

    @app.post("/api/gpa/calculate-final")
    async def calculate_final_needed(req: FinalCalcRequest):
        from engine.gpa_engine import GPAEngine
        return GPAEngine.calculate_marks_needed_in_final(
            req.sessional_obtained, req.sessional_total, req.final_exam_total, req.target_grade
        )

    class AIQueryRequest(BaseModel):
        query: str

    @app.post("/api/ai/chat")
    async def ai_academic_chat(req: AIQueryRequest):
        from engine.ai_agent import AcademicAIAgent
        agent = monitor_agent.ai_agent if (monitor_agent and hasattr(monitor_agent, "ai_agent")) else AcademicAIAgent()
        
        courses = database.get_all_courses()
        all_activities = database.get_all_activities()
        pending = [a for a in all_activities if a.submission_status not in (SubmissionStatus.SUBMITTED, SubmissionStatus.GRADED) and a.activity_type in (ActivityType.ASSIGNMENT, ActivityType.PROJECT)]
        profile = database.get_student_profile()
        
        # Downloaded files list
        downloads_dir = Path(__file__).resolve().parent.parent / "downloads"
        downloaded_files = [str(f.name) for f in downloads_dir.glob("**/*") if f.is_file()]

        context = {
            "courses": courses,
            "all_activities": all_activities,
            "pending_activities": pending,
            "current_cgpa": float(profile.get("current_cgpa", 2.50)),
            "completed_credits": int(profile.get("completed_credits", 100)),
            "downloaded_files": downloaded_files
        }

        answer = agent.answer_query(req.query, context)
        return {"query": req.query, "response": answer}

    @app.post("/api/trigger-check")
    async def trigger_check(background_tasks: BackgroundTasks):
        if monitor_agent:
            background_tasks.add_task(monitor_agent.run_check_cycle)
            return {"status": "started", "message": "Portal check cycle initiated in background."}
        return {"status": "error", "message": "Monitor agent not attached."}

    class TestMessageRequest(BaseModel):
        phone_number: str
        message: Optional[str] = "🔔 Test notification from your ODOCUST Academic Agent!"

    @app.post("/api/send-test-whatsapp")
    async def send_test_whatsapp(req: TestMessageRequest):
        if not monitor_agent or not monitor_agent.notifier:
            raise HTTPException(status_code=500, detail="Notifier not configured.")
        
        success = monitor_agent.notifier.send_message(req.phone_number, req.message)
        if success:
            return {"status": "success", "message": f"Test message sent to {req.phone_number}"}
        else:
            raise HTTPException(status_code=400, detail="Failed to send message. Check WhatsApp provider settings.")

    # ---------------------------------------------------------------
    # SESSIONAL MARGIN GUARD — /api/margin/*
    # ---------------------------------------------------------------

    class MarkEntryRequest(BaseModel):
        course_id: str
        course_name: str
        component: str
        component_type: str = "other"   # quiz | assignment | midterm | lab | other
        obtained: float
        total: float

    @app.post("/api/margin/add-mark")
    async def add_mark(req: MarkEntryRequest):
        """Add or update a component mark for a course."""
        database.upsert_course_mark(
            req.course_id, req.course_name,
            req.component, req.component_type,
            req.obtained, req.total
        )
        return {"status": "success", "message": f"Mark saved: {req.component} ({req.obtained}/{req.total})"}

    @app.get("/api/margin/report")
    async def get_margin_report():
        """Return per-course sessional margin guard report for all enrolled courses."""
        from engine.margin_guard import MarginGuard, CourseMarksEntry
        all_marks = database.get_all_course_marks()
        all_courses = database.get_all_courses()

        # Group by course
        course_map: Dict[str, list] = {}
        for m in all_marks:
            cid = m["course_id"]
            if cid not in course_map:
                course_map[cid] = []
            course_map[cid].append(m)

        report = []
        # Courses with logged marks
        for cid, marks in course_map.items():
            entries = [
                CourseMarksEntry(
                    course_id=m["course_id"],
                    course_name=m["course_name"],
                    component=m["component"],
                    obtained=m["obtained"],
                    total=m["total"],
                    component_type=m["component_type"],
                    entered_at=m["entered_at"]
                )
                for m in marks
            ]
            margin = MarginGuard.compute_margin(entries)
            report.append({
                "course_id": cid,
                "course_name": marks[0]["course_name"],
                "has_marks": True,
                "components": [
                    {
                        "id": m.get("id"),
                        "component": m["component"],
                        "component_type": m["component_type"],
                        "obtained": m["obtained"],
                        "total": m["total"],
                        "pct": round(m["obtained"] / m["total"] * 100, 1) if m["total"] > 0 else 0,
                        "entered_at": m["entered_at"]
                    }
                    for m in marks
                ],
                **margin
            })

        # Also list enrolled courses that don't have marks yet so student can see all 10 subjects
        for c in all_courses:
            if c.course_id not in course_map:
                empty_margin = MarginGuard.compute_margin([])
                report.append({
                    "course_id": c.course_id,
                    "course_name": c.name,
                    "has_marks": False,
                    "components": [],
                    **empty_margin
                })

        return {"courses": report}

    @app.delete("/api/margin/delete-mark/{mark_id}")
    async def delete_mark(mark_id: int):
        database.delete_course_mark(mark_id)
        return {"status": "success", "message": f"Mark entry {mark_id} deleted."}

    @app.get("/api/margin/marks/{course_id}")
    async def get_marks_for_course(course_id: str):
        return database.get_course_marks(course_id)

    # ---------------------------------------------------------------
    # PRE-SUBMISSION RUBRIC AUDITOR — /api/rubric/*
    # ---------------------------------------------------------------

    class RubricAuditRequest(BaseModel):
        draft_file_path: str
        activity_id: str = ""
        course_name: str = ""
        assignment_title: str = ""
        assignment_description: str = ""

    @app.post("/api/rubric/audit")
    async def run_rubric_audit(req: RubricAuditRequest):
        """Trigger a rubric audit on a draft file path."""
        from engine.rubric_auditor import RubricAuditor
        auditor = RubricAuditor()

        # If activity_id provided, grab description + local file from DB
        assignment_description = req.assignment_description
        assignment_file_path = ""
        if req.activity_id:
            activity = database.get_activity(req.activity_id)
            if activity:
                assignment_description = assignment_description or activity.description
                assignment_file_path = activity.local_file_path

        result = auditor.audit_draft(
            draft_path=req.draft_file_path,
            assignment_description=assignment_description,
            assignment_file_path=assignment_file_path,
            course_name=req.course_name,
            assignment_title=req.assignment_title
        )

        # Persist to DB
        row_id = database.save_rubric_audit(
            result,
            activity_id=req.activity_id,
            course_name=req.course_name,
            assignment_title=req.assignment_title
        )
        result["audit_id"] = row_id
        return result

    @app.post("/api/rubric/upload-and-audit")
    async def upload_and_audit_draft(
        draft_file: UploadFile = File(...),
        course_name: str = Form(""),
        assignment_title: str = Form(""),
        activity_id: str = Form(""),
        assignment_description: str = Form("")
    ):
        """Upload a draft file directly from browser and run the AI Rubric Auditor."""
        from engine.rubric_auditor import RubricAuditor, SUBMISSIONS_DIR
        
        SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
        safe_filename = Path(draft_file.filename).name
        target_path = SUBMISSIONS_DIR / safe_filename
        
        content = await draft_file.read()
        target_path.write_bytes(content)
        
        auditor = RubricAuditor()
        
        desc = assignment_description
        assignment_file_path = ""
        if activity_id:
            act = database.get_activity(activity_id)
            if act:
                desc = desc or act.description
                assignment_file_path = act.local_file_path
                if not course_name:
                    course_name = act.course_name
                if not assignment_title:
                    assignment_title = act.title

        result = auditor.audit_draft(
            draft_path=str(target_path),
            assignment_description=desc,
            assignment_file_path=assignment_file_path,
            course_name=course_name,
            assignment_title=assignment_title
        )

        row_id = database.save_rubric_audit(
            result,
            activity_id=activity_id,
            course_name=course_name,
            assignment_title=assignment_title
        )
        result["audit_id"] = row_id
        return result

    @app.get("/api/rubric/history")
    async def get_audit_history(limit: int = 20):
        """Get recent rubric audit history."""
        return database.get_recent_audits(limit)

    @app.get("/api/rubric/scan-submissions")
    async def scan_submissions_folder():
        """Scan the submissions/ folder for any draft files and audit all."""
        from engine.rubric_auditor import RubricAuditor
        auditor = RubricAuditor()
        results = auditor.scan_submissions_folder()
        saved = []
        for r in results:
            row_id = database.save_rubric_audit(r)
            r["audit_id"] = row_id
            saved.append(r)
        return {"audits": saved, "count": len(saved)}

    # ---------------------------------------------------------------
    # ACADEMIC HEALTH SUMMARY & EXPORT — /api/export/*
    # ---------------------------------------------------------------

    @app.get("/api/export/academic-summary")
    async def export_academic_summary(format: str = "json", download: bool = False):
        """Generates a complete executive academic health and intelligence report."""
        from engine.gpa_engine import GPAEngine
        from engine.margin_guard import MarginGuard, CourseMarksEntry

        profile = database.get_student_profile()
        student_id = _student_id(profile)
        student_name = profile.get("student_name") or "Student"
        courses = database.get_all_courses()
        all_activities = database.get_all_activities()
        all_marks = database.get_all_course_marks()

        current_cgpa = float(profile.get("current_cgpa", 2.53))
        completed_credits = int(round(float(profile.get("completed_credits", 104))))
        target_gpa = float(profile.get("target_gpa", 4.00))
        latest_sgpa = float(profile.get("latest_sgpa", 4.00))
        latest_term = profile.get("latest_term", "Summer 2026")

        sem_courses = [{"course_name": c.name, "credits": 3, "expected_grade": "A"} for c in courses]
        projection = GPAEngine.project_cgpa(current_cgpa, completed_credits, sem_courses)
        course_status = [{"name": c.name, "attendance_pct": c.attendance_pct, "is_fyp": c.is_fyp} for c in courses]
        advising = GPAEngine.get_strategic_advising(course_status)

        # Pending tasks
        pending_tasks = [
            {
                "title": a.title,
                "course": a.course_name,
                "type": a.activity_type.value,
                "deadline": a.deadline.strftime("%Y-%m-%d %H:%M") if a.deadline else "No deadline",
                "remaining": a.remaining_str(),
                "is_fyp": a.is_fyp,
                "priority": a.priority.value
            }
            for a in all_activities
            if a.submission_status not in (SubmissionStatus.SUBMITTED, SubmissionStatus.GRADED)
            and a.activity_type in (ActivityType.ASSIGNMENT, ActivityType.PROJECT)
        ]

        # Margin guard summaries
        course_map: Dict[str, list] = {}
        for m in all_marks:
            cid = m["course_id"]
            if cid not in course_map:
                course_map[cid] = []
            course_map[cid].append(m)

        margin_summaries = []
        for cid, marks in course_map.items():
            entries = [
                CourseMarksEntry(
                    course_id=m["course_id"],
                    course_name=m["course_name"],
                    component=m["component"],
                    obtained=m["obtained"],
                    total=m["total"],
                    component_type=m["component_type"],
                    entered_at=m["entered_at"]
                )
                for m in marks
            ]
            m_res = MarginGuard.compute_margin(entries)
            margin_summaries.append({
                "course_name": marks[0]["course_name"],
                "obtained_total": m_res["obtained_total"],
                "possible_total": m_res["possible_total"],
                "current_pct": m_res["current_pct"],
                "marks_buffer": m_res["marks_buffer"],
                "alert_level": m_res["alert_level"]
            })

        # FYP specific items
        fyp_items = [
            {"title": a.title, "type": a.activity_type.value, "status": a.submission_status.value, "deadline": a.deadline.strftime("%Y-%m-%d %H:%M") if a.deadline else "N/A"}
            for a in all_activities if a.is_fyp
        ]

        summary_data = {
            "generated_at": datetime.now().isoformat(),
            "student": {
                "name": student_name,
                "student_id": student_id,
                "current_cgpa": current_cgpa,
                "completed_credits": completed_credits,
                "target_gpa": target_gpa,
                "latest_sgpa": latest_sgpa,
                "latest_term": latest_term
            },
            "gpa_projection": projection,
            "courses_count": len(courses),
            "courses": [
                {
                    "name": c.name,
                    "code": c.code,
                    "attendance_pct": c.attendance_pct,
                    "is_fyp": c.is_fyp,
                    "attendance_warning": c.attendance_pct < 75.0
                }
                for c in courses
            ],
            "pending_tasks": pending_tasks,
            "fyp_items": fyp_items,
            "margin_guard": margin_summaries,
            "advising": advising
        }

        if format.lower() == "markdown" or download:
            md_lines = [
                "# 🎓 ODOCUST Academic Health & Intelligence Report",
                f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
                f"**Student:** {student_name} (`{student_id}`)  ",
                f"**Current CGPA:** {current_cgpa:.2f} | **Target GPA:** {target_gpa:.2f} | **Latest SGPA:** {latest_sgpa:.2f} ({latest_term})  ",
                f"**Cumulative Completed Credits:** {completed_credits} CH\n",
                "## 📈 GPA Simulation & Projections",
                f"- **Projected CGPA (Straight A's):** {projection.get('projected_cgpa', current_cgpa):.2f} ({projection.get('cgpa_change', 0.0):+.2f})",
                f"- **Mathematical Degree Ceiling:** {projection.get('max_possible_cgpa', current_cgpa):.2f}",
                f"- **Semester GPA Scenario:** {projection.get('semester_gpa', current_cgpa):.2f}\n",
                "## 🛡️ Sessional Margin Guard (15-Mark Buffer to Grade A)",
            ]
            if margin_summaries:
                for mg in margin_summaries:
                    md_lines.append(f"- **{mg['course_name']}**: {mg['obtained_total']}/{mg['possible_total']} ({mg['current_pct']}%) — Buffer Remaining: **{mg['marks_buffer']} marks** [{mg['alert_level'].upper()}]")
            else:
                md_lines.append("_No course component marks logged yet._")

            md_lines.append("\n## 📚 Enrolled Courses & Attendance Status")
            for c in courses:
                att_flag = "⚠️ DANGER (<75%)" if c.attendance_pct < 75.0 else ("⚡ Warning" if c.attendance_pct < 85.0 else "✅ Safe")
                md_lines.append(f"- **{c.name}** (`{c.code or 'N/A'}`): **{c.attendance_pct:.1f}%** [{att_flag}]{' 🎓 [FYP]' if c.is_fyp else ''}")

            md_lines.append("\n## ⏳ Pending Deadlines & Tasks")
            if pending_tasks:
                for pt in pending_tasks:
                    md_lines.append(f"- **[{pt['course']}]** {pt['title']} ({pt['type']}) — Due: {pt['deadline']} ({pt['remaining']})")
            else:
                md_lines.append("🎉 No pending deadlines.")

            md_lines.append("\n## 🎓 Final Year Project (FYP) Command")
            if fyp_items:
                for f in fyp_items:
                    md_lines.append(f"- **{f['title']}** ({f['type']}): Status: `{f['status']}`")
            else:
                md_lines.append("_No FYP activities found._")

            md_lines.append("\n## 💡 Strategic Academic Advising")
            for adv in advising:
                md_lines.append(f"- {adv}")

            md_content = "\n".join(md_lines)
            if download:
                return PlainTextResponse(
                    md_content,
                    media_type="text/markdown",
                    headers={"Content-Disposition": "attachment; filename=ODOCUST_Academic_Health_Report.md"}
                )
            return PlainTextResponse(md_content, media_type="text/markdown")

        return summary_data

    return app



