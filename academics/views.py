from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from .models import ClassRoom, Subject,Enrollment
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required as admin_required

@login_required
def class_list(request):
    classes = ClassRoom.objects.all()
    return render(request, 'academics/class_list.html', {'classes': classes})

@login_required
def subject_list(request):
    subjects = Subject.objects.all()
    return render(request, 'academics/subject_list.html', {'subjects': subjects})



@login_required
def api_available_subjects(request):
    """List subjects teacher is not yet assigned to."""
    teacher = getattr(request.user, 'teacher_profile', None)
    if teacher is None:
        return JsonResponse({'error': 'Teacher profile required'}, status=403)

    subjects = Subject.objects.exclude(teachers=teacher)
    data = [{'id': s.id, 'name': s.name, 'code': s.code} for s in subjects]
    return JsonResponse({'subjects': data})


@login_required
@require_POST
def api_assign_subject(request):
    """
    POST JSON: { "subject_id": int }
    Adds the teacher to the subject.teachers m2m.
    """
    import json
    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    subject_id = payload.get('subject_id')
    if not subject_id:
        return JsonResponse({'error': 'subject_id required'}, status=400)

    teacher = getattr(request.user, 'teacher_profile', None)
    if teacher is None:
        return JsonResponse({'error': 'Teacher profile required'}, status=403)

    subject = get_object_or_404(Subject, id=subject_id)
    subject.teachers.add(teacher)
    subject.save()
    return JsonResponse({'success': True, 'subject': {'id': subject.id, 'name': subject.name}})


# ---------------- CSV Import/Export Views ---------------- #
#import_students_view and download_student_csv_template
import csv
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import get_user_model
from .models import Student, Teacher, Level, Subject, Enrollment, Department

User = get_user_model()

# ---------------- STUDENTS ---------------- #

@login_required
def import_students(request):
    if request.method == "POST":
        csv_file = request.FILES["csv_file"]
        decoded_file = csv_file.read().decode("utf-8").splitlines()
        reader = csv.DictReader(decoded_file)

        for row in reader:
            try:
                student_id = row.get("student_id", "").strip()
                first_name = row.get("first_name", "").strip()
                last_name = row.get("last_name", "").strip()
                email = row.get("email", "").strip() or f"{student_id}@school.com"
                level_name = row.get("level", "").strip()
                department_name = row.get("department", "").strip()

                # --- LEVEL (case-insensitive lookup) ---
                level = Level.objects.filter(name__iexact=level_name).first()
                if not level:
                    messages.error(request, f"❌ Invalid level '{level_name}' for {student_id}")
                    continue

                # --- DEPARTMENT (case-insensitive lookup or create) ---
                department = None
                if department_name:
                    department = Department.objects.filter(name__iexact=department_name).first()
                    if not department:
                        department = Department.objects.create(name=department_name)

                # --- CREATE OR UPDATE USER ---
                user, _ = User.objects.get_or_create(
                    username=student_id,
                    defaults={
                        "first_name": first_name,
                        "last_name": last_name,
                        "email": email,
                        "role": "STUDENT",
                    },
                )

                # --- CREATE OR UPDATE STUDENT ---
                student, created = Student.objects.get_or_create(
                    student_id=student_id,
                    defaults={
                        "user": user,
                        "level": level,
                        "department": department,
                    },
                )

                if not created:
                    student.level = level
                    student.department = department
                    student.save()

                # --- AUTO ENROLL IN SUBJECTS FOR LEVEL ---
                subjects = Subject.objects.filter(levels=level)
                for subject in subjects:
                    Enrollment.objects.get_or_create(
                        student=student,
                        subject=subject,
                        level=level,
                    )

            except Exception as e:
                messages.error(request, f"⚠️ Error importing {student_id or 'Unknown ID'}: {e}")

        messages.success(request, "✅ Students imported successfully!")
        return redirect("import_students")

    return render(request, "academics/import_students.html")

@login_required
def download_student_csv_template(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="student_template.csv"'

    writer = csv.writer(response)
    writer.writerow(["student_id", "first_name", "last_name", "email", "level"])
    writer.writerow(["S001", "John", "Doe", "john@example.com", "Level 100"])
    return response


def export_students(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="students.csv"'

    writer = csv.writer(response)
    writer.writerow(["student_id", "first_name", "last_name", "email", "level", "department"])

    for student in Student.objects.select_related("user", "level"):
        writer.writerow([
            student.student_id,
            student.user.first_name,
            student.user.last_name,
            student.user.email,
            student.level.name if student.level else "",
            student.department.name if student.department else "",
        ])
    return response


# ---------------- TEACHERS ---------------- #

User = get_user_model()
@login_required
def import_teachers(request):
    if request.method == "POST":
        csv_file = request.FILES["csv_file"]
        decoded_file = csv_file.read().decode("utf-8").splitlines()
        reader = csv.DictReader(decoded_file)

        for row in reader:
            try:
                full_name = row.get("Full Name", "").strip()
                first_name, last_name = "", ""

                if " " in full_name:
                    first_name, last_name = full_name.split(" ", 1)
                else:
                    first_name = full_name

                # Create or get User
                user, _ = User.objects.get_or_create(
                    username=row["Username"],
                    defaults={
                        "first_name": first_name,
                        "last_name": last_name,
                        "email": row.get("Email", f"{row['Username']}@school.com"),
                        "role": "TEACHER",
                    },
                )

                # Create or update Teacher profile
                teacher, created = Teacher.objects.get_or_create(
                    staff_id=row["Staff ID"],
                    defaults={
                        "user": user,
                        "course": row.get("Course", ""),
                    },
                )

                if not created:
                    teacher.course = row.get("Course", teacher.course)
                    teacher.save()

            except Exception as e:
                messages.error(request, f"❌ Error importing {row}: {e}")

        messages.success(request, "✅ Teachers imported successfully!")
        return redirect("import_teachers")

    return render(request, "academics/import_teachers.html")

@login_required
def download_teacher_csv_template(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="teacher_template.csv"'

    writer = csv.writer(response)
    writer.writerow(["Staff ID", "Full Name", "Email", "Course", "Username"])
    writer.writerow(["T001", "Alice Smith", "alice@example.com", "Mathematics", "alice123"])
    writer.writerow(["T002", "John Doe", "john@example.com", "Physics", "john_doe"])
    return response

@login_required
def export_teachers(request):
    # Create HTTP response with CSV headers
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="teachers.csv"'

    writer = csv.writer(response)
    
    # Header row
    writer.writerow(["Staff ID", "Full Name", "Email", "Course", "Username"])

    # Fetch teacher data
    teachers = Teacher.objects.select_related("user").all()

    for teacher in teachers:
        writer.writerow([
            teacher.staff_id,
            teacher.user.get_full_name(),
            teacher.user.email,
            teacher.course,
            teacher.user.username
        ])

    return response
