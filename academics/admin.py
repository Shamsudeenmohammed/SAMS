# academics/admin.py

from django.contrib import admin
from .models import (
    ClassRoom,
    Teacher,
    Student,
    Subject,
    Enrollment,
    Department,
    Level,
)

# 🔹 Admin Site Customization
admin.site.site_header = "School Administration"
admin.site.site_title = "School Admin Portal"
admin.site.index_title = "Administration Portal"


# 🔹 Basic Registrations
admin.site.register(Level)
admin.site.register(ClassRoom)
admin.site.register(Teacher)


# 🔹 Department Admin
@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    search_fields = ("name", "code")


# 🔹 Subject Admin
@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    search_fields = ("name", "code")
    filter_horizontal = ("departments", "levels", "teachers")


# 🔹 Student Admin
@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("student_id", "full_name", "level", "department")
    list_filter = ("level", "department")
    search_fields = ("student_id", "user__first_name", "user__last_name")


# 🔹 Enrollment Admin
@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "subject", "level", "date_enrolled", "is_retake")
    list_filter = ("level", "subject", "is_retake")
    search_fields = ("student__student_id", "student__user__first_name", "subject__code")


