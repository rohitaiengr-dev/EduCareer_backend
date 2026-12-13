"""Train and save the synthetic student risk classifier/regressor."""
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, mean_absolute_error
from joblib import dump
from pathlib import Path

def run():
    root=Path(__file__).resolve().parents[2]; data=root/"data"; data.mkdir(exist_ok=True)
    rng=np.random.default_rng(37); n=1600
    x=pd.DataFrame({"attendance":rng.uniform(35,100,n),"internal_marks":rng.uniform(20,100,n),"assignment_score":rng.uniform(20,100,n),"previous_gpa":rng.uniform(2,10,n),"study_hours":rng.uniform(0,35,n),"backlogs":rng.integers(0,7,n)})
    x["final_score"]=np.clip(.25*x.attendance+.28*x.internal_marks+.17*x.assignment_score+3*x.previous_gpa+.35*x.study_hours-4*x.backlogs+rng.normal(0,7,n),0,100)
    x["result"]=np.where(x.final_score<42,"Fail",np.where(x.final_score<60,"At-risk","Pass")); x.to_csv(data/"student_performance.csv",index=False)
    X=x.drop(columns=["final_score","result"]); y=x.result.map({"Pass":0,"At-risk":1,"Fail":2}); score=x.final_score
    a,b,c,d=train_test_split(X,y,test_size=.2,random_state=42,stratify=y); _,_,ra,rb=train_test_split(X,score,test_size=.2,random_state=42)
    clf=RandomForestClassifier(n_estimators=120,random_state=42,class_weight="balanced").fit(a,c); reg=RandomForestRegressor(n_estimators=120,random_state=42).fit(a,ra)
    path=root/"app"/"ml"/"model.joblib"; dump({"classifier":clf,"regressor":reg},path)
    print(f"Classifier accuracy: {accuracy_score(d,clf.predict(b)):.3f}; regressor MAE: {mean_absolute_error(rb,reg.predict(b)):.2f}")
if __name__=="__main__": run()
