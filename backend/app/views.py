import json
from datetime import datetime
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.http import JsonResponse, HttpResponseForbidden, StreamingHttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.shortcuts import redirect
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from django.core.exceptions import ValidationError
from django.db.models import Count, Q

from .models import Facility, Reservation, Equipment, Role
from .forms import FacilityForm, StudentSignUpForm
from .services import create_reservation


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect("/dashboard/")
        return render(request, "auth/login.html", {"error": "Invalid credentials"})
    return render(request, "auth/login.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = StudentSignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.role, _ = Role.objects.get_or_create(name="student")
        user.save()
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return redirect("dashboard")

    return render(request, "auth/register.html", {"form": form})


@login_required
def dashboard(request):
    role = request.user.role.name
    if role == "admin":
        active_facilities = Facility.objects.filter(is_active=True).order_by("name")
        return render(request, "admin/dashboard.html", {
            "facility_form": FacilityForm(),
            "facilities": active_facilities,
            "facility_count": active_facilities.count(),
            "pending_count": Reservation.objects.filter(status="pending").count(),
        })
    return render(request, "student/dashboard.html", {
        "facilities": Facility.objects.filter(is_active=True).order_by("name"),
    })


@login_required
def reserve_page(request):
    return render(request, "student/reserve.html", {
        "facilities": Facility.objects.filter(is_active=True),
    })


# ---------- JSON APIs ----------

@login_required
@require_http_methods(["GET"])
def api_facilities(request):
    return JsonResponse({
        "facilities": [
            {"id": f.id, "name": f.name, "type": f.facility_type,
             "capacity": f.capacity, "location": f.location}
            for f in Facility.objects.filter(is_active=True)
        ]
    })


@login_required
@require_http_methods(["GET"])
def api_check_availability(request):
    """Dynamic AJAX slot availability checker."""
    try:
        fid = int(request.GET["facility_id"])
        start = datetime.fromisoformat(request.GET["start"])
        end = datetime.fromisoformat(request.GET["end"])
    except (KeyError, ValueError):
        return JsonResponse({"error": "Missing/invalid params"}, status=400)

    facility = get_object_or_404(Facility, pk=fid)
    conflict = Reservation.objects.filter(
        facility=facility,
        status__in=["pending", "approved"],
        start_time__lt=end,
        end_time__gt=start,
    ).exists()

    return JsonResponse({"available": not conflict})


@login_required
@csrf_protect
@require_http_methods(["POST"])
def api_create_reservation(request):
    try:
        payload = json.loads(request.body)
        fid = int(payload["facility_id"])
        start = datetime.fromisoformat(payload["start"])
        end = datetime.fromisoformat(payload["end"])
        notes = str(payload.get("notes", ""))[:500]
    except (KeyError, ValueError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid payload"}, status=400)

    facility = get_object_or_404(Facility, pk=fid)
    try:
        res = create_reservation(request.user, facility, start, end, notes)
    except ValidationError as e:
        return JsonResponse({"error": e.messages[0]}, status=409)

    return JsonResponse({
        "id": res.id, "status": res.status,
        "message": "Reservation submitted — awaiting approval",
    }, status=201)


@login_required
@require_http_methods(["GET"])
def api_my_reservations(request):
    qs = Reservation.objects.filter(user=request.user).select_related("facility")
    return JsonResponse({"reservations": [
        {"id": r.id, "facility": r.facility.name,
         "start": r.start_time.isoformat(), "end": r.end_time.isoformat(),
         "status": r.status}
        for r in qs.order_by("-created_at")
    ]})


@login_required
@csrf_protect
@require_http_methods(["POST"])
def api_decide_reservation(request, res_id):
    """Admin approves/rejects via modal — AJAX."""
    if request.user.role.name != "admin":
        return HttpResponseForbidden()

    res = get_object_or_404(Reservation, pk=res_id)
    decision = json.loads(request.body).get("decision")
    if decision not in ("approved", "rejected"):
        return JsonResponse({"error": "Invalid decision"}, status=400)

    res.status = decision
    res.reviewed_by = request.user
    res.save(update_fields=["status", "reviewed_by"])

    return JsonResponse({"id": res.id, "status": res.status})


@login_required
@require_http_methods(["GET"])
def api_dashboard_metrics(request):
    """Powers Chart.js — utilization per facility."""
    if request.user.role.name != "admin":
        return HttpResponseForbidden()

    rows = (Reservation.objects
            .filter(status="approved")
            .values("facility__name")
            .annotate(total=Count("id"))
            .order_by("-total"))

    return JsonResponse({
        "labels": [r["facility__name"] for r in rows],
        "data":   [r["total"] for r in rows],
    })

def root_redirect(request):
    if request.user.is_authenticated:
        return redirect("/dashboard/")
    return redirect("/login/")

@login_required
@require_http_methods(["GET"])
def api_admin_pending(request):
    """Returns all pending reservations for the admin dashboard."""
    if request.user.role.name != "admin":
        return HttpResponseForbidden()

    qs = (Reservation.objects
          .filter(status="pending")
          .select_related("user", "facility")
          .order_by("start_time"))

    return JsonResponse({
        "reservations": [
            {
                "id": r.id,
                "user": r.user.username,
                "facility": r.facility.name,
                "start": r.start_time.isoformat(),
                "end": r.end_time.isoformat(),
                "status": r.status,
                "notes": r.notes or "",
            }
            for r in qs
        ]
    })


@login_required
@csrf_protect
@require_http_methods(["POST"])
def api_create_facility(request):
    if request.user.role.name != "admin":
        return HttpResponseForbidden()

    form = FacilityForm(request.POST)
    if not form.is_valid():
        return JsonResponse({
            "errors": {
                field: [str(error) for error in errors]
                for field, errors in form.errors.items()
            }
        }, status=400)

    facility = form.save()
    return JsonResponse({
        "id": facility.id,
        "name": facility.name,
        "type": facility.get_facility_type_display(),
        "capacity": facility.capacity,
        "location": facility.location,
    }, status=201)