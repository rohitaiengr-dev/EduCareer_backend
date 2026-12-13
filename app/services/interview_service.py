"""Offline interview question selection and keyword rubric scoring."""
import random
import json
from pathlib import Path
from .llm_service import assess_interview
QUESTION_FILE=Path(__file__).resolve().parents[2]/"data"/"interview_questions.json"
QUESTIONS={"technical":["How would you design a reliable API for a growing service?","Describe a challenging bug and how you diagnosed it.","Explain a core concept you use in your target role.","How do you test and review work before release?","Tell me how you would improve a slow application."],"hr":["Tell me about yourself and what motivates you.","Why are you interested in this role?","What strengths would you bring to the team?","How do you respond to constructive feedback?","What are your goals for the next few years?"],"behavioural":["Describe a time you solved a difficult problem.","Tell me about a time you worked across a team.","How did you handle a missed deadline?","Describe a time you had to learn something quickly.","Tell me about a disagreement and how you resolved it."]}
def questions(kind, role):
    bank=json.loads(QUESTION_FILE.read_text(encoding="utf-8")) if QUESTION_FILE.exists() else []
    selected=[item["question"] for item in bank if item["type"]==kind and item["role"].lower()==role.lower()]
    if len(selected)<5: selected.extend(QUESTIONS.get(kind,QUESTIONS["technical"]))
    return random.sample(selected,5)
def score(question, answer, role):
    optional=assess_interview(question,answer,role)
    if optional:
        optional["score"]=max(0,min(10,float(optional["score"])))
        return optional
    words=set(answer.lower().split()); key=set((role+" teamwork problem results data design testing communication").lower().split()); overlap=len(words&key)
    relevance=min(10,4+overlap); depth=min(10,3+len(answer.split())//18); clarity=min(10,4+int(len(answer.split())>15)+int(". " in answer)); coverage=min(10,overlap+2)
    return {"score":round((relevance+depth+clarity+coverage)/4,1),"dimensions":{"relevance":relevance,"depth":depth,"clarity":clarity,"keyword_coverage":coverage},"strengths":["Your answer includes relevant ideas." if overlap else "You responded directly to the question."],"improvements":["Use a concise situation, action, and result structure.","Include a concrete example or measurable outcome."],"model_outline":["Set the context briefly","Explain your specific actions and reasoning","Share the result and what you learned"]}
