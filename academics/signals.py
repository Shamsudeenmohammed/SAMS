from django.db.models.signals import post_save, m2m_changed
from django.dispatch import receiver
from .models import Student, Subject, Enrollment

@receiver(post_save, sender=Student)
def enroll_new_or_updated_student(sender, instance, created, **kwargs):
    # try to enroll this student into all eligible subjects
    for subject in Subject.objects.all():
        Enrollment.objects.create_if_eligible(instance, subject)

@receiver(m2m_changed, sender=Subject.departments.through)
def subject_departments_changed(sender, instance, action, **kwargs):
    # when subject departments change, try enrolling students who now match
    if action in ("post_add", "post_remove", "post_clear"):
        for student in Student.objects.all():
            Enrollment.objects.create_if_eligible(student, instance)
