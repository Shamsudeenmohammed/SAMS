from django.urls import path
from . import views

urlpatterns = [
    path("sessions/", views.session_list, name="session_list"),
    path("sessions/create/", views.create_session, name="create_session"),
    path("sessions/<int:session_id>/", views.manage_session, name="manage_session"),
    path("mark/", views.mark_attendance, name="mark_attendance"),
    path("students/<int:pk>/", views.student_detail, name="student_detail"),
    path("sessions/<int:session_id>/delete/", views.delete_session, name="delete_session"),
    
    # API endpoints
    path("api/subjects/", views.api_subjects, name="api_subjects"),
    path("api/students/", views.api_students, name="api_students"),
    path("api/save-records/", views.api_save_records, name="api_save_records"),

    
]
