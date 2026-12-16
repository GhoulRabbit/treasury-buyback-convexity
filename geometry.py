"""Supporting lines. Binary arithmetic proposes, outward intervals certify."""
from dataclasses import dataclass
from bounds import I, Q, num, floor_min, ceil_max
from model import Z, ONE

@dataclass
class Point:
    key: str
    x: I
    y: I

@dataclass
class Fit:
    lam: I
    intercept: I
    lower: I
    value: I | None
    support: list
    def description(self):
        return ' '.join(f'{s}:{v:.10f}' for s,v in self.support)

def trial(points,t):
    """Quick candidate support of min E[y] subject to E[x]>=t."""
    data=sorted((float(p.x),float(p.y),j) for j,p in enumerate(points))
    low=min(data,key=lambda z:(z[1],-z[0]))
    u=float(t)
    if data[-1][0]<u:
        return None
    if low[0]>=u:
        return (low[2],)
    hull=[]
    for z in data:
        if hull and z[0]==hull[-1][0]: continue
        while len(hull)>=2:
            a,b=hull[-2:]
            if (b[1]-a[1])*(z[0]-b[0])<(z[1]-b[1])*(b[0]-a[0]): break
            hull.pop()
        hull.append(z)
    for a,b in zip(hull,hull[1:]):
        if a[0]<=u<=b[0]:
            return a[2],b[2]
    raise ArithmeticError('No supporting pair')

def fit(points,t,reference=Z):
    """Enclose the min net objective. Two-point weights encode exact interpolation."""
    pick=trial(points,t)
    if pick is None:
        gap=t-ceil_max(p.x for p in points)
        assert gap.a>0
        return Fit(Z,Z,gap,None,[])
    a=points[pick[0]]
    if len(pick)==1:
        assert (a.x-t).a>=0
        lam=Z
        support=[(a.key,ONE)]
        val=a.y
    else:
        b=points[pick[1]]
        w=(b.x-t)/(b.x-a.x)
        assert w.a>0 and w.b<Q
        support=[(a.key,w),(b.key,1-w)]
        lam=((b.y-a.y)/(b.x-a.x)).lower
        assert lam.a>=0
        val=w*a.y+(1-w)*b.y
    c=floor_min(p.y-lam*p.x for p in points)
    lower=lam*t+c-reference
    assert 0<=val.b-reference.a-lower.a<Q//10**11
    return Fit(lam,c,lower,val-reference,support)

def central(menu,B,W):
    return fit([Point(i.name,i.g(W)/i.p,i.c/i.p) for i in menu],B.g(W)/B.p,B.c/B.p)

def risk_drop(menu,B):
    return fit([Point(i.name,-i.c/i.p,-i.d/i.p) for i in menu],-B.c/B.p,-B.d/B.p)

def maturity_drop(menu,B,F,W):
    """Fractional objective. Root is bracketed using a feasible portfolio and an affine bound."""
    target=-B.c/B.p
    def cost(w):
        bench=(B.g(w)-(W-w)*F)/B.p
        return fit([Point(i.name,-i.c/i.p,-i.g(w)/i.p) for i in menu],target,-bench)
    level=W
    for _ in range(6):
        z=cost(level)
        level=num(format(float(level-z.value*B.p/F),'.14f'))
    eps=num('1e-11')
    assert cost(level+eps).lower.a>0 and cost(level-eps).value.b<0
    return W-I(level.a-eps.b,level.b+eps.b),z

def robust(menu,B,W,weights,target,lam=None):
    """Min residual per dollar with independent cash intervals, for aggregate G>=G_B.

    The two prices at the ends of each line interval bound the ratio at any
    intermediate price. The most adverse retired proceeds use the same rule.
    """
    assert all(i.lo.a>0 for i in menu+[B])
    ws=[i.g(W) for i in menu]
    g=B.g(W)
    # Search with floating point. The expression below is concave in lambda.
    if lam is None:
        pts=[(float(x)/float(a),float(y)/float(a)) for x,y,i in zip(ws,weights,menu)
             for a in (i.lo,i.hi)]
        def slope(v):
            x,y=min(pts,key=lambda p:p[1]-v*p[0])
            a=B.lo if (y-v*x)>=0 else B.hi
            return float(g)-float(a)*x
        l,h=0.,250.
        for _ in range(41):
            mid=(l+h)/2
            if slope(mid)>0:l=mid
            else:h=mid
        lam=num(format(l,'.9f'))
    assert lam.a>=0
    # Verification. Price intervals enter through a single intercept.
    margin=[y-lam*x for x,y in zip(ws,weights)]
    mu=floor_min(s/a for i,s in zip(menu,margin) for a in (i.lo,i.hi))
    q=floor_min(mu*a for a in (B.lo,B.hi))
    value=(lam*g+q-target)/B.hi
    return lam,mu,value