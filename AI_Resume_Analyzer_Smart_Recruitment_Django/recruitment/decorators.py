from functools import wraps
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect

def role_required(role):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            profile = getattr(request.user, "profile", None)
            if not request.user.is_superuser and (profile is None or profile.role != role):
                messages.error(request, "You are not authorized to access this page.")
                return redirect("dashboard")
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator
