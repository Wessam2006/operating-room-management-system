# ORS Hospital Information System - Operation Rooms Department

A Django + PostgreSQL web app simulating a hospital operation-rooms (surgery) department, with Bootstrap 5 responsive UI.

## Features
| Requirement | Implementation |
|---|---|
| Public home page | `/` - live stats, list of approved surgeons, contact link |
| Roles | **Admin**, **Doctor**, **Patient** (custom `User.role`, enforced by `role_required`) |
| Registration & login | `/register/`, `/login/` (Django auth, hashed passwords, CSRF) |
| Profiles | Doctor: specialty, license, experience, bio. Patient: DOB, blood type, address, emergency contact, notes. Photo upload for all |
| File uploads | Patients/doctors upload scans (PDF/PNG/JPG/DICOM, 20 MB max, validated). Downloads go through a permission-checked view; profile photos use static media serving |
| Appointments | Patient requests (with doctor-conflict check) -> doctor/admin confirms, assigns an operating room (room double-booking check), completes, or cancels |
| Contact form | `/contact/` stored in DB, shown on admin dashboard |
| Admin dashboard | `/manage/` - KPIs, Chart.js charts (monthly trend, status, doctor workload, room utilisation, top procedures), doctor approval queue, inquiries, schedule |
| Responsive | Bootstrap 5, mobile navbar, responsive tables/cards |
| Data admin | Django admin at `/admin/` (rooms, users, all models) |

### Role permissions
- **Patient:** book/cancel own appointments, upload/view own scans, edit profile.
- **Doctor** (needs admin approval to be bookable): see own appointments, confirm/assign room/complete, view and upload scans of own patients.
- **Admin:** everything, plus analytics, doctor approval, user/room management.

## Run it

Requirements: Python 3.10+, PostgreSQL 14+ (or Docker).

```bash
# 1. Database (option A: Docker)
docker compose up -d
#    (option B: your own Postgres) 
#    CREATE USER ors_user WITH PASSWORD 'ors_pass' CREATEDB; CREATE DATABASE ors_db OWNER ors_user;

# 2. Python env
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Migrate, load demo data, run
python manage.py makemigrations core
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```
Open http://127.0.0.1:8000

Demo logins (from `seed_demo`): `admin / admin12345`, `doctor1 / pass12345`, `patient1 / pass12345`.

Override DB/settings via env vars: `DB_NAME DB_USER DB_PASSWORD DB_HOST DB_PORT SECRET_KEY DEBUG ALLOWED_HOSTS`.

## Project layout
```
ors/            settings, urls, wsgi
core/models.py  User, DoctorProfile, PatientProfile, OperationRoom, Appointment, Scan, ContactMessage
core/views.py   role-based views, analytics aggregation
core/forms.py   validation (future dates, conflicts, file types)
core/templates/ Bootstrap 5 templates
core/management/commands/seed_demo.py
```

## Notes for production
Set `DEBUG=0`, a strong `SECRET_KEY`, serve with gunicorn + nginx, store `media/` on protected storage. This is a simulation: do not use it with real patient data without proper security/compliance work (HIPAA/GDPR).
