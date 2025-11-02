# accounts/middleware.py
from django.shortcuts import redirect
from django.urls import reverse

class ForcePasswordChangeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # allow password change/logout URLs
            allowed = [
                reverse('password_change'),
                reverse('password_change_done'),
                reverse('logout'),
            ]
            if not any(request.path.startswith(p) for p in allowed):
                if getattr(request.user, "force_password_change", False):
                    return redirect("password_change")

        return self.get_response(request)
