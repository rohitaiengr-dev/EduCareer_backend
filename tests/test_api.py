"""Smoke tests covering module routes in an isolated in-memory app database."""
import os
import logging
import smtplib
os.environ["DATABASE_URL"]="sqlite://"
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
import app.routers.api as api_routes

def test_public_admissions_and_health():
    with TestClient(app) as client:
        assert client.get("/").status_code==200
        assert client.get("/openapi.json").status_code==200
        response=client.post("/api/admissions/chat",json={"message":"What are the fees?"})
        assert response.status_code==200 and response.json()["sources"]

def test_student_registration():
    with TestClient(app) as client:
        response=client.post("/api/auth/register",json={"name":"New Learner","email":"newlearner@example.com","password":"Learner@123"})
        assert response.status_code==200
        assert response.json()["user"]["role"]=="student"

def test_password_reset(monkeypatch):
    sent={}
    monkeypatch.setattr(settings,"smtp_host","mail.example.test")
    monkeypatch.setattr(settings,"smtp_from_email","noreply@example.test")
    monkeypatch.setattr(settings,"smtp_username","noreply@example.test")
    monkeypatch.setattr(settings,"smtp_password","test-app-password")
    monkeypatch.setattr(api_routes,"send_password_otp",lambda recipient,otp:sent.update({"recipient":recipient,"otp":otp}))
    with TestClient(app) as client:
        response=client.post("/api/auth/password/forgot",json={"email":"newlearner@example.com"})
        assert response.status_code==200 and sent["recipient"]=="newlearner@example.com"
        reset=client.post("/api/auth/password/reset",json={"email":"newlearner@example.com","otp":sent["otp"],"new_password":"Learner@456"})
        assert reset.status_code==200
        assert client.post("/api/auth/login",json={"email":"newlearner@example.com","password":"Learner@456"}).status_code==200

def test_password_reset_logs_smtp_failure_without_exposing_it(monkeypatch,caplog):
    monkeypatch.setattr(settings,"smtp_host","smtp.gmail.com")
    monkeypatch.setattr(settings,"smtp_from_email","noreply@example.test")
    monkeypatch.setattr(settings,"smtp_username","noreply@example.test")
    monkeypatch.setattr(settings,"smtp_password","test-app-password")
    def fail_sending(recipient,otp):
        raise smtplib.SMTPAuthenticationError(535,b"Authentication failed")
    monkeypatch.setattr(api_routes,"send_password_otp",fail_sending)
    with TestClient(app) as client:
        client.post("/api/auth/register",json={"name":"Mail Test","email":"mailtest@example.com","password":"MailTest@123"})
        with caplog.at_level(logging.ERROR,logger="app.routers.api"):
            response=client.post("/api/auth/password/forgot",json={"email":"mailtest@example.com"})
    assert response.status_code==503
    assert "SMTPAuthenticationError" in caplog.text
    assert "Authentication failed" not in response.text

def test_student_modules():
    with TestClient(app) as client:
        auth=client.post("/api/auth/login",json={"email":"student@demo.com","password":"Student@123"})
        assert auth.status_code==200
        client.headers.update({"Authorization":"Bearer "+auth.json()["access_token"]})
        assert client.get("/api/auth/me").json()["role"]=="student"
        dashboard=client.get("/api/students/dashboard")
        assert dashboard.status_code==200 and dashboard.json()["student"]["roll_no"]=="NIT2026001"
        assert client.get("/api/students").status_code==200
        assert client.get("/api/learning-path").status_code==200
        assert client.post("/api/performance/predict",json={"attendance":70,"internal_marks":75,"assignment_score":70,"previous_gpa":7,"study_hours":10,"backlogs":0}).status_code==200
        assert client.post("/api/careers/recommend",json={"skills":["Python","SQL"],"interests":["data"]}).status_code==200
        path=client.post("/api/learning-path",json={"target_role":"Data Scientist","hours_per_week":5,"duration_weeks":3,"current_skills":[]})
        assert path.status_code==200
        session=client.post("/api/interview/start",json={"role":"Data Scientist"}).json()
        assert session["question"]
        answer=client.post("/api/interview/answer",json={"session_id":session["session_id"],"question":session["question"],"answer":"I would clarify the problem, test a simple design, then measure the result with the team."})
        assert answer.status_code==200 and answer.json()["score"]>0
        assert client.get("/api/interview/history").status_code==200
        files={"file":("resume.txt",b"Education\nSkills Python SQL\nProjects\nExperience\nBuilt a dashboard improving results by 20%","text/plain")}
        assert client.post("/api/resume/analyze",files=files).status_code==200
        assert client.get("/api/resume/history").status_code==200
        admin=client.post("/api/auth/login",json={"email":"admin@demo.com","password":"Admin@123"}).json()
        client.headers.update({"Authorization":"Bearer "+admin["access_token"]})
        assert client.get("/api/students/dashboard").status_code==200
        assert client.get("/api/performance/class-risk").status_code==200
        assert client.get("/api/admissions/docs").status_code==200
