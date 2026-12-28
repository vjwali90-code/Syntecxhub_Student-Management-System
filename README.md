# 🎓 Student Management System
A responsive and user-friendly **Student Management System** developed using Python Flask and SQLite. This application helps educational institutions manage student records, teachers, classes, attendance, examination results, and fee payments through a centralized admin dashboard.

## 🚀 Features
- **Admin Login:** Secure login and session-based authentication.
- **Dashboard:** Overview of students, teachers, classes, attendance, and fee collection.
- **Student Management:** Add, edit, delete, search, and view student profiles.
- **Student Photo Upload:** Upload and manage student profile photos.
- **Teacher Management:** Maintain teacher details and subject information.
- **Class Management:** Organize students into different classes and sections.
- **Attendance Management:** Track Present, Absent, and Late attendance.
- **Examination Results:** Record marks and automatically calculate grades.
- **Fee Management:** Track student fee payments and outstanding balances.
- **Reports:** Generate class and student-related reports.
- **Data Export:** Download records in CSV and JSON formats.
- **Settings:** Manage admin password settings.

## 🛠️ Technologies Used
| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| SQLite | Database |
| HTML5 | Web page structure |
| CSS3 | Styling and design |
| JavaScript | Frontend interactions |
| Bootstrap | Responsive interface |

## 📂 Project Structure

```text
Student_Management_System/
│
├── app.py
├── requirements.txt
├── README.md
│
├── data/
│   └── sample_students.csv
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── students.html
│   ├── student_form.html
│   ├── student_detail.html
│   ├── teachers.html
│   ├── classes.html
│   ├── attendance.html
│   ├── results.html
│   ├── fees.html
│   ├── reports.html
│   └── settings.html
│
└── static/
    ├── css/
    │   └── style.css
    ├── js/
    │   └── app.js
    └── uploads/
```

## ⚙️ Installation and Setup

**Step 1: Clone the Repository**

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

**Step 2: Open the Project Folder**

```bash
cd Student_Management_System
```

**Step 3: Create a Virtual Environment**

```bash
python -m venv venv
```

**Step 4: Activate the Virtual Environment**

Windows:

```bash
venv\Scripts\activate
```

**Step 5: Install Dependencies**

```bash
pip install -r requirements.txt
```

**Step 6: Run the Application**

```bash
python app.py
```

**Step 7: Open in Browser**

```text
http://127.0.0.1:5000
```

## 🔐 Default Admin Login

| Field | Details |
|---|---|
| Username | admin |
| Password | admin123 |

**Note:** Change the default password immediately after your first login. Configure a strong secret key before deployment.

## 🗄️ Database

- Database: SQLite
- Database file: `data/school.db`
- Database is created automatically when the application starts.
- Student, teacher, attendance, results, and fee records are stored in the database.

## 🎯 Project Objective

The main objective of this project is to simplify educational administration by providing a centralized digital platform for managing student information, attendance, academic performance, and fee transactions.

## 🔮 Future Enhancements

- Parent and student login portals.
- SMS and email notifications.
- Online fee payment integration.
- Advanced academic analytics.
- Automated timetable generation.
- Cloud database integration.

## 👨‍💻 Developer

**vinayashree j wali **
Computer Science and Design Student

---

⭐ If you find this project useful, don't forget to give this repository a star on GitHub!

**Thank you for visiting my project!**
