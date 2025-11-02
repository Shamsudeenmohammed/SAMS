# accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom user model for SAMS.
    Use AUTH_USER_MODEL = 'accounts.User' in settings.py
    """
    force_password_change = models.BooleanField(default=False)

    ADMIN = 'ADMIN'
    TEACHER = 'TEACHER'
    STUDENT = 'STUDENT'

    ROLE_CHOICES = (
        (ADMIN, 'Admin'),
        (TEACHER, 'Teacher'),
        (STUDENT, 'Student'),
    )

    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=STUDENT)

    @property
    def is_admin(self):
        return self.role == self.ADMIN

    @property
    def is_teacher(self):
        return self.role == self.TEACHER

    @property
    def is_student(self):
        return self.role == self.STUDENT

    def __str__(self):
        # prefer full name if set, else username
        full = self.get_full_name()
        return f"{full or self.username} ({self.role})"

# add profile picture field
def user_profile_path(instance, filename):
    # Upload to media/profile_pics/<username>/<filename>
    return f"profile_pics/{instance.username}/{filename}"
# dynamically add profile_pic field to User model
User.add_to_class('profile_pic', models.ImageField(upload_to=user_profile_path, null=True, blank=True))