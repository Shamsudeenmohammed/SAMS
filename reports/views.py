from django.shortcuts import render
from django.db.models import Q
from attendance.models import AttendanceRecord

def attendance_report(request):
    """Generate searchable/filterable attendance report"""
    query = request.GET.get("q")
    status_filter = request.GET.get("status")
    date_from = request.GET.get("from")
    date_to = request.GET.get("to")

    attendances = AttendanceRecord.objects.all().select_related("student", "session", "marked_by")

    # 🔍 Search by student, session, or course
    if query:
        attendances = attendances.filter(
            Q(student__student_id__icontains=query) |
            Q(student__user__first_name__icontains=query) |
            Q(student__user__last_name__icontains=query) |
            Q(student__user__username__icontains=query) |
            Q(session__subject__name__icontains=query)
        )

    # 🎯 Status filter
    if status_filter:
        attendances = attendances.filter(status=status_filter)

    # 📅 Date range filter
    if date_from and date_to:
        attendances = attendances.filter(created_at__range=[date_from, date_to])

    context = {"attendances": attendances}
    return render(request, "reports/attendance_report.html", context)
