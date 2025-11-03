from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect,get_object_or_404
from academics.models import ClassRoom, Subject, Student,Teacher,Attendance  # ✅ fixed import
from attendance.models import AttendanceRecord
from .models import User
from django.db.models import Count
from attendance.models import AttendanceSession
from .forms import ProfilePicForm

import io
import matplotlib.pyplot as plt
from django.http import FileResponse, HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle

from django.contrib.auth import get_user_model
from django.http import HttpResponse

def create_admin(request):
    User = get_user_model()
    if User.objects.filter(is_superuser=True).exists():
        return HttpResponse("✅ Superuser already exists.")
    else:
        user = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="Admin123!"
        )
        return HttpResponse(f"✅ Superuser created: {user.username}")


def home_redirect(request):
    if request.user.is_authenticated:
        return redirect('dashboard')   # logged-in users → dashboard
    return redirect('login')           # guests → login page

@login_required
def redirect_dashboard(request):
    role = getattr(request.user, 'role', 'STUDENT')
    if role == 'ADMIN':
        return redirect('admin_dashboard')
    elif role == 'TEACHER':
        return redirect('teacher_dashboard')
    else:
        return redirect('student_dashboard')


# Profile Picture Upload

@login_required
def upload_profile_pic(request):
    if request.method == "POST":
        form = ProfilePicForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
    return redirect(request.META.get("HTTP_REFERER", "dashboard"))

# User Profile View/Edit
@login_required
def user_profile(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.user != user and request.user.role != "ADMIN":
        # Prevent others from editing unless admin
        return redirect("dashboard")

    if request.method == "POST":
        form = ProfilePicForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            return redirect("user_profile", user_id=user.id)
    else:
        form = ProfilePicForm(instance=user)

    return render(request, "accounts/user_profile.html", {"form": form, "profile_user": user})




# Admin Dashboard
@login_required
def admin_dashboard(request):
    # Count users
    total_students = Student.objects.count()
    total_teachers = Teacher.objects.count()
    total_classes = ClassRoom.objects.count()
    total_subjects = Subject.objects.count()

    # Attendance session and record stats
    total_sessions = AttendanceSession.objects.count()
    total_records = AttendanceRecord.objects.count()

    present_count = AttendanceRecord.objects.filter(status="PRESENT").count()
    absent_count = AttendanceRecord.objects.filter(status="ABSENT").count()
    late_count = AttendanceRecord.objects.filter(status="LATE").count()
    excused_count = AttendanceRecord.objects.filter(status="EXCUSED").count()

    return render(
        request,
        "accounts/admin_dashboard.html",
        {
            "total_students": total_students,
            "total_teachers": total_teachers,
            "total_classes": total_classes,
            "total_subjects": total_subjects,
            "total_sessions": total_sessions,
            "total_records": total_records,
            "present_count": present_count,
            "absent_count": absent_count,
            "late_count": late_count,
            "excused_count": excused_count,
        },
    )


# ================= Teacher Dashboard =================
@login_required
def teacher_dashboard(request):
    teacher = getattr(request.user, "teacher_profile", None)
    if not teacher:
        return render(request, "accounts/not_authorized.html")

    # ✅ Last 10 records from sessions created by this teacher
    attendance_records = (
        AttendanceRecord.objects.filter(session__created_by=request.user)
        .select_related("student__user", "session__subject", "session__classroom")
        .order_by("-session__date")[:10]
    )

    # ✅ Aggregate counts by status
    status_counts = (
        AttendanceRecord.objects.filter(session__created_by=request.user)
        .values("status")
        .annotate(count=Count("id"))
    )

    # ✅ Default counters
    present = absent = late = excused = 0
    for sc in status_counts:
        if sc["status"] == "PRESENT":
            present = sc["count"]
        elif sc["status"] == "ABSENT":
            absent = sc["count"]
        elif sc["status"] == "LATE":
            late = sc["count"]
        elif sc["status"] == "EXCUSED":
            excused = sc["count"]

    return render(
        request,
        "accounts/teacher_dashboard.html",
        {
            "attendance_records": attendance_records,
            "present": present,
            "absent": absent,
            "late": late,
            "excused": excused,
        },
    )

# ================= Teacher View Records =================
@login_required
def teacher_view_records(request):
    teacher = getattr(request.user, "teacher_profile", None)
    if not teacher:
        return render(request, "accounts/not_authorized.html")

    # ✅ All records this teacher marked
    attendance_records = (
        AttendanceRecord.objects.filter(marked_by=teacher)
        .select_related("student__user", "session__classroom", "session__subject")
        .order_by("-marked_at")
    )

    return render(
        request,
        "attendance/teacher_view_records.html",
        {"attendance_records": attendance_records},
    )

# Teacher View Attendance Records
@login_required
def teacher_view_records(request):
    teacher = getattr(request.user, "teacher_profile", None)
    if not teacher:
        return render(request, "accounts/not_authorized.html")
    # Fetch all records marked by this teacher
    attendance_records = AttendanceRecord.objects.filter(
        marked_by=teacher
    ).select_related("student__user", "session__classroom", "session__subject").order_by("-marked_at")

    return render(request, "attendance/teacher_view_records.html", {
        "attendance_records": attendance_records
    })


# Student Dashboard
@login_required
def student_dashboard(request):
    student = getattr(request.user, "student_profile", None)
    if not student:
        return render(request, "accounts/not_authorized.html")

    # 🔹 Fetch recent attendance records (up to 5)
    attendance_records = (
        AttendanceRecord.objects.filter(student=student)
        .select_related("session__subject", "marked_by__user")
        .order_by("-session__date")[:5]
    )

    # 🔹 Count attendance statuses
    status_counts = (
        AttendanceRecord.objects.filter(student=student)
        .values("status")
        .annotate(total=Count("status"))
        .order_by()
    )

    # Default counts
    total_sessions = present = absent = late = excused = 0
    for entry in status_counts:
        total_sessions += entry["total"]
        if entry["status"] == "PRESENT".upper():
            present = entry["total"]
        elif entry["status"] == "ABSENT".upper():
            absent = entry["total"]
        elif entry["status"] == "LATE".upper():
            late = entry["total"]
        elif entry["status"] == "EXCUSED".upper():
            excused = entry["total"]

    return render(
        request,
        "accounts/student_dashboard.html",
        {
            "student": student,
            "attendance_records": attendance_records,
            "total_sessions": total_sessions,
            "present_count": present,
            "absent_count": absent,
            "late_count": late,
            "excused_count": excused
        },
    )

@login_required
def student_all_attendance(request):
    student = get_object_or_404(Student, user=request.user)

    # Fetch all records for this student
    attendance_records = AttendanceRecord.objects.filter(student=student).select_related(
        "session", "session__subject", "marked_by__user"
    ).order_by("-session__date")

    context = {
        "attendance_records": attendance_records,
    }
    return render(request, "attendance/student_all_attendance.html", context)

# Download Attendance Report as PDF
@login_required
def download_attendance_report(request):
    student = get_object_or_404(Student, user=request.user)
    user = student.user

    # 🔹 Attendance records
    records = AttendanceRecord.objects.filter(student=student) \
        .select_related("session__subject") \
        .order_by("session__date")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CenterHeading", alignment=1, fontSize=16, spaceAfter=20))

    # 🔹 Profile Picture (prefer User.profile_pics, fallback to Student.photo)
    img = Paragraph("No Photo", styles["Normal"])  # default
    try:
        if hasattr(user, "profile_pics") and user.profile_pics and hasattr(user.profile_pics, "path"):
            img = Image(user.profile_pics.path, width=1.2 * inch, height=1.2 * inch)
        elif student.photo and hasattr(student.photo, "path"):
            img = Image(student.photo.path, width=1.2 * inch, height=1.2 * inch)
    except Exception:
        img = Paragraph("No Photo", styles["Normal"])

    # 🔹 Student Info
    info = [
        Paragraph(f"<b>{user.get_full_name()}</b>", styles["Normal"]),
        Paragraph(f"Student ID: {student.student_id}", styles["Normal"]),
        Paragraph(f"Email: {user.email}", styles["Normal"]),
        Paragraph(f"Level: {student.level.name if hasattr(student, 'level') and student.level else 'N/A'}", styles["Normal"]),
    ]

    # 🔹 Put Picture + Info Side by Side
    profile_table = Table(
        [[img, info]],
        colWidths=[1.5 * inch, 4.5 * inch]
    )
    profile_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    elements.append(profile_table)
    elements.append(Spacer(1, 12))

    # 🔹 Heading
    elements.append(Paragraph("Attendance Report", styles["CenterHeading"]))
    elements.append(Spacer(1, 12))

    # 🔹 Attendance Table
    data = [["Date", "Subject", "Status"]]
    for record in records:
        date_str = record.session.date.strftime("%Y-%m-%d")
        subject_name = record.session.subject.name if record.session.subject else "N/A"
        data.append([date_str, subject_name, record.status])

    table = Table(data, colWidths=[2 * inch, 3 * inch, 1.5 * inch])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
        ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
    ]))
    elements.append(table)

    # 🔹 Build PDF
    doc.build(elements)
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"attendance_report_{student.student_id}.pdf")


# accounts/views.py
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy

# 🔹 Custom password change view
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy

class MyPasswordChangeView(auth_views.PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("password_change_done")

    def form_valid(self, form):
        response = super().form_valid(form)
        # ✅ Turn off force change after successful update
        self.request.user.force_password_change = False
        self.request.user.save(update_fields=["force_password_change"])
        return response
class PasswordChangeDoneView(auth_views.PasswordChangeDoneView):
    template_name = "accounts/password_change_done.html"