"""Validated API request shapes."""
from pydantic import BaseModel, EmailStr, Field

class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
class ForgotPassword(BaseModel):
    email: EmailStr
class ResetPassword(BaseModel):
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")
    new_password: str = Field(min_length=8, max_length=128)
class Registration(Credentials):
    name: str = Field(min_length=2, max_length=120)
class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    history: list[dict] = []
class StudentInput(BaseModel):
    roll_no: str
    name: str
    department: str
    semester: int = 1
    email: EmailStr
    phone: str = ""
    skills: list[str] = []
    interests: list[str] = []
    career_goal: str = ""
class PredictionInput(BaseModel):
    attendance: float = Field(ge=0, le=100)
    internal_marks: float = Field(ge=0, le=100)
    assignment_score: float = Field(ge=0, le=100)
    previous_gpa: float = Field(ge=0, le=10)
    study_hours: float = Field(ge=0, le=100)
    backlogs: int = Field(ge=0, le=30)
class CareerInput(BaseModel):
    skills: list[str] = []
    interests: list[str] = []
class PathInput(BaseModel):
    target_role: str
    hours_per_week: int = Field(ge=1, le=80)
    duration_weeks: int = Field(ge=1, le=52)
    current_skills: list[str] = []
class InterviewStart(BaseModel):
    role: str
    difficulty: str = "beginner"
    interview_type: str = "technical"
class InterviewAnswer(BaseModel):
    session_id: str
    question: str
    answer: str = Field(min_length=5, max_length=5000)
