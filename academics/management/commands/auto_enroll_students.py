from django.core.management.base import BaseCommand
from django.db import transaction
from academics.models import Student, Subject, Enrollment

class Command(BaseCommand):
    help = "Auto-enroll students into matching subjects (department + level)."

    def handle(self, *args, **options):
        created_count = 0
        skipped_count = 0
        checked_count = 0

        students = Student.objects.select_related('department', 'level').all()
        subjects = Subject.objects.prefetch_related('departments', 'levels').all()

        with transaction.atomic():
            for student in students:
                for subject in subjects:
                    checked_count += 1
                    enrollment, created, reason = Enrollment.objects.create_if_eligible(student, subject)
                    if created:
                        created_count += 1
                        self.stdout.write(self.style.SUCCESS(f"Enrolled {student.student_id} -> {subject.code}"))
                    else:
                        # reason could be 'Already enrolled' or eligibility reason like 'Student has no department'
                        skipped_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"Done. Checked {checked_count} pairs: created={created_count}, skipped={skipped_count}"
        ))
