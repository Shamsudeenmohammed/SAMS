# academics/models.py

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError

User = settings.AUTH_USER_MODEL



# 🔹 Core Academic Models


class Level(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.name


class ClassRoom(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Teacher(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="teacher_profile"
    )
    staff_id = models.CharField(max_length=50, unique=True)
    course = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name()} [{self.staff_id}]"


class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=20, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Student(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_profile"
    )
    student_id = models.CharField(max_length=50, unique=True)
    photo = models.ImageField(upload_to="students/", blank=True, null=True)

    level = models.ForeignKey(
        Level, on_delete=models.SET_NULL, null=True, blank=True, related_name="students"
    )
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="students"
    )

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.student_id})"

    @property
    def full_name(self):
        return f"{self.user.first_name} {self.user.last_name}"


class Subject(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, unique=True)
    teachers = models.ManyToManyField(Teacher, blank=True, related_name="subjects")
    levels = models.ManyToManyField(Level, blank=True, related_name="subjects")
    departments = models.ManyToManyField(Department, blank=True, related_name="subjects")

    class Meta:
        unique_together = ("name", "code")

    def __str__(self):
        return f"{self.name} ({self.code})"



# 🔹 Enrollment Models

class EnrollmentManager(models.Manager):
    def create_if_eligible(self, student, subject, level=None, is_retake=False):
        """
        Enrolls a student into a subject if eligible.
        Rules:
        - Same level → Always allowed.
        - Higher → Lower → Allowed only if is_retake=True.
        - Lower → Higher → Not allowed.
        - If is_retake=True, bypass subject-level eligibility.
        """

        level = level or student.level
        if level is None:
            return None, False, "❌ Student has no level assigned."

        # --- Extract numeric value from level code (e.g. L200 → 200)
        def level_value(lvl):
            try:
                return int(''.join(filter(str.isdigit, lvl.code)))
            except Exception:
                return 0

        student_level_val = level_value(student.level)
        target_level_val = level_value(level)

        # --- Rule 1: Lower → Higher (Not allowed)
        if target_level_val > student_level_val:
            return None, False, f"❌ Cannot enroll in higher level ({level.name})."

        # --- Rule 2: Higher → Lower (Must be retake)
        if target_level_val < student_level_val and not is_retake:
            return None, False, f"⚠ Must be a retake to enroll in lower level ({level.name})."

        # --- Department eligibility check
        if subject.departments.exists():
            if student.department is None:
                return None, False, "❌ Student has no department assigned."
            if not subject.departments.filter(pk=student.department.pk).exists():
                return None, False, "❌ Student's department not in subject's departments."

        # --- Level eligibility check (bypass if retake)
        if not is_retake:
            if subject.levels.exists() and not subject.levels.filter(pk=level.pk).exists():
                return None, False, "❌ This subject is not offered at the selected level."

        # --- Create or return existing enrollment
        enrollment, created = self.get_or_create(
            student=student,
            subject=subject,
            level=level,
            defaults={"is_retake": is_retake},
        )

        if created:
            return enrollment, True, None
        return enrollment, False, "ℹ Already enrolled in this subject and level."


class Enrollment(models.Model):
    student = models.ForeignKey("Student", on_delete=models.CASCADE, related_name="enrollments")
    subject = models.ForeignKey("Subject", on_delete=models.CASCADE, related_name="enrollments")
    level = models.ForeignKey("Level", on_delete=models.CASCADE, related_name="enrollments")

    date_enrolled = models.DateField(auto_now_add=True)
    is_retake = models.BooleanField(default=False)

    objects = EnrollmentManager()

    class Meta:
        unique_together = ("student", "subject", "level")

    def __str__(self):
        return f"{self.student.full_name} → {self.subject} ({self.level})"

    def clean(self):
        # --- Department validation
        if self.subject.departments.exists():
            if self.student.department is None:
                raise ValidationError("Student has no department set.")
            if not self.subject.departments.filter(pk=self.student.department.pk).exists():
                raise ValidationError("Student's department does not match subject departments.")

        # --- Level validation (bypass if retake)
        if not self.is_retake:
            if self.subject.levels.exists():
                if self.level is None:
                    raise ValidationError("Enrollment must have a level.")
                if not self.subject.levels.filter(pk=self.level.pk).exists():
                    raise ValidationError("This subject is not offered at the selected level.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)




# 🔹 Attendance Model

class Attendance(models.Model):
    student = models.ForeignKey(
        "Student",
        on_delete=models.CASCADE,
        related_name="academic_attendance"  # 👈 unique name
    )
    subject = models.ForeignKey("Subject", on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=20, choices=[("Present", "Present"), ("Absent", "Absent")])
    classroom = models.ForeignKey("ClassRoom", null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.student} - {self.subject} ({self.date})"




