from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views, views_notify, views_reports

urlpatterns = [
    path("", views.root_redirect, name="root"), 
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("student/reserve/", views.reserve_page, name="reserve"),

    # existing APIs
    path("api/facilities/", views.api_facilities, name="api_facilities"),
    path("api/check-availability/", views.api_check_availability, name="api_check"),
    path("api/reservations/", views.api_create_reservation, name="api_create_res"),
    path("api/reservations/mine/", views.api_my_reservations, name="api_my_res"),
    path("api/admin/reservations/<int:res_id>/decide/",
         views.api_decide_reservation, name="api_decide"),
    path("api/admin/metrics/", views.api_dashboard_metrics, name="api_metrics"),
    path("api/admin/pending/", views.api_admin_pending, name="api_admin_pending"),
    path("api/admin/facilities/", views.api_create_facility, name="api_create_facility"),
    
    # NEW — SSE
    path("api/notify/stream/", views_notify.notify_stream, name="notify_stream"),

    # NEW — reports
    path("api/reports/reservations.csv", views_reports.export_reservations_csv, name="report_csv"),
    path("api/reports/reservations.pdf", views_reports.export_reservations_pdf, name="report_pdf"),
]