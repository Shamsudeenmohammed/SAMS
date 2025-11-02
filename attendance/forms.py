
from django import forms
from .models import AttendanceSession, AttendanceRecord

# 🔹 Attendance Session Form
class AttendanceSessionForm(forms.ModelForm):
    class Meta:
        model = AttendanceSession
        fields = ["classroom", "subject", "start_time", "end_time", "note"]

        widgets = {
            "classroom": forms.Select(attrs={"class": "form-control modern-select"}),
            "subject": forms.Select(attrs={"class": "form-control modern-select"}),
            "start_time": forms.TimeInput(
                format="%H:%M",
                attrs={"type": "time", "class": "form-control modern-input"}
            ),
            "end_time": forms.TimeInput(
                format="%H:%M",
                attrs={"type": "time", "class": "form-control modern-input"}
            ),
            "note": forms.Textarea(attrs={"rows": 2, "class": "form-control modern-textarea"}),
        }

    def clean_start_time(self):
        value = self.cleaned_data.get("start_time")
        if isinstance(value, str):
            return forms.TimeField().to_python(value)
        return value

    def clean_end_time(self):
        value = self.cleaned_data.get("end_time")
        if isinstance(value, str):
            return forms.TimeField().to_python(value)
        return value

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_time")
        end = cleaned_data.get("end_time")

        if start and end and end <= start:
            self.add_error("end_time", "End time must be after start time.")
        return cleaned_data



# 🔹 Attendance Record Form
class AttendanceRecordForm(forms.ModelForm):
    class Meta:
        model = AttendanceRecord
        fields = ["student", "status", "comment"]
        widgets = {
            "student": forms.HiddenInput(),  # teacher shouldn't manually change student
            "status": forms.Select(attrs={"class": "form-control"}),
            "comment": forms.TextInput(attrs={"class": "form-control", "placeholder": "Optional comment"}),
        }


