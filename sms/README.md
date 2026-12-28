# Student Management System

A responsive Flask + SQLite student information management application with OOP managers, admin authentication, student records, attendance, results, fees, teachers, classes, analytics and CSV/JSON exports.

## Run locally
1. Install Python 3.10 or newer.
2. Open this folder in VS Code / terminal.
3. Create and activate a virtual environment:
   - Windows: `py -m venv venv` then `venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. Install packages: `pip install -r requirements.txt`
5. Start: `python app.py`
6. Open `http://127.0.0.1:5000`

## First login
- Username: `admin`
- Password: `admin123`

Change the default password in **Settings** immediately. Set a strong `SECRET_KEY` environment variable before deployment. This starter is intended for local demonstration; production deployment should use HTTPS, CSRF protection, database backups, rate limiting and a production WSGI server.

## Modules
Dashboard, students (CRUD, search, filters, photo upload, profile), teachers, classes, attendance (Present/Absent/Late), examination results and grade calculation, fee ledger, class reports, password settings, CSV and JSON downloads.

The SQLite database is created automatically at `data/school.db`. The initial class list is only setup data; student records are not seeded. Use the forms to add your own students.

## Notes
- Student ID is unique and validated by SQLite.
- Student photo uploads accept PNG/JPG/JPEG/WEBP up to 5 MB.
- Attendance is unique per student per date; marking again updates that day's status.
- Fee entries are payment transactions. The balance uses the latest entered total fee and the sum of payments.
