# accounts/forms.py
from django import forms
from .models import User as CustomUser

class ProfilePicForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ["profile_pic"]
