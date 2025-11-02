from django.urls import path
from . import views

urlpatterns = [
    path('classes/', views.class_list, name='class_list'),
    path('subjects/', views.subject_list, name='subject_list'),

 
    # API endpoints for teacher subject assignments
    path('api/available_subjects/', views.api_available_subjects, name='api_available_subjects'),
    path('api/assign_subject/', views.api_assign_subject, name='api_assign_subject'),

    # CSV Import
    # Student Import
    path("import/students/", views.import_students, name="import_students"),
    path("download-student-template/", views.download_student_csv_template, name="download_student_csv_template"),
    path("export-students/", views.export_students, name="export_students"),

    #Teacher Import
    path("import/teachers/", views.import_teachers, name="import_teachers"),
    path("download-teacher-template/", views.download_teacher_csv_template, name="download_teacher_csv_template"),
    path("export-teachers/", views.export_teachers, name="export_teachers")

]
