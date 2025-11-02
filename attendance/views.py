# attendance/views.py
import json
from datetime import date

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.dateparse import parse_date
from django.views.decorators.csrf import csrf_exempt

from academics.models import ClassRoom, Subject, Student, Enrollment
from .models import AttendanceSession, AttendanceRecord
from .forms import AttendanceSessionForm


# ====================== Utility Functions ======================

def get_teacher(user):
    """Return teacher profile of the logged-in user (or None)."""
    return getattr(user, "teacher_profile", None)


def get_students_for_classroom(classroom):
    """Return all students enrolled in a given classroom."""
    return (
        Student.objects.filter(enrollments__classroom=classroom)
        .select_related("user")
        .distinct()
    )


def ensure_attendance_records(session, teacher, classroom=None):
    """
    Ensure AttendanceRecord entries exist for all students
    enrolled in the session's subject.
    """
    students = Student.objects.filter(enrollments__subject=session.subject).distinct()
    for student in students:
        AttendanceRecord.objects.get_or_create(
            session=session,
            student=student,
            defaults={"marked_by": teacher},
        )


# ====================== Attendance Views ======================

@login_required
def mark_attendance(request):
    """Allow teachers to mark attendance directly from dashboard."""
    teacher = get_teacher(request.user)
    if not teacher:
        return redirect("dashboard")

    subjects = teacher.subjects.all()
    classrooms = ClassRoom.objects.all()
    selected_subject_id = request.GET.get("subject")

    students = None
    if selected_subject_id:
        students = Student.objects.filter(
            enrollments__subject_id=selected_subject_id
        ).distinct()

    if request.method == "POST":
        subject_id = request.POST.get("subject")
        classroom_id = request.POST.get("classroom") or None
        session_date = request.POST.get("date") or date.today()

        if not subject_id:
            messages.error(request, "⚠ Please select a subject.")
            return redirect("mark_attendance")

        subject = get_object_or_404(Subject, id=subject_id)
        classroom = ClassRoom.objects.filter(id=classroom_id).first() if classroom_id else None

        session, _ = AttendanceSession.objects.get_or_create(
            date=session_date,
            subject=subject,
            classroom=classroom,
            defaults={"created_by": request.user, "start_time": "00:00", "end_time": "23:59"},
        )

        ensure_attendance_records(session, teacher, classroom)

        # Save attendance status and comments
        missing_status = []
        for record in session.attendance_records.select_related("student"):
            status = request.POST.get(f"student_{record.student.id}", "")
            comment = request.POST.get(f"comment_{record.student.id}", "").strip()

            if not status:
                missing_status.append(record.student)
            else:
                record.status = status
                record.comment = comment
                record.marked_by = teacher
                record.save()

        if missing_status:
            names = ", ".join(s.user.get_full_name() for s in missing_status)
            messages.error(request, f"⚠ Please select status for: {names}")
            return redirect("mark_attendance")

        messages.success(request, "✅ Attendance saved successfully!")
        return redirect("teacher_dashboard")

    return render(request, "attendance/mark_attendance.html", {
        "subjects": subjects,
        "classrooms": classrooms,
        "students": students,
        "selected_subject_id": selected_subject_id,
    })


@login_required
def student_detail(request, pk):
    """View details of a specific student."""
    student = get_object_or_404(Student, pk=pk)
    return render(request, "attendance/student_detail.html", {"student": student})


@login_required
def create_session(request):
    """Allow teachers to create a new attendance session."""
    teacher = get_teacher(request.user)
    if not teacher:
        return redirect("dashboard")

    if request.method == "POST":
        form = AttendanceSessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.created_by = teacher.user
            session.save()

            ensure_attendance_records(session, teacher)
            messages.success(request, "✅ Attendance session created.")
            return redirect("manage_session", session_id=session.id)
    else:
        form = AttendanceSessionForm()

    return render(request, "attendance/session_form.html", {"form": form})


@login_required
def manage_session(request, session_id):
    """Manage attendance records for a specific session."""
    session = get_object_or_404(AttendanceSession, id=session_id)
    subject = session.subject

    # Fetch students enrolled in subject
    enrollments = Enrollment.objects.filter(subject=subject).select_related("student", "level")
    students = [e.student for e in enrollments]

    # Ensure attendance records exist
    record_map = {}
    for student in students:
        record, _ = AttendanceRecord.objects.get_or_create(session=session, student=student)
        record_map[student.id] = record

    if request.method == "POST":
        for student_id, record in record_map.items():
            status = request.POST.get(f"student_{student_id}")
            comment = request.POST.get(f"comment_{student_id}", "")
            if status:
                record.status = status
            record.comment = comment
            record.save()
        return redirect("manage_session", session_id=session.id)

    return render(request, "attendance/manage_session.html", {
        "session": session,
        "students": students,
        "record_map": record_map,
    })


@login_required
def session_list(request):
    """List attendance sessions created by the logged-in teacher."""
    teacher = get_teacher(request.user)
    sessions = AttendanceSession.objects.filter(created_by=teacher.user)
    return render(request, "attendance/session_list.html", {"sessions": sessions})


@login_required
def add_session(request):
    """Manually create an attendance session."""
    teacher = get_teacher(request.user)
    if request.method == "POST":
        form = AttendanceSessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.created_by = teacher
            session.save()
            ensure_attendance_records(session, teacher)
            messages.success(request, "✅ Session added.")
            return redirect("session_list")
    else:
        form = AttendanceSessionForm()

    return render(request, "attendance/session_form.html", {"form": form, "edit": False})


@login_required
def delete_session(request, session_id):
    """Delete an attendance session."""
    session = get_object_or_404(AttendanceSession, id=session_id)
    if request.method == "POST":
        session.delete()
        messages.success(request, "Attendance session deleted successfully.")
        return redirect("session_list")  

# ====================== API Endpoints ======================

@login_required
def api_subjects(request):
    """Return subjects taught by logged-in teacher (JSON)."""
    teacher = get_teacher(request.user)
    if not teacher:
        return JsonResponse({"error": "Not authorized"}, status=403)

    subjects = teacher.subjects.all()
    return JsonResponse({
        "subjects": [{"id": s.id, "name": s.name} for s in subjects]
    })


@login_required
def api_classrooms(request):
    """Return all classrooms (JSON)."""
    classrooms = ClassRoom.objects.all()
    return JsonResponse({
        "classrooms": [{"id": c.id, "name": c.name} for c in classrooms]
    })


@login_required
def api_students(request):
    """Return students for a given subject (JSON)."""
    subject_id = request.GET.get("subject_id")
    if not subject_id:
        return JsonResponse({"error": "No subject selected"}, status=400)

    students = Student.objects.filter(enrollments__subject_id=subject_id).distinct()
    return JsonResponse({
        "students": [
            {
                "id": s.id,
                "name": s.user.get_full_name(),
                "student_id": s.student_id,
                "level": s.level.name if s.level else "",
                "photo": s.photo.url if s.photo else "",
                "email": s.user.email,
            }
            for s in students
        ]
    })


@csrf_exempt
@login_required
def api_save_records(request):
    """Save attendance records via API (JSON)."""
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        subject_id = data.get("subject_id")
        classroom_id = data.get("classroom_id")
        date_str = data.get("date")
        records = data.get("records", [])

        if not subject_id or not date_str:
            return JsonResponse({"error": "Missing subject or date"}, status=400)

        subject = get_object_or_404(Subject, id=subject_id)
        classroom = ClassRoom.objects.filter(id=classroom_id).first() if classroom_id else None
        session_date = parse_date(date_str) or date.today()

        for rec in records:
            student = get_object_or_404(Student, id=rec["student_id"])
            AttendanceRecord.objects.update_or_create(
                session__date=session_date,
                student=student,
                subject=subject,
                defaults={"status": rec["status"], "comment": rec.get("comment", ""), "marked_by": request.user},
            )

        return JsonResponse({"success": True, "message": "Attendance saved successfully"})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
