from django.http import HttpResponseForbidden
from django.shortcuts import redirect

# Map URL-prefix → required role
PROTECTED_PREFIXES = {
    "/admin-panel/":      {"admin"},
    "/api/admin/":        {"admin"},
    "/api/reports/":      {"admin"},
    "/student/":          {"student", "faculty"},
    "/api/reservations/": {"student", "faculty", "admin"},
}

PUBLIC_PREFIXES = ("/login/", "/register/", "/static/", "/django-admin/")
SSE_PATHS = ("/api/notify/stream/",)


class RBACMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # 1. Public paths bypass auth entirely
        if any(path.startswith(p) for p in PUBLIC_PREFIXES):
            return self.get_response(request)

        # 2. SSE needs authentication, but no specific role
        if any(path.startswith(p) for p in SSE_PATHS):
            if not request.user.is_authenticated:
                return HttpResponseForbidden("Authentication required")
            return self.get_response(request)

        # 3. Unauthenticated users get redirected (or 403 on API)
        if not request.user.is_authenticated:
            if path.startswith("/api/"):
                return HttpResponseForbidden("Authentication required")
            return redirect(f"/login/?next={path}")

        # 4. RBAC check — safely handles URLs that aren't in the map
        allowed_roles = None
        for prefix, roles in PROTECTED_PREFIXES.items():
            if path.startswith(prefix):
                allowed_roles = roles
                break

        if allowed_roles is not None:
            user_role = getattr(request.user.role, "name", None)
            if user_role not in allowed_roles:
                return HttpResponseForbidden("403 Forbidden — insufficient role")

        return self.get_response(request)