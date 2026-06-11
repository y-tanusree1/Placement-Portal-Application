from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models import (db, Admin, Student, Company, PlacementDrive, Application)
import os

app = Flask(__name__)

app.config['SECRET_KEY'] = 'secret123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config["UPLOAD_FOLDER"] = "static/uploads"

db.init_app(app)

# creating upload folder if not exists (for storing resumes)

if not os.path.exists(app.config["UPLOAD_FOLDER"]):
    os.makedirs(app.config["UPLOAD_FOLDER"])

# for database initialization 

with app.app_context():
    db.create_all()
    if not Admin.query.first():
        admin = Admin(
            email="admin@ppa.in",
            password=generate_password_hash("admin123")
        )
        db.session.add(admin)
        db.session.commit()

# For home page

@app.route("/")
def home():
    return render_template("home.html")

# For student registration

@app.route("/student/register", methods=["GET","POST"])
def student_register():
    if request.method == "POST":
        file = request.files["resume"]
        filename = ""
        if file and file.filename != "":
            if not file.filename.lower().endswith(".pdf"):
                flash('Only .pdf resumes are allowed',"danger")
                return redirect("/student/register")
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
            file.save(filepath)
            filename = file.filename
        cgpa = request.form["cgpa"]
        if cgpa == "" or cgpa == None:
            cgpa = None
        else:
            cgpa = float(cgpa)
            if cgpa<0 or cgpa>10:
                flash('CGPA range 0-10','danger')
        student = Student(
            name=request.form["name"],
            email=request.form["email"],
            password=generate_password_hash(request.form["password"]),
            phone=request.form["phone"],
            year=request.form["year"],
            branch=request.form["branch"],
            cgpa=cgpa,
            resume=filename
        )
        db.session.add(student)
        db.session.commit()
        flash("student registration done! login","success")
        return redirect("/login")
    return render_template("register_student.html")

# for company registration

@app.route("/company/register", methods=["GET","POST"])
def company_register():
    if request.method == "POST":
        company = Company(
        company_name=request.form["company_name"],
        email=request.form["email"],
        hr_contact=request.form["hr_contact"],
        website=request.form["website"],
        password=generate_password_hash(request.form["password"]),
        approved=False
        )
        db.session.add(company)
        db.session.commit()
        flash("company registered wait for admin approval","success")
        return redirect("/login")
    return render_template("register_company.html")

# For login 

@app.route("/login", methods=["GET","POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]
        if role == "student":
            user = Student.query.filter_by(email=email).first()
            if user and check_password_hash(user.password, password):
                session["student_id"] = user.id
                flash("login successful","success")
                return redirect("/student/dashboard")
            else:
                error = "Invalid student credentials"
        elif role == "company":
            user = Company.query.filter_by(email=email).first()
            if user and check_password_hash(user.password, password) and user.approved:
                session["company_id"] = user.id
                flash("login successful","success")
                return redirect("/company/dashboard")
            else:
                error = "Invalid company credentials or account not approved"
        elif role == "admin":
            admin = Admin.query.filter_by(email=email).first()
            if admin and check_password_hash(admin.password, password):
                session["admin"] = True
                flash("login successful","success")
                return redirect("/admin/dashboard")
            else:
                error = "Invalid admin credentials"
    return render_template("login.html", error=error)

# For logout

@app.route("/logout")
def logout():
    flash("logout successful","success")
    session.clear()
    return redirect("/login")

# For admin dashboard

@app.route("/admin/dashboard")
def admin_dashboard():

    if "admin" not in session:
        return redirect("/login")

    students = Student.query.count()
    companies = Company.query.count()
    drives = PlacementDrive.query.count()
    applications = Application.query.count()
    pending_companies = Company.query.filter_by(approved=False).all()
    pending_drives_db = PlacementDrive.query.filter_by(status="Pending").all()
    pending_drives = []
    for drive in pending_drives_db:
        company = Company.query.get(drive.company_id)
        pending_drives.append({
        "id": drive.id,
        "job_title": drive.job_title,
        "company_name": company.company_name
        })
    return render_template(
    "admin_dashboard.html",
    students=students,
    companies=companies,
    drives=drives,
    applications=applications,
    pending_companies=pending_companies,
    pending_drives=pending_drives
    )

# For admin to view all students, companies, drives, applications

@app.route("/admin/students", methods=["GET","POST"])
def admin_students():
    if "admin" not in session:
        return redirect("/login") 
    students = []
    if request.method == "POST":
        keyword = request.form["keyword"]
        students = Student.query.filter(
            Student.name.contains(keyword) |
            Student.email.contains(keyword)
        ).all()
    else:
        students = Student.query.all()

    return render_template("admin_students.html", students=students)

@app.route("/admin/companies", methods=["GET","POST"])
def admin_companies():
    if "admin" not in session:
        return redirect("/login")
    keyword = request.form.get("keyword")
    if keyword:
        companies = Company.query.filter(
            Company.company_name.contains(keyword) |
            Company.email.contains(keyword)
        ).all()
    else:
        companies = Company.query.all()
    return render_template("admin_companies.html", companies=companies) 

@app.route("/admin/drives", methods=["GET","POST"])
def admin_drives():

    if "admin" not in session:
        return redirect("/login")
    keyword = request.form.get("keyword")
    if keyword:
        drives = PlacementDrive.query.filter(
            PlacementDrive.job_title.contains(keyword)
        ).all()
    else:
        drives = PlacementDrive.query.all()
    drive_data = []
    for drive in drives:
        company = Company.query.get(drive.company_id)
        drive_data.append({
            "id": drive.id,
            "job_title": drive.job_title,
            "company_name": company.company_name,
            "eligibility": drive.eligibility,
            "status": drive.status
        })
    return render_template("admin_drives.html", drives=drive_data)

@app.route("/admin/applications", methods=["GET","POST"])
def admin_applications():
    if "admin" not in session:
        return redirect("/login")
    keyword = request.form.get("keyword")
    apps = Application.query.all()
    data = []
    for app_obj in apps:
        student = Student.query.get(app_obj.student_id)
        drive = PlacementDrive.query.get(app_obj.drive_id)
        company = Company.query.get(drive.company_id)
        if keyword:
            if keyword.lower() not in student.name.lower() and keyword.lower() not in company.company_name.lower():
                continue
        data.append({
            "id": app_obj.id,
            "student_name": student.name,
            "company_name": company.company_name,
            "job_title": drive.job_title,
            "status": app_obj.status
        })
    return render_template("admin_applications.html", applications=data)

# For deactivating the students

@app.route("/admin/deactivate_student/<int:id>")
def deactivate_student(id):
    if "admin" not in session:
        return redirect("/login")
    student = Student.query.get(id)
    student.is_active = False
    db.session.commit()
    return redirect("/admin/students")

# For approving company

@app.route("/approve_company/<int:id>")
def approve_company(id):
    if "admin" not in session:
        return redirect("/login")
    company = Company.query.get(id)
    company.approved = True
    db.session.commit()
    return redirect("/admin/dashboard")

# for rejecting company

@app.route("/reject_company/<int:id>")
def reject_company(id):

    if "admin" not in session:
        return redirect("/login")
    company = Company.query.get(id)
    db.session.delete(company)
    db.session.commit()
    return redirect("/admin/dashboard")

# for approving drives

@app.route("/approve_drive/<int:id>")
def approve_drive(id):
    if "admin" not in session:
        return redirect("/login")
    drive = PlacementDrive.query.get(id)
    drive.status = "Approved"
    db.session.commit()
    return redirect("/admin/dashboard")

# For rejecting drives

@app.route("/reject_drive/<int:id>")
def reject_drive(id):
    if "admin" not in session:
        return redirect("/login")
    drive = PlacementDrive.query.get(id)
    db.session.delete(drive)
    db.session.commit()
    return redirect("/admin/dashboard")

# For company dashboard

@app.route("/company/dashboard")
def company_dashboard():
    if "company_id" not in session:
        return redirect("/login")
    company = Company.query.get(session["company_id"])
    drives = PlacementDrive.query.filter_by(company_id=session["company_id"]).all()
    drive_data = []
    for drive in drives:
        count = Application.query.filter_by(drive_id=drive.id).count()
        drive_data.append({
            "id": drive.id,
            "job_title": drive.job_title,
            "deadline": drive.deadline,
            "status": drive.status,
            "applicants": count
        })
    return render_template(
    "company_dashboard.html",
    drives=drive_data,
    company=company
    )

# For creating drive

@app.route("/create_drive", methods=["GET","POST"])
def create_drive():

    if "company_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        deadline = request.form["deadline"]
        today = datetime.today().strftime('%Y-%m-%d')
        if deadline <= today:
            flash("Deadline must be a future date", "danger")
            return redirect("/create_drive")
        drive = PlacementDrive(
            company_id=session["company_id"],
            job_title=request.form["title"],
            description=request.form["description"],
            eligibility=request.form["eligibility"],
            deadline=deadline,
            status="Pending"
        )
        db.session.add(drive)
        db.session.commit()
        flash("Placement drive created successfully", "success")
        return redirect("/company/dashboard")
    today = datetime.today().strftime('%Y-%m-%d')
    return render_template("create_drive.html", today=today)

# For viewing the list of applications for a drive

@app.route("/view_applications/<int:drive_id>")
def view_applications(drive_id):
    if "company_id" not in session:
        return redirect("/login")
    applications = Application.query.filter_by(drive_id=drive_id).all()
    data = []
    for app_obj in applications:
        student = Student.query.get(app_obj.student_id)
        drive = PlacementDrive.query.get(app_obj.drive_id)
        if not drive:
            continue
        company = Company.query.get(drive.company_id)
        if not student or not company:
            continue
        data.append({
            "app_id": app_obj.id,
            "student_name": student.name,
            "company_name": company.company_name,
            "job_title": drive.job_title,
            "status": app_obj.status,
            "resume": student.resume
        })
    return render_template("view_applications.html", applications=data)

# For editing a drive

@app.route("/edit_drive/<int:id>", methods=["GET","POST"])
def edit_drive(id):
    if "company_id" not in session:
        return redirect("/login")
    drive = PlacementDrive.query.get(id)
    if request.method == "POST":
        drive.job_title = request.form["title"]
        drive.description = request.form["description"]
        drive.eligibility = request.form["eligibility"]
        drive.deadline = request.form["deadline"]
        db.session.commit()
        return redirect("/company/dashboard")
    return render_template("edit_drive.html", drive=drive)

# for closing drive

@app.route("/close_drive/<int:id>")
def close_drive(id):
    if "company_id" not in session:
        return redirect("/login")
    drive = PlacementDrive.query.get(id)
    drive.status = "Closed"
    db.session.commit()
    return redirect("/company/dashboard")

# for deleting a drive

@app.route("/delete_drive/<int:id>")
def delete_drive(id):
    if "company_id" not in session:
        return redirect("/login")
    drive = PlacementDrive.query.get(id)
    db.session.delete(drive)
    db.session.commit()
    return redirect("/company/dashboard")

# For updating the application status

@app.route("/update_status/<int:id>/<status>")
def update_status(id, status):
    if "company_id" not in session:
        return redirect("/login")
    application = Application.query.get(id)
    application.status = status
    db.session.commit()
    return redirect(f"/view_applications/{application.drive_id}")

# for student applying a drive

@app.route("/apply/<int:drive_id>")
def apply(drive_id):
    if "student_id" not in session:
        return redirect("/login")
    student = Student.query.get(session["student_id"])
    student_id = session["student_id"]
    existing = Application.query.filter_by(
        student_id=student_id,
        drive_id=drive_id
    ).first()
    if existing:
        return redirect("/student/dashboard")
    drive = PlacementDrive.query.get(drive_id)
    if drive.status != "Approved":
        return redirect("/student/dashboard")
    application = Application(
        student_id=student_id,
        drive_id=drive_id
    )
    db.session.add(application)
    db.session.commit()
    return redirect("/student/dashboard")

# For student dashboard

@app.route("/student/dashboard")
def student_dashboard():
    if "student_id" not in session:
        return redirect("/login")
    student_id = session["student_id"]
    drives_db = PlacementDrive.query.filter_by(status="Approved").all()
    applications_db = Application.query.filter_by(student_id=student_id).all()
    applied_drive_ids = [app.drive_id for app in applications_db]
    drives = []
    for drive in drives_db:
        company = Company.query.get(drive.company_id)
        if not company:
            continue
        drives.append({
            "id": drive.id,
            "job_title": drive.job_title,
            "company_name": company.company_name,
            "eligibility": drive.eligibility,
            "deadline": drive.deadline
        })
    applications = []
    for app in applications_db:
        drive = PlacementDrive.query.get(app.drive_id)
        if not drive:
            continue
        company = Company.query.get(drive.company_id)
        if not company:
            continue
        applications.append({
            "job_title": drive.job_title,
            "company_name": company.company_name,
            "status": app.status
        })

    return render_template(
    "student_dashboard.html",
    drives=drives,
    applications=applications,
    applied_drive_ids=applied_drive_ids,
    current_student=Student.query.get(student_id)
    )

# For student to update his/her profile 

@app.route("/student/profile", methods=["GET","POST"])
def student_profile():
    if "student_id" not in session:
        return redirect("/login")
    student = Student.query.get(session["student_id"])
    if request.method == "POST":
        student.name = request.form["name"]
        student.email = request.form["email"]
        new_password = request.form["password"]
        if new_password:
            student.password = generate_password_hash(new_password)
        student.phone = request.form["phone"]
        student.year = request.form["year"]
        student.branch = request.form["branch"]
        cgpa = request.form["cgpa"]
        file = request.files["resume"]
        if file and file.filename != "":
            if not file.filename.lower().endswith(".pdf"):
                flash('Only .pdf resumes are allowed',"danger")
                return redirect("/student/profile")
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
            file.save(filepath)
            student.resume = file.filename
        if cgpa == "" or cgpa=="None":
            student.cgpa = None
        else:
            student.cgpa = float(cgpa)
            if student.cgpa<0 or student.cgpa>10:
                flash("CGPA range 0-10","danger")
        db.session.commit()
        return redirect("/student/dashboard")
    return render_template("student_profile.html", student=student)

# for running app

if __name__ == "__main__":
    app.run(debug=True)