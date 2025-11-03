from django.db.models.signals import post_migrate
from django.contrib.auth import get_user_model
from django.dispatch import receiver

User = get_user_model()

@receiver(post_migrate)
def create_default_admin(sender, **kwargs):
    """
    Automatically create a default admin user after migrations.
    This runs safely even during Render deployment.
    """
    # Avoid running this on non-auth-related migrations
    if sender.name != "accounts":
        return

    # Create or update the admin user
    admin_user, created = User.objects.get_or_create(
        username="admin",
        defaults={
            "email": "admin@example.com",
            "role": User.ADMIN,
        },
    )

    if created:
        admin_user.set_password("admin123")
        admin_user.is_superuser = True
        admin_user.is_staff = True
        admin_user.save()
        print("✅ Default admin user created with role=ADMIN and password=admin123")
    else:
        # Ensure role and permissions stay correct if already exists
        admin_user.role = User.ADMIN
        admin_user.is_superuser = True
        admin_user.is_staff = True
        admin_user.save()
        print("🔄 Admin user already existed — role and privileges updated.")
