# academics/forms.py
from django import forms


from .models import Enrollment
class EnrollmentForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ['student', 'subject', 'level', 'is_retake']

    def clean(self):
        cleaned = super().clean()
        student = cleaned.get('student')
        subject = cleaned.get('subject')
        level = cleaned.get('level')
        if student and subject:
            # duplicate the eligibility logic
            if subject.departments.exists():
                if student.department is None or not subject.departments.filter(pk=student.department.pk).exists():
                    raise forms.ValidationError("Student's department does not match subject's departments.")
            if subject.levels.exists():
                if level is None or not subject.levels.filter(pk=level.pk).exists():
                    raise forms.ValidationError("This subject is not offered at the selected level.")
        return cleaned
