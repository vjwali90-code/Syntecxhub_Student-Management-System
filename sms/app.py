import os, csv, json, sqlite3, io
from datetime import date, datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "data", "school.db")
UPLOAD_DIR = os.path.join(BASE, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR
ALLOWED = {"png", "jpg", "jpeg", "webp"}

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS classes(id INTEGER PRIMARY KEY, name TEXT NOT NULL, section TEXT NOT NULL, academic_year TEXT, teacher_id INTEGER);
        CREATE TABLE IF NOT EXISTS students(
          id INTEGER PRIMARY KEY, student_id TEXT UNIQUE NOT NULL, name TEXT NOT NULL, photo TEXT, dob TEXT, gender TEXT,
          email TEXT, phone TEXT, guardian TEXT, guardian_phone TEXT, address TEXT, department TEXT, course TEXT,
          class_id INTEGER, admission_date TEXT, status TEXT DEFAULT 'Active',
          FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE SET NULL);
        CREATE TABLE IF NOT EXISTS teachers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT, phone TEXT, subject TEXT, qualification TEXT);
        CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, class_id INTEGER, date TEXT NOT NULL, status TEXT NOT NULL,
          UNIQUE(student_id,date), FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, exam TEXT NOT NULL, subject TEXT NOT NULL, marks REAL NOT NULL, max_marks REAL NOT NULL, exam_date TEXT,
          FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE);
        CREATE TABLE IF NOT EXISTS fees(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, total REAL NOT NULL, amount REAL NOT NULL, payment_date TEXT NOT NULL, method TEXT, reference TEXT,
          FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE);
        """)
        if not con.execute("SELECT id FROM admins LIMIT 1").fetchone():
            con.execute("INSERT INTO admins(username,password_hash) VALUES(?,?)", ("admin", generate_password_hash("admin123")))
        if not con.execute("SELECT id FROM classes LIMIT 1").fetchone():
            con.executemany("INSERT INTO classes(name,section,academic_year) VALUES(?,?,?)",
                            [("Computer Science","A","2026-27"),("Commerce","B","2026-27"),("Science","A","2026-27")])

# OOP domain classes
class Student:
    def __init__(self, student_id, name, **kwargs):
        self.student_id, self.name, self.details = student_id, name, kwargs
    def validate(self):
        if not self.student_id.strip() or not self.name.strip():
            raise ValueError("Student ID and name are required.")

class Teacher:
    def __init__(self, name, subject, email="", phone=""):
        self.name, self.subject, self.email, self.phone = name, subject, email, phone

class StudentManager:
    def all(self, search="", class_id="", department=""):
        with db() as con:
            sql = """SELECT s.*, c.name class_name,c.section FROM students s LEFT JOIN classes c ON c.id=s.class_id WHERE 1=1"""
            args=[]
            if search: sql += " AND (s.name LIKE ? OR s.student_id LIKE ?)"; args += [f"%{search}%",f"%{search}%"]
            if class_id: sql += " AND s.class_id=?"; args.append(class_id)
            if department: sql += " AND s.department=?"; args.append(department)
            return con.execute(sql+" ORDER BY s.name",args).fetchall()
    def save(self, data, sid=None):
        student=Student(data["student_id"],data["name"]); student.validate()
        with db() as con:
            vals=[data.get(k) or None for k in ["student_id","name","photo","dob","gender","email","phone","guardian","guardian_phone","address","department","course","class_id","admission_date"]]
            if sid:
                con.execute("""UPDATE students SET student_id=?,name=?,photo=COALESCE(?,photo),dob=?,gender=?,email=?,phone=?,guardian=?,guardian_phone=?,address=?,department=?,course=?,class_id=?,admission_date=? WHERE id=?""", vals+[sid])
            else:
                con.execute("""INSERT INTO students(student_id,name,photo,dob,gender,email,phone,guardian,guardian_phone,address,department,course,class_id,admission_date) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", vals)
    def delete(self, sid):
        with db() as con: con.execute("DELETE FROM students WHERE id=?", (sid,))

class ClassManager:
    def all(self):
        with db() as con: return con.execute("SELECT c.*,t.name teacher_name,(SELECT COUNT(*) FROM students s WHERE s.class_id=c.id) student_count FROM classes c LEFT JOIN teachers t ON t.id=c.teacher_id ORDER BY c.name").fetchall()

class AttendanceManager:
    def mark(self, student_id, class_id, day, status):
        with db() as con:
            con.execute("""INSERT INTO attendance(student_id,class_id,date,status) VALUES(?,?,?,?)
            ON CONFLICT(student_id,date) DO UPDATE SET class_id=excluded.class_id,status=excluded.status""",(student_id,class_id,day,status))

class ResultManager:
    def grade(self, pct):
        return "A+" if pct>=90 else "A" if pct>=80 else "B" if pct>=70 else "C" if pct>=60 else "D" if pct>=40 else "F"

class FeeManager:
    def balance(self, student_id):
        with db() as con:
            row=con.execute("SELECT COALESCE(MAX(total),0) total,COALESCE(SUM(amount),0) paid FROM fees WHERE student_id=?",(student_id,)).fetchone()
            return row["total"], row["paid"], max(0,row["total"]-row["paid"])

def login_required(fn):
    @wraps(fn)
    def wrapped(*a,**kw):
        if not session.get("admin_id"): return redirect(url_for("login"))
        return fn(*a,**kw)
    return wrapped

@app.route("/")
def home(): return redirect(url_for("dashboard") if session.get("admin_id") else url_for("login"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        with db() as con: admin=con.execute("SELECT * FROM admins WHERE username=?",(request.form.get("username",""),)).fetchone()
        if admin and check_password_hash(admin["password_hash"],request.form.get("password","")):
            session["admin_id"]=admin["id"]; session["username"]=admin["username"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.","danger")
    return render_template("login.html")

@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    today=date.today().isoformat()
    with db() as con:
        total=con.execute("SELECT COUNT(*) n FROM students").fetchone()["n"]
        active=con.execute("SELECT COUNT(*) n FROM students WHERE status='Active'").fetchone()["n"]
        teachers=con.execute("SELECT COUNT(*) n FROM teachers").fetchone()["n"]
        classes=con.execute("SELECT COUNT(*) n FROM classes").fetchone()["n"]
        perf=con.execute("SELECT AVG(marks*100.0/NULLIF(max_marks,0)) n FROM results").fetchone()["n"] or 0
        att=con.execute("SELECT COUNT(*) n, SUM(status='Present') p FROM attendance WHERE date=?",(today,)).fetchone()
        attendance=round((att["p"] or 0)*100/att["n"],1) if att["n"] else 0
        recent=con.execute("SELECT s.name,s.student_id,c.name class_name FROM students s LEFT JOIN classes c ON c.id=s.class_id ORDER BY s.id DESC LIMIT 5").fetchall()
        chart=con.execute("SELECT status,COUNT(*) n FROM attendance WHERE date>=date('now','-6 day') GROUP BY status").fetchall()
        fee=con.execute("SELECT COALESCE(SUM(amount),0) n FROM fees").fetchone()["n"]
    return render_template("dashboard.html", total=total,active=active,teachers=teachers,classes=classes,perf=round(perf,1),attendance=attendance,recent=recent,chart=chart,fee=fee)

@app.route("/students")
@login_required
def students():
    rows=StudentManager().all(request.args.get("q",""),request.args.get("class_id",""),request.args.get("department",""))
    with db() as con: cls=con.execute("SELECT * FROM classes ORDER BY name").fetchall()
    return render_template("students.html", students=rows, classes=cls, q=request.args.get("q",""))

@app.route("/students/add", methods=["GET","POST"])
@app.route("/students/<int:sid>/edit", methods=["GET","POST"])
@login_required
def student_form(sid=None):
    with db() as con:
        current=con.execute("SELECT * FROM students WHERE id=?",(sid,)).fetchone() if sid else None
        classes=con.execute("SELECT * FROM classes ORDER BY name").fetchall()
    if sid and not current: flash("Student not found.","danger"); return redirect(url_for("students"))
    if request.method=="POST":
        data=request.form.to_dict()
        upload=request.files.get("photo")
        if upload and upload.filename:
            ext=upload.filename.rsplit(".",1)[-1].lower()
            if ext not in ALLOWED: flash("Upload a JPG, PNG or WEBP image.","danger"); return render_template("student_form.html",student=current,classes=classes)
            name=f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{secure_filename(upload.filename)}"
            upload.save(os.path.join(UPLOAD_DIR,name)); data["photo"]=name
        else: data["photo"]=None
        try:
            StudentManager().save(data,sid)
            flash("Student record saved successfully.","success"); return redirect(url_for("students"))
        except sqlite3.IntegrityError: flash("Student ID already exists. Use a unique ID.","danger")
        except ValueError as e: flash(str(e),"danger")
    return render_template("student_form.html",student=current,classes=classes)

@app.route("/students/<int:sid>")
@login_required
def student_detail(sid):
    with db() as con:
        s=con.execute("SELECT s.*,c.name class_name,c.section FROM students s LEFT JOIN classes c ON c.id=s.class_id WHERE s.id=?",(sid,)).fetchone()
        if not s: return redirect(url_for("students"))
        attendance=con.execute("SELECT COUNT(*) n,SUM(status='Present') p FROM attendance WHERE student_id=?",(sid,)).fetchone()
        results=con.execute("SELECT * FROM results WHERE student_id=? ORDER BY id DESC",(sid,)).fetchall()
        payments=con.execute("SELECT * FROM fees WHERE student_id=? ORDER BY id DESC",(sid,)).fetchall()
    total,paid,pending=FeeManager().balance(sid)
    pct=round((attendance["p"] or 0)*100/attendance["n"],1) if attendance["n"] else 0
    return render_template("student_detail.html",s=s,results=results,payments=payments,paid=paid,pending=pending,attendance=pct)

@app.route("/students/<int:sid>/delete",methods=["POST"])
@login_required
def student_delete(sid):
    StudentManager().delete(sid); flash("Student deleted.","success"); return redirect(url_for("students"))

@app.route("/teachers",methods=["GET","POST"])
@login_required
def teachers():
    with db() as con:
        if request.method=="POST":
            con.execute("INSERT INTO teachers(name,email,phone,subject,qualification) VALUES(?,?,?,?,?)",(request.form["name"],request.form.get("email"),request.form.get("phone"),request.form.get("subject"),request.form.get("qualification")))
            flash("Teacher added.","success"); return redirect(url_for("teachers"))
        rows=con.execute("SELECT * FROM teachers ORDER BY name").fetchall()
    return render_template("teachers.html",teachers=rows)

@app.route("/teachers/<int:tid>/delete",methods=["POST"])
@login_required
def teacher_delete(tid):
    with db() as con: con.execute("DELETE FROM teachers WHERE id=?",(tid,))
    flash("Teacher deleted.","success"); return redirect(url_for("teachers"))

@app.route("/classes",methods=["GET","POST"])
@login_required
def classes():
    with db() as con:
        if request.method=="POST":
            con.execute("INSERT INTO classes(name,section,academic_year,teacher_id) VALUES(?,?,?,?)",(request.form["name"],request.form["section"],request.form.get("academic_year"),request.form.get("teacher_id") or None))
            flash("Class created.","success"); return redirect(url_for("classes"))
        teachers=con.execute("SELECT * FROM teachers ORDER BY name").fetchall()
    return render_template("classes.html",classes=ClassManager().all(),teachers=teachers)

@app.route("/attendance",methods=["GET","POST"])
@login_required
def attendance():
    day=request.values.get("day",date.today().isoformat()); class_id=request.values.get("class_id","")
    with db() as con:
        cls=con.execute("SELECT * FROM classes ORDER BY name").fetchall()
        if request.method=="POST":
            for sid,status in request.form.items():
                if sid.isdigit() and status in ("Present","Absent","Late"):
                    AttendanceManager().mark(int(sid),class_id,day,status)
            flash("Attendance saved.","success"); return redirect(url_for("attendance",day=day,class_id=class_id))
        roster=con.execute("""SELECT s.id,s.student_id,s.name,COALESCE(a.status,'') status FROM students s
          LEFT JOIN attendance a ON a.student_id=s.id AND a.date=? WHERE s.class_id=? ORDER BY s.name""",(day,class_id or -1)).fetchall() if class_id else []
        summary=con.execute("SELECT status,COUNT(*) n FROM attendance WHERE date=? GROUP BY status",(day,)).fetchall()
    return render_template("attendance.html",classes=cls,roster=roster,day=day,class_id=class_id,summary=summary)

@app.route("/results",methods=["GET","POST"])
@login_required
def results():
    with db() as con:
        if request.method=="POST":
            marks=float(request.form["marks"]); maximum=float(request.form["max_marks"])
            if maximum<=0 or marks<0 or marks>maximum: flash("Marks must be between zero and maximum marks.","danger")
            else:
                con.execute("INSERT INTO results(student_id,exam,subject,marks,max_marks,exam_date) VALUES(?,?,?,?,?,?)",(request.form["student_id"],request.form["exam"],request.form["subject"],marks,maximum,request.form.get("exam_date")))
                flash("Result saved.","success"); return redirect(url_for("results"))
        students=con.execute("SELECT id,name,student_id FROM students ORDER BY name").fetchall()
        rows=con.execute("SELECT r.*,s.name student_name,s.student_id FROM results r JOIN students s ON s.id=r.student_id ORDER BY r.id DESC").fetchall()
    return render_template("results.html",students=students,results=rows,grader=ResultManager())

@app.route("/fees",methods=["GET","POST"])
@login_required
def fees():
    with db() as con:
        if request.method=="POST":
            amount=float(request.form["amount"]); total=float(request.form["total"])
            if amount<=0 or total<=0: flash("Fee amounts must be greater than zero.","danger")
            else:
                con.execute("INSERT INTO fees(student_id,total,amount,payment_date,method,reference) VALUES(?,?,?,?,?,?)",(request.form["student_id"],total,amount,request.form["payment_date"],request.form.get("method"),request.form.get("reference")))
                flash("Payment recorded.","success"); return redirect(url_for("fees"))
        students=con.execute("SELECT id,name,student_id FROM students ORDER BY name").fetchall()
        rows=con.execute("SELECT f.*,s.name student_name,s.student_id FROM fees f JOIN students s ON s.id=f.student_id ORDER BY f.id DESC").fetchall()
    return render_template("fees.html",students=students,fees=rows)

@app.route("/reports")
@login_required
def reports():
    with db() as con:
        counts=con.execute("SELECT c.name,c.section,COUNT(s.id) n FROM classes c LEFT JOIN students s ON s.class_id=c.id GROUP BY c.id").fetchall()
    return render_template("reports.html",counts=counts)

@app.route("/export/<kind>/<fmt>")
@login_required
def export_data(kind,fmt):
    tables={"students":("SELECT * FROM students","students"),"attendance":("SELECT * FROM attendance","attendance"),"results":("SELECT * FROM results","results"),"fees":("SELECT * FROM fees","fees"),"teachers":("SELECT * FROM teachers","teachers")}
    if kind not in tables or fmt not in ("csv","json"): return "Not found",404
    with db() as con:
        rows=[dict(r) for r in con.execute(tables[kind][0]).fetchall()]
    if fmt=="json":
        data=json.dumps(rows,indent=2).encode()
        return send_file(io.BytesIO(data),mimetype="application/json",as_attachment=True,download_name=f"{kind}.json")
    out=io.StringIO()
    if rows:
        writer=csv.DictWriter(out,fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    return send_file(io.BytesIO(out.getvalue().encode()),mimetype="text/csv",as_attachment=True,download_name=f"{kind}.csv")

@app.route("/settings",methods=["GET","POST"])
@login_required
def settings():
    if request.method=="POST":
        with db() as con:
            row=con.execute("SELECT * FROM admins WHERE id=?",(session["admin_id"],)).fetchone()
            if not check_password_hash(row["password_hash"],request.form["current_password"]): flash("Current password is incorrect.","danger")
            elif len(request.form["new_password"])<8: flash("New password must contain at least 8 characters.","danger")
            else:
                con.execute("UPDATE admins SET password_hash=? WHERE id=?",(generate_password_hash(request.form["new_password"]),session["admin_id"]))
                flash("Password updated.","success")
    return render_template("settings.html")

@app.route("/api/stats")
@login_required
def api_stats():
    with db() as con:
        return jsonify({"students":con.execute("SELECT COUNT(*) n FROM students").fetchone()["n"],
                        "attendance":con.execute("SELECT status,COUNT(*) n FROM attendance WHERE date=? GROUP BY status",(date.today().isoformat(),)).fetchall() and
                        {r["status"]:r["n"] for r in con.execute("SELECT status,COUNT(*) n FROM attendance WHERE date=? GROUP BY status",(date.today().isoformat(),)).fetchall()}})

@app.context_processor
def inject_globals():
    return {"now": date.today().strftime("%d %b %Y"), "year": date.today().year}

# Ensure schema exists when imported by WSGI or started with flask.
init_db()


if __name__=="__main__":
    init_db()
    app.run(debug=True)
