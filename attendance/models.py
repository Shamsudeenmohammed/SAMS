# attendance/models.py
from django.db import models
from django.conf import settings
from academics.models import ClassRoom, Subject, Student, Teacher


User = settings.AUTH_USER_MODEL


# ====================== Attendance Session ======================

class AttendanceSession(models.Model):
    """Represents a single attendance session (date, time, subject, classroom)."""

    date = models.DateField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="attendance_sessions"
    )
    classroom = models.ForeignKey(
        ClassRoom,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_sessions"
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_sessions"
    )
    start_time = models.TimeField()
    end_time = models.TimeField()
    note = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Session on {self.date} ({self.classroom or 'All Students'})"


# ====================== Attendance Record ======================

class AttendanceRecord(models.Model):
    session = models.ForeignKey("AttendanceSession", on_delete=models.CASCADE, related_name="attendance_records")
    student = models.ForeignKey("academics.Student", on_delete=models.CASCADE, related_name="session_attendance")
    status = models.CharField(max_length=20, choices=[("Present", "Present"), ("Absent", "Absent")])
    comment = models.TextField(blank=True, null=True)
    marked_by = models.ForeignKey("academics.Teacher", null=True, blank=True, on_delete=models.SET_NULL)
    marked_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.student} - {self.session.subject} ({self.session.date})"


# ====================== CSV Import ======================

class CSVImport(models.Model):
    """
    Stores uploaded CSVs and the result of parsing/processing them.
    - file: stored CSV file
    - uploaded_by: who uploaded
    - uploaded_at: timestamp
    - processed: whether import was attempted (True after confirm)
    - preview_data: small JSON summary/preview for display
    - errors: list of errors discovered during parsing/processing
    - summary: final statistics (e.g. how many records imported successfully)
    """

    file = models.FileField(upload_to="csv_uploads/")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed = models.BooleanField(default=False)
    preview_data = models.JSONField(null=True, blank=True)
    errors = models.JSONField(null=True, blank=True)
    summary = models.JSONField(null=True, blank=True)

    def __str__(self):
        return f"CSVImport #{self.id} by {self.uploaded_by or 'unknown'} @ {self.uploaded_at}"
