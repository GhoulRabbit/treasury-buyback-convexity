"""Exact checks for cash, first exposure, weighted maturity and PV systems."""
from bounds import num,I,Q
from model import Z

SYSTEMS=('D','W','DW','DV','WV','DWV')

def arrays(t,M,B,which):
    def col(x):
        return [x.p]+[{'D':x.d,'W':x.g(t.wam),'V':x.pv}[s] for s in which]
    return [col(i) for i in M],col(B)

def dot(x,y):
    assert len(x)==len(y)
    return sum((u*v for u,v in zip(x,y)),Z)

def system(cols,rhs):
    """Outward-rounded elimination. Every pivot interval must exclude zero."""
    n=len(rhs)
    assert len(cols)==n
    a=[list(row)+[v] for row,v in zip(zip(*cols),rhs)]
    for j in range(n):
        k=max(range(j,n),key=lambda i:abs(float(a[i][j])))
        a[k],a[j]=a[j],a[k]
        pivot=a[j][j]
        a[j]=[v/pivot for v in a[j]]
        for i in range(n):
            if i!=j:
                a[i]=[x-a[i][j]*y for x,y in zip(a[i],a[j])]
    return [r[-1] for r in a]

def validate(t,M,B,which,record):
    L,b=arrays(t,M,B,which)
    dual=list(map(num,record['dual']))
    value=dot(dual,b)
    values=[dot(dual,col) for col in L]
    assert value.a>0
    if record['status']=='outside':
        assert max(y.b for y in values)<0
        return None
    assert record['status']=='inside'
    cap=[x.amount for x in M]
    total=sum((s*y.upper for s,y in zip(cap,values) if y.b>0),Z)
    lb=value/total
    ids={x.name:j for j,x in enumerate(M)}
    J=[ids[k] for k in record['tight']]
    H=[ids[k] for k in record['free']]
    assert J and len(set(J+H))==len(J)+len(H)
    agg=[sum((L[j][k]*cap[j] for j in J),Z)for k in range(len(b))]
    sol=system([agg]+[L[j] for j in H],b)
    h=sol[0]
    assert 0<lb.a<=h.b and h.b-lb.a<Q//10**8
    x=[Z]*len(M)
    for j in J:x[j]=cap[j]*h
    for j,v in zip(H,sol[1:]):
        assert v.a>0 and (h*cap[j]-v).a>0
        x[j]=v
    for a,y in zip(zip(*L),b):
        residual=dot(a,x)-y
        assert residual.a<=0<=residual.b and residual.b-residual.a<Q//10**9
    c=(dot([i.c for i in M],x)-B.c)/B.p
    assert c.a>0
    return I(lb.a,h.b),x,c