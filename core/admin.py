from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Hospital", {"fields": ("role", "phone", "photo")}),)
    list_display = ("username", "email", "role", "is_active")
    list_filter = ("role",)

admin.site.register([DoctorProfile, PatientProfile, OperationRoom, Appointment, Scan, ContactMessage])
