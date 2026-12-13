"""HTTP endpoints grouped under /api."""
import csv, io, json, uuid, secrets, hashlib, hmac, smtplib, logging
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..database import get_db
from ..models import User, Student, Attendance, Assessment, Record, LearningPath, FAQDocument
from ..schemas import Credentials, Registration, ForgotPassword, ResetPassword, ChatRequest, StudentInput, PredictionInput, CareerInput, PathInput, InterviewStart, InterviewAnswer
from ..auth import current_user, roles, hash_password, verify_password, create_token
from ..config import settings
from ..services.email_service import smtp_configured, send_password_otp
from ..services.rag_service import index
from ..services.llm_service import answer_admission
from ..services.ml_service import predict
from ..services.resume_service import analyze, extract
from ..services.career_service import recommend
from ..services.learning_service import make_path
from ..services.interview_service import questions, score

router=APIRouter(prefix="/api")
logger=logging.getLogger(__name__)
def user_student(db,user):
    return db.query(Student).filter_by(user_id=user.id).first()
@router.post("/auth/register")
def register(body:Registration,db:Session=Depends(get_db)):
    if db.query(User).filter_by(email=body.email).first(): raise HTTPException(409,"Email already registered")
    u=User(email=body.email,name=body.name,role="student",hashed_password=hash_password(body.password)); db.add(u); db.flush()
    db.add(Student(user_id=u.id,roll_no=f"NEW{u.id:06}",name=u.name,department="Undeclared",semester=1,email=u.email)); db.commit()
    return {"access_token":create_token(u),"token_type":"bearer","user":{"id":u.id,"name":u.name,"role":u.role,"email":u.email}}
@router.post("/auth/login")
def login(body:Credentials,db:Session=Depends(get_db)):
    u=db.query(User).filter_by(email=body.email).first()
    if not u or not verify_password(body.password,u.hashed_password): raise HTTPException(401,"Incorrect email or password")
    return {"access_token":create_token(u),"token_type":"bearer","user":{"id":u.id,"name":u.name,"role":u.role,"email":u.email}}
def _otp_digest(user_id:int, otp:str)->str:
    return hashlib.sha256(f"{settings.secret_key}:{user_id}:{otp}".encode()).hexdigest()
@router.post("/auth/password/forgot")
def forgot_password(body:ForgotPassword,db:Session=Depends(get_db)):
    if not smtp_configured(): raise HTTPException(503,"Password reset email is incomplete. Set SMTP_USERNAME, SMTP_PASSWORD, and SMTP_FROM_EMAIL in backend/.env.")
    user=db.query(User).filter_by(email=body.email).first()
    generic={"message":"If an account exists for that email, a verification code has been sent."}
    if not user: return generic
    latest=db.query(Record).filter_by(user_id=user.id,kind="password_reset").order_by(Record.id.desc()).first()
    if latest and latest.created_at:
        created=latest.created_at.replace(tzinfo=timezone.utc) if latest.created_at.tzinfo is None else latest.created_at
        if datetime.now(timezone.utc)-created<timedelta(seconds=60): return generic
    otp=f"{secrets.randbelow(1_000_000):06d}"
    try: send_password_otp(user.email,otp)
    except (smtplib.SMTPException,OSError):
        logger.exception("Password reset email delivery failed")
        raise HTTPException(503,"Could not send the verification email. Check SMTP settings and try again.")
    payload={"digest":_otp_digest(user.id,otp),"expires_at":(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(),"attempts":0}
    db.add(Record(user_id=user.id,kind="password_reset",payload=json.dumps(payload))); db.commit(); return generic
@router.post("/auth/password/reset")
def reset_password(body:ResetPassword,db:Session=Depends(get_db)):
    user=db.query(User).filter_by(email=body.email).first()
    if not user: raise HTTPException(400,"Invalid or expired verification code")
    record=db.query(Record).filter_by(user_id=user.id,kind="password_reset").order_by(Record.id.desc()).first()
    if not record: raise HTTPException(400,"Invalid or expired verification code")
    data=json.loads(record.payload)
    try: expired=datetime.now(timezone.utc)>datetime.fromisoformat(data["expires_at"])
    except (KeyError,ValueError): expired=True
    if expired or data.get("attempts",0)>=5:
        record.kind="password_reset_expired"; db.commit(); raise HTTPException(400,"Invalid or expired verification code")
    if not hmac.compare_digest(data.get("digest",""),_otp_digest(user.id,body.otp)):
        data["attempts"]=data.get("attempts",0)+1; record.payload=json.dumps(data); db.commit()
        raise HTTPException(400,"Invalid or expired verification code")
    user.hashed_password=hash_password(body.new_password); record.kind="password_reset_used"
    for old in db.query(Record).filter_by(user_id=user.id,kind="password_reset").all(): old.kind="password_reset_used"
    db.commit(); return {"message":"Password reset successfully. Please sign in with your new password."}
@router.get("/auth/me")
def me(u:User=Depends(current_user)): return {"id":u.id,"email":u.email,"name":u.name,"role":u.role}
@router.post("/admissions/chat")
def admissions(body:ChatRequest):
    chunks=index.query(body.message); return {"answer":answer_admission(body.message,chunks),"sources":list(dict.fromkeys(n for n,_ in chunks))}
@router.get("/admissions/docs")
def docs(u:User=Depends(roles("admin"))): return [{"filename":f.name,"content":f.read_text(encoding="utf8")} for f in index.DATA.glob("*.txt")]
@router.post("/admissions/docs")
def put_doc(body:dict,u:User=Depends(roles("admin"))):
    name=str(body.get("filename","faq.txt"));
    if not name.endswith(".txt") or "/" in name or "\\" in name: raise HTTPException(400,"Use a simple .txt filename")
    (index.DATA/name).write_text(str(body.get("content","")),encoding="utf8"); index.rebuild(); return {"ok":True,"filename":name}
@router.get("/students")
def students(page:int=1,limit:int=20,search:str="",department:str="",db:Session=Depends(get_db),u:User=Depends(current_user)):
    q=db.query(Student)
    if u.role=="student": q=q.filter(Student.user_id==u.id)
    if search: q=q.filter((Student.name.ilike(f"%{search}%"))|(Student.roll_no.ilike(f"%{search}%")))
    if department: q=q.filter(Student.department==department)
    total=q.count(); rows=q.offset((page-1)*min(limit,100)).limit(min(limit,100)).all()
    return {"total":total,"page":page,"items":[student_json(s) for s in rows]}
def student_json(s): return {"id":s.id,"roll_no":s.roll_no,"name":s.name,"department":s.department,"semester":s.semester,"email":s.email,"phone":s.phone,"skills":s.skills.split(", ") if s.skills else [],"interests":s.interests.split(", ") if s.interests else [],"career_goal":s.career_goal}
@router.post("/students")
def create_student(body:StudentInput,db:Session=Depends(get_db),u:User=Depends(roles("admin","faculty"))):
    if db.query(Student).filter_by(roll_no=body.roll_no).first(): raise HTTPException(409,"Roll number already exists")
    s=Student(**{**body.model_dump(),"skills":", ".join(body.skills),"interests":", ".join(body.interests)}); db.add(s); db.commit(); db.refresh(s); return student_json(s)
@router.patch("/students/{sid}")
def update_student(sid:int,body:dict,db:Session=Depends(get_db),u:User=Depends(current_user)):
    s=db.get(Student,sid)
    if not s or (u.role=="student" and s.user_id!=u.id): raise HTTPException(404,"Student not found")
    if u.role=="student": body={k:v for k,v in body.items() if k in {"skills","interests","career_goal","phone"}}
    for k,v in body.items():
        if k in {"skills","interests"} and isinstance(v,list): v=", ".join(v)
        if hasattr(s,k) and k not in {"id","user_id","roll_no"}: setattr(s,k,v)
    db.commit(); return student_json(s)
@router.delete("/students/{sid}")
def delete_student(sid:int,db:Session=Depends(get_db),u:User=Depends(roles("admin"))):
    s=db.get(Student,sid)
    if not s: raise HTTPException(404,"Student not found")
    db.delete(s); db.commit(); return {"ok":True}
@router.get("/students/dashboard")
def dashboard(db:Session=Depends(get_db),u:User=Depends(current_user)):
    if u.role=="student":
        s=user_student(db,u)
        if not s: raise HTTPException(404,"Student profile not found")
        att=db.query(func.avg(Attendance.percentage)).filter(Attendance.student_id==s.id).scalar()
        marks=db.query(func.avg(Assessment.marks)).filter(Assessment.student_id==s.id).scalar()
        return {"total_students":1,"departments":[{"department":s.department,"count":1}],"average_attendance":round(att or 0,1),"average_marks":round(marks or 0,1),"student":student_json(s)}
    if u.role not in {"admin","faculty"}: raise HTTPException(403,"Insufficient permissions")
    dep=db.query(Student.department,func.count(Student.id)).group_by(Student.department).all()
    return {"total_students":db.query(Student).count(),"departments":[{"department":a,"count":b} for a,b in dep],"average_attendance":round(db.query(func.avg(Attendance.percentage)).scalar() or 0,1),"average_marks":round(db.query(func.avg(Assessment.marks)).scalar() or 0,1)}
@router.get("/students/export")
def export(db:Session=Depends(get_db),u:User=Depends(roles("admin","faculty"))):
    out=io.StringIO(); w=csv.writer(out); w.writerow(["roll_no","name","department","semester","email","phone"])
    for s in db.query(Student): w.writerow([s.roll_no,s.name,s.department,s.semester,s.email,s.phone])
    return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=students.csv"})
@router.post("/students/import")
async def import_csv(file:UploadFile=File(...),db:Session=Depends(get_db),u:User=Depends(roles("admin","faculty"))):
    try: rows=list(csv.DictReader(io.StringIO((await file.read()).decode("utf-8-sig"))))
    except Exception: raise HTTPException(400,"Invalid CSV")
    made=0
    for r in rows:
        if not all(r.get(k) for k in ("roll_no","name","department","email")): continue
        if db.query(Student).filter_by(roll_no=r["roll_no"]).first(): continue
        db.add(Student(roll_no=r["roll_no"],name=r["name"],department=r["department"],email=r["email"],semester=int(r.get("semester") or 1),phone=r.get("phone", ""))); made+=1
    db.commit(); return {"imported":made}
@router.post("/performance/predict")
def performance(body:PredictionInput,db:Session=Depends(get_db),u:User=Depends(current_user)):
    result=predict(body.model_dump()); result["feature_importances"]=result["feature_importances"]; return result
@router.get("/performance/class-risk")
def class_risk(db:Session=Depends(get_db),u:User=Depends(roles("admin","faculty"))):
    return [{"student":s.name,"roll_no":s.roll_no,**predict({"attendance":(db.query(Attendance).filter_by(student_id=s.id).first().percentage if db.query(Attendance).filter_by(student_id=s.id).first() else 75),"internal_marks":(db.query(Assessment).filter_by(student_id=s.id).first().marks if db.query(Assessment).filter_by(student_id=s.id).first() else 70),"assignment_score":75,"previous_gpa":7,"study_hours":10,"backlogs":0})} for s in db.query(Student).all()]
@router.post("/resume/analyze")
async def resume(file:UploadFile=File(...),job_description:str=Form(""),db:Session=Depends(get_db),u:User=Depends(current_user)):
    if not file.filename.lower().endswith((".pdf",".docx",".txt")): raise HTTPException(415,"Upload PDF, DOCX, or TXT")
    raw=await file.read()
    if len(raw)>5*1024*1024: raise HTTPException(413,"File must be 5 MB or smaller")
    try: result=analyze(extract(raw,file.filename),job_description)
    except Exception: raise HTTPException(400,"Could not read this resume file")
    st=user_student(db,u)
    if st: st.skills=", ".join(result["skills"]); db.add(st)
    db.add(Record(user_id=u.id,kind="resume",payload=json.dumps(result))); db.commit(); return result
@router.get("/resume/history")
def resume_history(db:Session=Depends(get_db),u:User=Depends(current_user)):
    return [json.loads(r.payload) for r in db.query(Record).filter_by(user_id=u.id,kind="resume").order_by(Record.id.desc()).limit(20)]
@router.post("/careers/recommend")
def careers(body:CareerInput,db:Session=Depends(get_db),u:User=Depends(current_user)):
    skills=body.skills; interests=body.interests
    if not skills and user_student(db,u): skills=user_student(db,u).skills.split(", ")
    if not interests and user_student(db,u): interests=user_student(db,u).interests.split(", ")
    return recommend(skills,interests)
@router.post("/learning-path")
def save_path(body:PathInput,db:Session=Depends(get_db),u:User=Depends(current_user)):
    plan=make_path(body.target_role,body.hours_per_week,body.duration_weeks,body.current_skills); row=LearningPath(user_id=u.id,target_role=body.target_role,plan=json.dumps(plan)); db.add(row); db.commit(); db.refresh(row); return {"id":row.id,**plan}
@router.get("/learning-path")
def paths(db:Session=Depends(get_db),u:User=Depends(current_user)):
    return [{"id":p.id,**json.loads(p.plan)} for p in db.query(LearningPath).filter_by(user_id=u.id).order_by(LearningPath.id.desc()).all()]
@router.patch("/learning-path/{pid}/tasks/{week}")
def tick_path(pid:int,week:int,db:Session=Depends(get_db),u:User=Depends(current_user)):
    p=db.get(LearningPath,pid)
    if not p or p.user_id!=u.id: raise HTTPException(404,"Path not found")
    plan=json.loads(p.plan)
    if week<1 or week>len(plan["weeks"]): raise HTTPException(404,"Week not found")
    plan["weeks"][week-1]["completed"]=not plan["weeks"][week-1]["completed"]; p.plan=json.dumps(plan); db.commit(); return plan
@router.post("/interview/start")
def start_interview(body:InterviewStart,db:Session=Depends(get_db),u:User=Depends(current_user)):
    sid=str(uuid.uuid4()); qs=questions(body.interview_type,body.role); payload={"session_id":sid,"role":body.role,"difficulty":body.difficulty,"type":body.interview_type,"questions":qs,"answers":[]}; db.add(Record(user_id=u.id,kind="interview_active",payload=json.dumps(payload))); db.commit(); return {"session_id":sid,"question":qs[0],"total_questions":len(qs)}
@router.post("/interview/answer")
def interview_answer(body:InterviewAnswer,db:Session=Depends(get_db),u:User=Depends(current_user)):
    row=db.query(Record).filter_by(user_id=u.id,kind="interview_active").order_by(Record.id.desc()).first()
    if not row: raise HTTPException(404,"Interview session not found")
    p=json.loads(row.payload)
    if p["session_id"]!=body.session_id: raise HTTPException(404,"Interview session not found")
    result=score(body.question,body.answer,p["role"]); p["answers"].append({"question":body.question,"answer":body.answer,"score":result["score"]})
    idx=len(p["answers"]); done=idx>=len(p["questions"]); row.payload=json.dumps(p)
    if done: row.kind="interview"; db.add(Record(user_id=u.id,kind="interview_summary",payload=json.dumps({"role":p["role"],"average_score":round(sum(a["score"] for a in p["answers"])/idx,1),"answers":p["answers"]})))
    db.commit(); return {**result,"done":done,"next_question":None if done else p["questions"][idx],"summary":{"average_score":round(sum(a["score"] for a in p["answers"])/idx,1)} if done else None}
@router.get("/interview/history")
def interview_history(db:Session=Depends(get_db),u:User=Depends(current_user)):
    return [json.loads(r.payload) for r in db.query(Record).filter_by(user_id=u.id,kind="interview_summary").order_by(Record.id.desc()).limit(20)]
