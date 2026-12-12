"""Algorithmic weekly learning roadmaps with curated resources."""
import json
from pathlib import Path
from .llm_service import enrich
RES=Path(__file__).resolve().parents[2]/"data"/"skills_resources.json"
def make_path(role, hours, weeks, current):
    resources=json.loads(RES.read_text(encoding="utf-8")); role_skills={"data scientist":["Python","SQL","Statistics","Pandas","Machine Learning","Data Visualization"],"full-stack developer":["HTML","CSS","JavaScript","React","Node.js","SQL","Git"],"devops engineer":["Linux","Git","Docker","Kubernetes","AWS","CI/CD"]}
    target=next((v for k,v in role_skills.items() if k in role.lower()),["Python","SQL","Git","Data Visualization","Communication"])
    todo=[x for x in target if x.lower() not in {s.lower() for s in current}]
    if not todo: todo=["Portfolio project","Interview practice"]
    plan=[]
    for w in range(weeks):
        skill=todo[min(len(todo)-1,w*len(todo)//weeks)]
        item=resources.get(skill.lower(),{"url":"https://www.freecodecamp.org/learn/","name":"freeCodeCamp"})
        plan.append({"week":w+1,"topic":skill,"hours":hours,"resource":item,"tasks":[f"Study {skill} fundamentals",f"Practice {skill} with exercises"],"milestone":f"Explain or demonstrate {skill}","completed":False,"phase_project":f"Build a small {skill} portfolio exercise"})
    result={"target_role":role,"duration_weeks":weeks,"hours_per_week":hours,"weeks":plan}
    notes=enrich(f"Give 3 concise coaching tips for a student following this {role} roadmap: {', '.join(todo)}")
    if notes: result["coach_notes"]=notes
    return result
