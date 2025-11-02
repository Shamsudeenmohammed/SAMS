from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from academics.models import Teacher, Student

User = get_user_model()

class Command(BaseCommand):
    help = "Set default password '123456789' for all teachers and students, using staff_id/student_id as username"

    def handle(self, *args, **kwargs):
        default_password = "123456789"

        # 🔹 Teachers
        for teacher in Teacher.objects.all():
            user, created = User.objects.get_or_create(
                username=teacher.staff_id,   # use staff_id as username
                defaults={
                    "email": getattr(teacher, "email", "") or ""
                }
            )
            user.set_password(default_password)
            user.force_password_change = True
            user.save()
            self.stdout.write(f"✅ Teacher {teacher.staff_id} updated/created")

        # 🔹 Students
        for student in Student.objects.all():
            user, created = User.objects.get_or_create(
                username=student.student_id,  # use student_id as username
                defaults={
                    "email": getattr(student, "email", "") or ""
                }
            )
            user.set_password(default_password)
            user.force_password_change = True
            user.save()
            self.stdout.write(f"✅ Student {student.student_id} updated/created")

        self.stdout.write(self.style.SUCCESS("🎉 All default passwords set successfully!"))
