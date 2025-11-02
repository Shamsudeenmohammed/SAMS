from django.contrib import admin
from .models import AttendanceSession, AttendanceRecord


class AttendanceRecordInline(admin.TabularInline):
    model = AttendanceRecord
    extra = 0


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "date", "classroom", "subject", "start_time", "end_time", "created_by")
    list_filter = ("date", "classroom", "subject", "created_by")
    search_fields = ("classroom__name", "subject__name", "created_by__username")
    inlines = [AttendanceRecordInline]


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("session", "student", "status", "marked_by", "marked_at")
    list_filter = ("status", "marked_at", "session__date")
    search_fields = ("student__user__username", "student__student_id", "session__classroom__name")


