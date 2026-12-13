"""Offline job matching by TF-IDF text similarity and skill overlap."""
import json
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
JOBS=Path(__file__).resolve().parents[2]/"data"/"jobs.json"
def recommend(skills, interests):
    jobs=json.loads(JOBS.read_text(encoding="utf-8")); profile=" ".join(skills+interests).lower()
    corpus=[profile]+[j["description"]+" "+" ".join(j["skills"]) for j in jobs]
    mat=TfidfVectorizer().fit_transform(corpus); sim=cosine_similarity(mat[0:1],mat[1:]).ravel()
    have={x.lower() for x in skills}; out=[]
    for job,s in zip(jobs,sim):
        matched=[x for x in job["skills"] if x.lower() in have]
        score=min(98,round(100*(.65*len(matched)/max(1,len(job["skills"]))+ .35*s)))
        out.append({**job,"match":score,"matched_skills":matched,"missing_skills":[x for x in job["skills"] if x not in matched],"why_it_fits":f"Your interests and experience align with {job['title']} responsibilities."})
    return sorted(out,key=lambda j:j["match"],reverse=True)[:5]
