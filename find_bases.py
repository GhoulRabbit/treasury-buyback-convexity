"""Optional basis search only. Neither the verifier nor the paper tables need a solver."""
from model import periods
from capacity import arrays, validate, SYSTEMS
from pathlib import Path
import json,sys
import numpy as np
from scipy.optimize import linprog

def search(t,M,B,which):
    L,b=arrays(t,M,B,which)
    a=np.array(L,dtype=float).T
    rhs=np.array(b,dtype=float)
    n=len(M)
    cap=np.array([float(x.amount) for x in M])
    res=linprog(np.r_[np.zeros(n),1.],np.c_[np.eye(n),-cap],np.zeros(n),
               np.c_[a,np.zeros(len(rhs))],rhs,method='highs',
               options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if res.success:
        h=res.x[-1]
        z=res.x[:-1]
        tight=[i.name for i,x,c in zip(M,z,cap) if x>=h*c-1.e-7]
        free=[i.name for i,x,c in zip(M,z,cap) if 1.e-7<x<h*c-1.e-7]
        assert len(free)==len(rhs)-1
        v=dict(status='inside',tight=tight,free=free,dual=[format(x,'.16g')for x in res.eqlin.marginals])
    else:
        assert res.status==2
        r=linprog(np.zeros(len(rhs)),np.vstack([a.T,-rhs]),-np.ones(n+1),bounds=(None,None))
        assert r.success
        v=dict(status='outside',dual=[format(x,'.16g')for x in r.x])
    validate(t,M,B,which,v)
    return v

if __name__=='__main__':
    result={}
    for t in periods():
        m,b,_,_=t.trial(grid=())
        result[t.label]={q:search(t,m,b,q) for q in SYSTEMS}
        print(t.label, [q for q in SYSTEMS if result[t.label][q]['status']=='inside'])
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')