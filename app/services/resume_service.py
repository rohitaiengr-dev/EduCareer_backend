"""Document extraction and ATS-style resume evaluation."""
import re
import json
from pathlib import Path
from io import BytesIO
from pypdf import PdfReader
from docx import Document
SKILLS=[s.lower() for s in json.loads((Path(__file__).resolve().parents[2]/"data"/"skills.json").read_text(encoding="utf-8"))]
def extract(data, filename):
    name=filename.lower()
    if name.endswith(".pdf"): return "\n".join(p.extract_text() or "" for p in PdfReader(BytesIO(data)).pages)
    if name.endswith(".docx"): return "\n".join(p.text for p in Document(BytesIO(data)).paragraphs)
    return data.decode("utf-8",errors="ignore")
def analyze(text, job_description=""):
    low=text.lower(); found=sorted({s.strip() for s in SKILLS if s.strip() in low})
    sections={s:bool(re.search(rf"\b{s}\b",low)) for s in ["education","experience","projects","skills"]}
    verbs=["built","led","created","improved","designed","managed","developed","launched","analyzed","delivered"]
    metrics=len(re.findall(r"\b\d+\s?%?\b",text)); action=sum(low.count(v) for v in verbs)
    breakdown={"sections":round(sum(sections.values())/4*25),"skills_match":min(20,len(found)*2),"keyword_density":min(15,len(found)),"action_verbs":min(15,action*3),"length_format":15 if 250<=len(text.split())<=1200 else 7,"measurable_achievements":min(10,metrics*2)}
    score=min(100,sum(breakdown.values())); jd={w.strip(".,:;()") for w in job_description.lower().split() if len(w)>4}; missing=sorted(jd-set(low.split()))[:20]
    suggestions=[]
    if not sections["projects"]: suggestions.append("Add a projects section with outcomes and technologies.")
    if metrics<2: suggestions.append("Quantify achievements with measurable results.")
    if not sections["experience"]: suggestions.append("Add relevant experience, internships, or volunteering.")
    if len(found)<6: suggestions.append("Add a focused skills section using role-relevant skills.")
    if not suggestions: suggestions=["Tailor the summary to each role and keep accomplishments measurable."]
    return {"score":score,"breakdown":breakdown,"skills":found,"sections":sections,"email":(re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",text) or [None])[0],"education":sections["education"],"experience":sections["experience"],"suggestions":suggestions,"job_match":round(100*(len(jd-missing)/max(1,len(jd)))) if jd else None,"missing_keywords":missing}
