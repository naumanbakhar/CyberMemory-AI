from pathlib import Path
import os, tempfile
import joblib,numpy as np,pandas as pd
from sklearn.ensemble import IsolationForest,RandomForestClassifier
from sklearn.preprocessing import RobustScaler
from sklearn.metrics import precision_score,recall_score,f1_score,average_precision_score,roc_auc_score,confusion_matrix
from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .dataset import FEATURES,DATA,write
ART=DATA.parent/'artifacts'
def metrics(y,pred,score):
    return {'precision':round(float(precision_score(y,pred,zero_division=0)),4),'recall':round(float(recall_score(y,pred,zero_division=0)),4),'f1':round(float(f1_score(y,pred,zero_division=0)),4),'pr_auc':round(float(average_precision_score(y,score)),4),'roc_auc':round(float(roc_auc_score(y,score)),4),'confusion_matrix':confusion_matrix(y,pred,labels=[0,1]).tolist()}
def fit(owner,feedback=()):
    if not (DATA/'train.csv').exists():write()
    tr=pd.read_csv(DATA/'train.csv'); te=pd.read_csv(DATA/'test.csv')
    if feedback: tr=pd.concat([tr,pd.DataFrame(list(feedback))],ignore_index=True)
    X=tr[FEATURES]; y=tr.label.astype(int); Xt=te[FEATURES]; yt=te.label.astype(int)
    scaler=RobustScaler().fit(X[y==0]); normal=scaler.transform(X[y==0])
    iso=IsolationForest(n_estimators=120,contamination=.10,random_state=42,n_jobs=1).fit(normal)
    rf=RandomForestClassifier(n_estimators=120,min_samples_leaf=4,class_weight='balanced',random_state=42,n_jobs=1).fit(X,y)
    score=-iso.decision_function(scaler.transform(Xt)); prob=rf.predict_proba(Xt)[:,1]
    hybrid=np.maximum(prob,1/(1+np.exp(-score)))
    stats={'hybrid':metrics(yt,(score>0)|(prob>=.5),hybrid),'isolation_forest':metrics(yt,score>0,score),'random_forest':metrics(yt,prob>=.5,prob),'train_rows':len(tr),'test_rows':len(te),'feedback_rows':len(feedback),'dataset':'Synthetic, independent seeded holdout; not real-world validation','feature_importance':dict(zip(FEATURES,map(float,rf.feature_importances_)))}
    bundle={'iso':iso,'rf':rf,'scaler':scaler,'metrics':stats,'median':X[y==0].median().to_dict(),'iqr':(X[y==0].quantile(.75)-X[y==0].quantile(.25)).replace(0,1).to_dict()}
    ART.mkdir(exist_ok=True); path=ART/f'user_{int(owner)}.joblib'
    with tempfile.NamedTemporaryFile(dir=ART,delete=False) as f: tmp=f.name
    try: joblib.dump(bundle,tmp);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return stats,str(path)
def get(owner):
    path=ART/f'user_{int(owner)}.joblib'
    if not path.exists(): fit(owner)
    return joblib.load(path) # server-created trusted artifact only
def predict(bundle,rows):
    X=pd.DataFrame([r['features'] for r in rows],columns=FEATURES)
    scaled=bundle['scaler'].transform(X)
    scores=-bundle['iso'].decision_function(scaled)
    probs=bundle['rf'].predict_proba(X)[:,1]
    clusters=DBSCAN(eps=2.6,min_samples=3).fit_predict(scaled) if len(rows)>=3 else [-1]*len(rows)
    result=[]
    for i,row in enumerate(rows):
        f=row['features']
        deviations=sorted([(k,abs(f[k]-bundle['median'][k])/bundle['iqr'][k]) for k in FEATURES],key=lambda x:-x[1])[:3]
        explain=[{'feature':k,'value':f[k],'normal_median':float(bundle['median'][k]),'deviation_iqr':round(float(v),2)} for k,v in deviations]
        result.append({'predicted':'anomaly' if scores[i]>0 or probs[i]>=.5 else 'normal','score':round(float(scores[i]),5),'classification_probability':round(float(probs[i]),5),'cluster':int(clusters[i]),'explanation':explain})
    return result
def similar(target,memory):
    if not memory:return []
    # text similarity, not a claim of causal equivalence
    texts=[target.message]+[m.message for m in memory]
    try: v=TfidfVectorizer(ngram_range=(1,2),max_features=2500).fit_transform(texts); scores=cosine_similarity(v[0],v[1:])[0]
    except ValueError:return []
    order=np.argsort(scores)[::-1][:5]
    return [{'id':memory[i].id,'message':memory[i].message,'analyst_label':memory[i].analyst_label,'notes':memory[i].notes,'similarity':round(float(scores[i]),3)} for i in order if scores[i]>.05]
