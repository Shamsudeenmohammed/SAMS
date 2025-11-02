from django.db import migrations

def assign_classrooms(apps, schema_editor):
    Enrollment = apps.get_model("academics", "Enrollment")
    Subject = apps.get_model("academics", "Subject")

    for enrollment in Enrollment.objects.all():
        subject = enrollment.subject
        classrooms = subject.classrooms.all()

        if classrooms.exists():
            # Pick the first classroom linked to the subject
            enrollment.classroom = classrooms.first()
            enrollment.save()
        else:
            # 🚨 If no classroom linked to subject, fallback to student's classroom
            if enrollment.student.classroom:
                enrollment.classroom = enrollment.student.classroom
                enrollment.save()
            # If still none, you may want to create a default classroom later.

class Migration(migrations.Migration):

    dependencies = [
        ("academics", "0004_csvupload"),
    ]


    operations = [
        migrations.RunPython(assign_classrooms, reverse_code=migrations.RunPython.noop),
    ]
