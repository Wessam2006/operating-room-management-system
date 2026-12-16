from django.urls import path
from django.contrib.auth import views as auth
from . import views as v

urlpatterns = [
    path("", v.home, name="home"),
    path("contact/", v.contact, name="contact"),
    path("register/", v.register, name="register"),
    path("login/", auth.LoginView.as_view(template_name="form.html", extra_context={"title": "Login", "button": "Login"}), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("dashboard/", v.dashboard, name="dashboard"),
    path("profile/", v.profile, name="profile"),
    path("appointments/", v.appointment_list, name="appointments"),
    path("appointments/new/", v.appointment_create, name="appointment_new"),
    path("appointments/<int:pk>/edit/", v.appointment_update, name="appointment_edit"),
    path("appointments/<int:pk>/cancel/", v.appointment_cancel, name="appointment_cancel"),
    path("scans/", v.scan_list, name="scans"),
    path("scans/upload/", v.scan_upload, name="scan_upload"),
    path("scans/<int:pk>/download/", v.scan_download, name="scan_download"),
    path("manage/", v.admin_dashboard, name="admin_dashboard"),
    path("manage/doctor/<int:pk>/<str:action>/", v.doctor_review, name="doctor_review"),
]
