"""Small local scikit-learn student risk model."""
from pathlib import Path
import numpy as np
import pandas as pd
from joblib import dump, load
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, mean_absolute_error

MODEL = Path(__file__).resolve().parents[1] / "ml" / "model.joblib"
FEATURES = ["attendance", "internal_marks", "assignment_score", "previous_gpa", "study_hours", "backlogs"]
def train():
    rng = np.random.default_rng(42); n = 1800
    x = np.column_stack([rng.uniform(35,100,n), rng.uniform(20,100,n), rng.uniform(20,100,n), rng.uniform(2,10,n), rng.uniform(0,35,n), rng.integers(0,7,n)])
    score = np.clip(.25*x[:,0]+.28*x[:,1]+.17*x[:,2]+3*x[:,3]+.35*x[:,4]-4*x[:,5]+rng.normal(0,7,n),0,100)
    y = np.where(score < 42, 2, np.where(score < 60, 1, 0))
    data_dir = MODEL.parents[2] / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(x, columns=FEATURES).assign(final_score=score, result=np.where(y==2,"Fail",np.where(y==1,"At-risk","Pass"))).to_csv(data_dir/"student_performance.csv", index=False)
    xtr, xte, ytr, yte, str_, ste = train_test_split(x,y,score,test_size=.2,random_state=42,stratify=y)
    clf=RandomForestClassifier(n_estimators=120,random_state=42,class_weight="balanced").fit(xtr,ytr)
    reg=RandomForestRegressor(n_estimators=120,random_state=42).fit(xtr,str_)
    dump({"classifier":clf,"regressor":reg},MODEL)
    return {"accuracy":accuracy_score(yte,clf.predict(xte)),"mae":mean_absolute_error(ste,reg.predict(xte))}
def models():
    if not MODEL.exists(): train()
    return load(MODEL)
def predict(values):
    bundle=models(); x=np.array([[values[f] for f in FEATURES]])
    idx=int(bundle["classifier"].predict(x)[0]); labels={0:"Pass",1:"At-risk",2:"Fail"}
    reasons=[]
    if values["attendance"]<65: reasons.append("Attendance below 65%")
    if values["internal_marks"]<50: reasons.append("Internal marks are below 50")
    if values["backlogs"]>0: reasons.append(f"{values['backlogs']} active backlog(s)")
    if not reasons: reasons.append("Current indicators are within a healthy range")
    return {"risk_level":labels[idx],"predicted_score":round(float(bundle["regressor"].predict(x)[0]),1),"reasons":reasons,"interventions":["Meet your faculty mentor weekly","Use the learning center for focused practice","Review attendance and assignment schedule"],"feature_importances":dict(zip(FEATURES,[round(float(v),3) for v in bundle["classifier"].feature_importances_]))}
