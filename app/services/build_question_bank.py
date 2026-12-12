"""Generate the checked-in 150-question role and interview-type bank."""
import json
from pathlib import Path

roles=["Data Scientist","Full-Stack Developer","DevOps Engineer","ML Engineer","Cybersecurity Analyst","UI/UX Designer","Business Analyst","Data Analyst","Cloud Engineer","Frontend Developer","Backend Developer","Product Manager","QA Automation Engineer","Database Administrator","NLP Engineer","Data Engineer","Mobile App Developer","Systems Administrator","Marketing Analyst","Financial Analyst","AI Research Associate","Technical Writer","Project Coordinator","IT Support Specialist","Blockchain Developer","Robotics Engineer","Growth Product Analyst","AR/VR Developer","Network Engineer","Solutions Architect"]
templates={
 "technical":["How would you approach a core {role} problem with limited information?","Describe a project where you used skills relevant to {role}.","How do you test whether your {role} solution is reliable?","What trade-offs would you consider when designing a {role} system?","How would you explain a difficult {role} concept to a teammate?"],
 "hr":["What interests you about starting a career as a {role}?","What strengths would you bring to a {role} team?","How do you respond when you receive feedback on your work?","What kind of team environment helps you do your best work?","What would you like to learn during your first year as a {role}?"] ,
 "behavioural":["Tell me about a time you solved a difficult problem relevant to {role} work.","Describe how you worked with others to deliver a project.","Tell me about a mistake you made and what you changed afterward.","Describe a time you had to learn a new skill quickly.","Give an example of how you handled competing deadlines."]}
questions=[{"role":role,"type":kind,"difficulty":difficulty,"question":template.format(role=role)} for role in roles for kind,items in templates.items() for difficulty in ("beginner","intermediate","advanced") for template in items[:1]]
Path(__file__).resolve().parents[2].joinpath("data","interview_questions.json").write_text(json.dumps(questions,indent=2),encoding="utf-8")
print(f"Wrote {len(questions)} questions")
