from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.home_redirect, name='home'),
    path('dashboard/', views.redirect_dashboard, name='dashboard'),

    # dashboards
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('teacher-dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path("records/", views.teacher_view_records, name="teacher_view_records"),
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),
    path("student/attendance/all/", views.student_all_attendance, name="student_all_attendance"),
    path("upload-profile-pic/", views.upload_profile_pic, name="upload_profile_pic"),
    path("profile/<int:user_id>/", views.user_profile, name="user_profile"),
    path("student/download-report/", views.download_attendance_report, name="download_attendance_report"),

    #password change
    path("password_change/", views.MyPasswordChangeView.as_view(), name="password_change"),
    path("password_change/done/", views.PasswordChangeDoneView.as_view(
        template_name="accounts/password_change_done.html"
    ), name="password_change_done"),

    path("create-admin/", views.create_admin, name="create_admin"),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
