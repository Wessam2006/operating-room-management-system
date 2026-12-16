import os
from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from .models import *

DT = forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")


class RegisterForm(UserCreationForm):
    role = forms.ChoiceField(choices=[(User.PATIENT, "Patient"), (User.DOCTOR, "Doctor / Surgeon")])

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "role", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data["role"]
        user.save()
        (DoctorProfile if user.role == User.DOCTOR else PatientProfile).objects.create(user=user)
        return user


class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone", "photo")


class DoctorProfileForm(forms.ModelForm):
    class Meta:
        model = DoctorProfile
        fields = ("specialty", "license_no", "years_experience", "bio")


class PatientProfileForm(forms.ModelForm):
    class Meta:
        model = PatientProfile
        fields = ("date_of_birth", "blood_type", "address", "emergency_contact", "medical_notes")
        widgets = {"date_of_birth": forms.DateInput(attrs={"type": "date"})}


class AppointmentForm(forms.ModelForm):
    scheduled_at = forms.DateTimeField(widget=DT, input_formats=["%Y-%m-%dT%H:%M"])

    class Meta:
        model = Appointment
        fields = ("doctor", "procedure", "scheduled_at", "reason")

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["doctor"].queryset = User.objects.filter(role=User.DOCTOR, doctor_profile__approved=True)
        self.fields["doctor"].label_from_instance = lambda u: f"Dr. {u.display_name} - {u.doctor_profile.specialty}"

    def clean_scheduled_at(self):
        t = self.cleaned_data["scheduled_at"]
        if t < timezone.now():
            raise forms.ValidationError("Choose a future date and time.")
        return t

    def clean(self):
        d = super().clean()
        doc, t = d.get("doctor"), d.get("scheduled_at")
        if doc and t:
            lo, hi = t - timezone.timedelta(hours=1), t + timezone.timedelta(hours=1)
            if Appointment.objects.filter(doctor=doc, scheduled_at__gt=lo, scheduled_at__lt=hi).exclude(status="cancelled").exists():
                raise forms.ValidationError("This doctor is busy within an hour of that time. Pick another slot.")
        return d


class AppointmentUpdateForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ("status", "room", "notes")

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["room"].queryset = OperationRoom.objects.filter(is_active=True)

    def clean(self):
        d = super().clean()
        room, inst = d.get("room"), self.instance
        if room and d.get("status") in ("confirmed", "pending"):
            lo, hi = inst.scheduled_at - timezone.timedelta(hours=1), inst.scheduled_at + timezone.timedelta(hours=1)
            if Appointment.objects.filter(room=room, scheduled_at__gt=lo, scheduled_at__lt=hi).exclude(pk=inst.pk).exclude(status="cancelled").exists():
                raise forms.ValidationError(f"{room} is already booked around that time.")
        return d


class ScanForm(forms.ModelForm):
    class Meta:
        model = Scan
        fields = ("patient", "file", "description")

    def clean_file(self):
        f = self.cleaned_data["file"]
        if os.path.splitext(f.name)[1].lower() not in (".pdf", ".png", ".jpg", ".jpeg", ".dcm"):
            raise forms.ValidationError("Allowed: PDF, PNG, JPG, DICOM (.dcm).")
        if f.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            raise forms.ValidationError(f"Max size is {settings.MAX_UPLOAD_MB} MB.")
        return f


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("name", "email", "subject", "message")
