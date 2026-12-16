from functools import wraps
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.http import FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import *
from .models import *


def role_required(*roles):
    def deco(fn):
        @wraps(fn)
        @login_required
        def wrapper(request, *a, **kw):
            if request.user.role not in roles:
                raise PermissionDenied
            return fn(request, *a, **kw)
        return wrapper
    return deco


def appointments_for(user):
    qs = Appointment.objects.select_related("patient", "doctor", "room")
    if user.role == User.DOCTOR:
        return qs.filter(doctor=user)
    if user.role == User.PATIENT:
        return qs.filter(patient=user)
    return qs


def scans_for(user):
    qs = Scan.objects.select_related("patient", "uploaded_by")
    if user.role == User.PATIENT:
        return qs.filter(patient=user)
    if user.role == User.DOCTOR:
        return qs.filter(patient__patient_appointments__doctor=user).distinct()
    return qs


def home(request):
    return render(request, "home.html", {
        "doctors": DoctorProfile.objects.filter(approved=True).select_related("user")[:6],
        "stats": {"doctors": DoctorProfile.objects.filter(approved=True).count(),
                  "rooms": OperationRoom.objects.filter(is_active=True).count(),
                  "operations": Appointment.objects.filter(status="completed").count()},
    })


def contact(request):
    form = ContactForm(request.POST or None, initial={"name": request.user.display_name, "email": request.user.email} if request.user.is_authenticated else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Thanks! Your message was sent to our team.")
        return redirect("contact")
    return render(request, "form.html", {"form": form, "title": "Contact Us", "button": "Send"})


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        if user.role == User.DOCTOR:
            messages.info(request, "Account created. An administrator must approve your doctor profile before patients can book you.")
        return redirect("profile")
    return render(request, "form.html", {"form": form, "title": "Create Account", "button": "Register"})


@login_required
def dashboard(request):
    u = request.user
    if u.role == User.ADMIN:
        return redirect("admin_dashboard")
    qs = appointments_for(u)
    return render(request, "dashboard.html", {
        "upcoming": qs.filter(scheduled_at__gte=timezone.now()).exclude(status="cancelled")[:6],
        "counts": {s: qs.filter(status=s).count() for s, _ in Appointment.STATUSES},
        "scan_count": scans_for(u).count(),
    })


@login_required
def profile(request):
    u = request.user
    pf = None
    if u.role == User.DOCTOR:
        pf = DoctorProfileForm(request.POST or None, instance=DoctorProfile.objects.get_or_create(user=u)[0], prefix="p")
    elif u.role == User.PATIENT:
        pf = PatientProfileForm(request.POST or None, instance=PatientProfile.objects.get_or_create(user=u)[0], prefix="p")
    uf = UserForm(request.POST or None, request.FILES or None, instance=u, prefix="u")
    if request.method == "POST" and uf.is_valid() and (pf is None or pf.is_valid()):
        uf.save()
        if pf:
            pf.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "profile.html", {"uf": uf, "pf": pf})


@login_required
def appointment_list(request):
    qs = appointments_for(request.user)
    status = request.GET.get("status")
    if status:
        qs = qs.filter(status=status)
    return render(request, "appointments.html", {"appointments": qs.order_by("-scheduled_at"), "statuses": Appointment.STATUSES, "current": status})


@role_required(User.PATIENT)
def appointment_create(request):
    form = AppointmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        a = form.save(commit=False)
        a.patient = request.user
        a.save()
        messages.success(request, "Appointment requested. The doctor will confirm it and assign a room.")
        return redirect("appointments")
    return render(request, "form.html", {"form": form, "title": "Book an Appointment", "button": "Request"})


@role_required(User.DOCTOR, User.ADMIN)
def appointment_update(request, pk):
    a = get_object_or_404(appointments_for(request.user), pk=pk)
    form = AppointmentUpdateForm(request.POST or None, instance=a)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Appointment updated.")
        return redirect("appointments")
    return render(request, "form.html", {"form": form, "title": f"Manage: {a.procedure} ({a.patient.display_name}, {a.scheduled_at:%d %b %H:%M})", "button": "Save"})


@require_POST
@login_required
def appointment_cancel(request, pk):
    a = get_object_or_404(appointments_for(request.user), pk=pk)
    if a.status in ("pending", "confirmed"):
        a.status = "cancelled"
        a.save()
        messages.warning(request, "Appointment cancelled.")
    return redirect("appointments")


@login_required
def scan_list(request):
    return render(request, "scans.html", {"scans": scans_for(request.user)})


@role_required(User.DOCTOR, User.PATIENT, User.ADMIN)
def scan_upload(request):
    u = request.user
    form = ScanForm(request.POST or None, request.FILES or None)
    if u.role == User.PATIENT:
        del form.fields["patient"]
    else:
        form.fields["patient"].queryset = User.objects.filter(role=User.PATIENT)
    if request.method == "POST" and form.is_valid():
        s = form.save(commit=False)
        if u.role == User.PATIENT:
            s.patient = u
        s.uploaded_by = u
        s.save()
        messages.success(request, "Scan uploaded.")
        return redirect("scans")
    return render(request, "form.html", {"form": form, "title": "Upload Scan / Report", "button": "Upload", "multipart": True})


@login_required
def scan_download(request, pk):
    s = get_object_or_404(scans_for(request.user), pk=pk)
    return FileResponse(s.file.open("rb"), as_attachment=False, filename=s.file.name.split("/")[-1])


@role_required(User.ADMIN)
def admin_dashboard(request):
    A = Appointment.objects
    monthly = A.annotate(m=TruncMonth("scheduled_at")).values("m").annotate(c=Count("id")).order_by("m")
    per_doc = User.objects.filter(role="doctor").annotate(c=Count("doctor_appointments")).order_by("-c")[:8]
    rooms = OperationRoom.objects.annotate(c=Count("appointment", filter=~Q(appointment__status="cancelled")))
    procs = A.values("procedure").annotate(c=Count("id")).order_by("-c")[:6]
    status = {s: A.filter(status=s).count() for s, _ in Appointment.STATUSES}
    charts = {
        "monthly": {"labels": [m["m"].strftime("%b %Y") for m in monthly if m["m"]], "data": [m["c"] for m in monthly if m["m"]]},
        "status": {"labels": [s.title() for s in status], "data": list(status.values())},
        "doctors": {"labels": [d.display_name for d in per_doc], "data": [d.c for d in per_doc]},
        "rooms": {"labels": [r.name for r in rooms], "data": [r.c for r in rooms]},
        "procs": {"labels": [p["procedure"] for p in procs], "data": [p["c"] for p in procs]},
    }
    return render(request, "admin_dashboard.html", {
        "charts": charts,
        "kpis": {"Patients": User.objects.filter(role="patient").count(), "Doctors": User.objects.filter(role="doctor").count(),
                 "Appointments": A.count(), "Scans": Scan.objects.count(), "Pending": status["pending"]},
        "pending_doctors": DoctorProfile.objects.filter(approved=False).select_related("user"),
        "inquiries": ContactMessage.objects.all()[:10],
        "upcoming": A.filter(scheduled_at__gte=timezone.now()).exclude(status="cancelled").select_related("patient", "doctor", "room")[:8],
    })


@require_POST
@role_required(User.ADMIN)
def doctor_review(request, pk, action):
    d = get_object_or_404(DoctorProfile, pk=pk)
    if action == "approve":
        d.approved = True
        d.save()
        messages.success(request, f"{d} approved.")
    elif action == "reject":
        d.user.delete()
        messages.warning(request, "Doctor registration rejected and removed.")
    return redirect("admin_dashboard")
