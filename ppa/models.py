from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Admin(db.Model):
    
    __tablename__= "Admin"
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))

class Student(db.Model):
    
    __tablename__="student"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
    phone = db.Column(db.String(20))
    year = db.Column(db.String(10))
    branch = db.Column(db.String(50))
    cgpa = db.Column(db.Float)
    resume = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)

    # relationship
    applications = db.relationship('Application',backref='student',lazy=True,cascade="all, delete-orphan")

class Company(db.Model):
    
    __tablename__="company"

    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    hr_contact = db.Column(db.Integer)
    website = db.Column(db.String(100))
    password = db.Column(db.String(200))
    approved = db.Column(db.Boolean, default=False)

    # relationship
    drives = db.relationship('PlacementDrive',backref='company',lazy=True,cascade="all, delete-orphan") 

class PlacementDrive(db.Model):
    
    __tablename__="placement_drive"

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('company.id'))
    job_title = db.Column(db.String(100))
    description = db.Column(db.Text)
    eligibility = db.Column(db.String(200))
    deadline = db.Column(db.String(50))
    status = db.Column(db.String(50), default="Pending")

    # relationship
    applications = db.relationship('Application',backref='drive',lazy=True,cascade="all, delete-orphan")

class Application(db.Model):
    
    __tablename__="Application"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
    drive_id = db.Column(db.Integer, db.ForeignKey('placement_drive.id'))
    status = db.Column(db.String(50), default="Applied")