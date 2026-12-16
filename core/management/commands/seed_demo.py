import random
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import *


class Command(BaseCommand):
    help = "Create demo users, rooms and appointments"

    def handle(self, *a, **kw):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@ors.local", "admin12345")
        for n in ("OR-1 Cardiac", "OR-2 Orthopedic", "OR-3 General", "OR-4 Neuro"):
            OperationRoom.objects.get_or_create(name=n, defaults={"equipment": "Anesthesia machine, surgical lights, monitors"})
        specs = ["Cardiac Surgery", "Orthopedics", "General Surgery", "Neurosurgery"]
        docs, pats = [], []
        for i, s in enumerate(specs, 1):
            u, c = User.objects.get_or_create(username=f"doctor{i}", defaults={"first_name": f"Doc{i}", "last_name": "Surgeon", "role": "doctor", "email": f"doctor{i}@ors.local"})
            if c:
                u.set_password("pass12345"); u.save()
            DoctorProfile.objects.get_or_create(user=u, defaults={"specialty": s, "approved": True, "years_experience": 5 + i * 3, "license_no": f"LIC-{1000+i}", "bio": f"Experienced {s.lower()} specialist."})
            docs.append(u)
        for i in range(1, 7):
            u, c = User.objects.get_or_create(username=f"patient{i}", defaults={"first_name": f"Patient{i}", "last_name": "Test", "role": "patient", "email": f"patient{i}@ors.local"})
            if c:
                u.set_password("pass12345"); u.save()
            PatientProfile.objects.get_or_create(user=u, defaults={"blood_type": random.choice(["A+", "O+", "B+", "AB-"])})
            pats.append(u)
        rooms, procs = list(OperationRoom.objects.all()), ["Appendectomy", "Knee Replacement", "Bypass Surgery", "Hernia Repair", "Craniotomy", "Gallbladder Removal"]
        if not Appointment.objects.exists():
            for k in range(30):
                t = timezone.now().replace(minute=0, second=0, microsecond=0) + timezone.timedelta(days=random.randint(-120, 30), hours=k % 8 + 8)
                st = "completed" if t < timezone.now() else random.choice(["pending", "confirmed"])
                Appointment.objects.create(patient=random.choice(pats), doctor=random.choice(docs), room=random.choice(rooms), procedure=random.choice(procs), scheduled_at=t, status=st if random.random() > .1 else "cancelled")
        self.stdout.write(self.style.SUCCESS("Demo data ready. admin/admin12345, doctor1/pass12345, patient1/pass12345"))
