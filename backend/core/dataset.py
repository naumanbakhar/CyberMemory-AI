"""Deterministic synthetic window-level security telemetry; no real identities."""
from pathlib import Path
import numpy as np
import pandas as pd
FEATURES=['requests','failed_logins','distinct_ips','bytes_out_kb','error_rate','privilege_changes','hour']
SOURCES=['linux-auth','web','endpoint','network']
DATA=Path(__file__).resolve().parent.parent/'data'
def generate(n=3200,seed=2027,offset=0):
    rng=np.random.default_rng(seed)
    rows=[]
    for i in range(n):
        label=int(rng.random()<.24)
        scenario=int(rng.integers(0,4)) if label else -1
        source=SOURCES[int(rng.integers(0,4))]
        req=max(0,int(rng.lognormal(3.2,.75)))
        fail=int(rng.poisson(1.7)); ips=max(1,int(rng.poisson(3)))
        volume=float(rng.lognormal(5.7,1.0)); err=float(rng.beta(1.5,18)); priv=int(rng.poisson(.15))
        hour=int(rng.integers(0,24))
        if label:
            if scenario==0: fail+=int(rng.integers(5,32));ips+=int(rng.integers(0,5))
            elif scenario==1: req+=int(rng.integers(40,210));err=min(1,err+rng.uniform(.10,.55))
            elif scenario==2: volume+=rng.uniform(1200,8500);ips+=int(rng.integers(3,16))
            else: priv+=int(rng.integers(1,7));fail+=int(rng.integers(0,7))
        # benign bursts and subtle abnormal windows deliberately overlap
        if rng.random()<.07: req+=int(rng.integers(10,100)); volume+=rng.uniform(0,1800)
        feat=[req,fail,ips,round(volume,2),round(err,4),priv,hour]
        msg=f'{source} window: {req} requests; {fail} failed authentication events; {ips} sources; {priv} privilege changes'
        rows.append({'window_id':f'{seed}-{i+offset}','timestamp':(pd.Timestamp('2026-12-01T00:00:00Z')+pd.Timedelta(minutes=5*(i+offset))).isoformat(),'source':source,'host':f'lab-host-{rng.integers(1,31):02d}','message':msg,**dict(zip(FEATURES,feat)),'label':label})
    return pd.DataFrame(rows)
def write():
    DATA.mkdir(exist_ok=True)
    generate(3200,2027).to_csv(DATA/'train.csv',index=False)
    generate(800,3031,3200).to_csv(DATA/'test.csv',index=False)
    generate(160,4049,4000).drop(columns=['label']).to_csv(DATA/'demo.csv',index=False)
if __name__=='__main__': write()
