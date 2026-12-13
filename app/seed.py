"""Idempotent demo data seeding."""
from sqlalchemy.orm import Session
from .models import User, Student, Course, Attendance, Assessment
from .auth import hash_password

def seed(db: Session):
    for email,name,role,pw in [("admin@demo.com","Demo Admin","admin","Admin@123"),("faculty@demo.com","Demo Faculty","faculty","Faculty@123"),("student@demo.com","Demo Student","student","Student@123")]:
        u=db.query(User).filter_by(email=email).first()
        if not u:
            u=User(email=email,name=name,role=role,hashed_password=hash_password(pw)); db.add(u); db.flush()
        if role=="student" and not db.query(Student).filter_by(user_id=u.id).first():
            student=Student(user_id=u.id,roll_no="NIT2026001",name=name,department="Computer Science",semester=4,email=email,skills="Python, SQL, React",interests="AI, product design",career_goal="Full-Stack Developer")
            db.add(student); db.flush()
        if role=="student":
            student=db.query(Student).filter_by(user_id=u.id).first()
            if student and not db.query(Attendance).filter_by(student_id=student.id).first(): db.add(Attendance(student_id=student.id,percentage=86))
            if student and not db.query(Assessment).filter_by(student_id=student.id).first(): db.add(Assessment(student_id=student.id,marks=78))
    if not db.query(Course).first():
        courses=[Course(code="CS201",title="Data Structures",department="Computer Science"),Course(code="CS202",title="Database Systems",department="Computer Science"),Course(code="DS210",title="Applied Statistics",department="Data Science")]; db.add_all(courses); db.flush()
        for i in range(18):
            s=Student(roll_no=f"NIT2026{i+2:03}",name=f"Student {i+2}",department=["Computer Science","Data Science","Business"][i%3],semester=2+i%6,email=f"student{i+2}@demo.com",phone="+91 90000 00000",skills="Python, SQL",interests="Technology")
            db.add(s); db.flush(); db.add(Attendance(student_id=s.id,percentage=55+(i*7)%45)); db.add(Assessment(student_id=s.id,marks=45+(i*9)%55))
    db.commit()
