from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ADMIN, DOCTOR, PATIENT = "admin", "doctor", "patient"
    ROLES = [(ADMIN, "Admin"), (DOCTOR, "Doctor"), (PATIENT, "Patient")]
    role = models.CharField(max_length=10, choices=ROLES, default=PATIENT)
    phone = models.CharField(max_length=20, blank=True)
    photo = models.ImageField(upload_to="photos/", blank=True)

    def save(self, *a, **kw):
        if self.is_superuser:
            self.role = self.ADMIN
        super().save(*a, **kw)

    @property
    def display_name(self):
        return self.get_full_name() or self.username


class DoctorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="doctor_profile")
    specialty = models.CharField(max_length=100, default="General Surgery")
    license_no = models.CharField(max_length=50, blank=True)
    years_experience = models.PositiveIntegerField(default=0)
    bio = models.TextField(blank=True)
    approved = models.BooleanField(default=False)

    def __str__(self):
        return f"Dr. {self.user.display_name} ({self.specialty})"


class PatientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="patient_profile")
    date_of_birth = models.DateField(null=True, blank=True)
    blood_type = models.CharField(max_length=3, blank=True)
    address = models.CharField(max_length=255, blank=True)
    emergency_contact = models.CharField(max_length=100, blank=True)
    medical_notes = models.TextField(blank=True)

    def __str__(self):
        return self.user.display_name


class OperationRoom(models.Model):
    name = models.CharField(max_length=50, unique=True)
    equipment = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Appointment(models.Model):
    PENDING, CONFIRMED, COMPLETED, CANCELLED = "pending", "confirmed", "completed", "cancelled"
    STATUSES = [(PENDING, "Pending"), (CONFIRMED, "Confirmed"), (COMPLETED, "Completed"), (CANCELLED, "Cancelled")]
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="patient_appointments")
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, related_name="doctor_appointments")
    room = models.ForeignKey(OperationRoom, null=True, blank=True, on_delete=models.SET_NULL)
    procedure = models.CharField(max_length=150)
    reason = models.TextField(blank=True)
    scheduled_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=STATUSES, default=PENDING)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scheduled_at"]

    def __str__(self):
        return f"{self.procedure} - {self.patient} with {self.doctor} @ {self.scheduled_at:%Y-%m-%d %H:%M}"


class Scan(models.Model):
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="scans")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="+")
    file = models.FileField(upload_to="scans/%Y/%m/")
    description = models.CharField(max_length=200)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=150)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
