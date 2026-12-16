"""Pooling breakpoints and semiannual issue counterfactuals."""
from bounds import num, Q, ceil_max
from model import ONE,Z,Leg,advance,YEAR
from geometry import Point,fit,trial

def bracket(predicate,n=24):
    # Find a sign change. The proof uses the two checked endpoints, not binary signs.
    a,b=0,2**n
    for _ in range(n):
        mid=(a+b)//2
        if predicate(num(mid)/2**n):
            b=mid
        else: a=mid
    return num(a)/2**n,num(b)/2**n

def quick(points,t,ref):
    s=trial(points,t)
    if s is None:return True
    a=points[s[0]]
    if len(s)==1: return float(a.y)>float(ref)
    b=points[s[1]]
    return (float(a.y)-float(ref))*(float(b.x)-float(t))+(float(b.y)-float(ref))*(float(t)-float(a.x))>0

def pooling(menu,B,S,W):
    """Partial mixing. rho is same-quarter shorter-pool cash per long dollar."""
    points=[Point(i.name,i.g(W)/i.p,i.c/i.p)for i in menu]
    def target(h):
        return ((1-h)*(B.g(W)/B.p)+h*(S.g(W)/S.p),(1-h)*(B.c/B.p)+h*(S.c/S.p))
    lo,hi=bracket(lambda h:not quick(points,*target(h)))
    def test(h,positive):
        z=fit(points,*target(h))
        if positive:
            assert z.lower.a>0
        else:
            assert z.value is not None and z.value.b<0
        return z
    test(Z,True)
    z0=test(lo,True)
    z1=test(hi,False)
    test(ONE,False)
    return lo/(1-lo),hi/(1-hi),z0,z1

def grid(period):
    # For every semiannual maturity use a zero and the coupon stream of a par bond.
    # Their first coordinate is current dirty proceeds at the fitted spot curve.
    ans=[]
    a=d=c=Z
    for n in range(1,61):
        dt=advance(period.end,6*n)
        u=num((dt-period.end).days)/YEAR
        v=(-u*period.rate(u)).exp()
        a+=v
        d+=u*v
        c+=u*u*v
        assert 0<v.a<=v.b<Q
        z=Leg('Z%02d'%n,v,v,v,ONE,u,u*v,u*u*v,v,Z,(),ONE)
        p=1-v
        stream=Leg('U%02d'%n,p,p,p,Z,Z,p*d/a,p*c/a,p,2*p/a,(),ONE)
        ans.append((z,stream))
    return ans

def ratio(menu,B,W,extra):
    f=[Point(i.name,i.g(W)/i.p,i.c/i.p)for i in menu]
    target,ref=B.g(W)/B.p,B.c/B.p
    pure=[Point(s.name,s.g(W)/s.p,s.c/s.p)for z,s in extra]
    def issues(q):
        return [Point('H'+z.name[1:],(z.g(W)+q*s.g(W))/(z.p+q*s.p),(z.c+q*s.c)/(z.p+q*s.p))for z,s in extra]
    par=[Point('P'+x.key[1:],x.x,x.y)for x in issues(ONE)]
    def allpoints(q):
        return f+issues(q)+par
    lo,hi=bracket(lambda h:quick(allpoints(h),target,ref))
    z1=fit(allpoints(hi),target,ref)
    zp=fit(f+par+pure,target,ref)
    premium=fit(f+issues(num(".90"))+pure,target,ref)
    assert premium.lower.a>0
    assert z1.lower.a>0 and zp.lower.a>0
    z0=fit(allpoints(lo),target,ref)
    assert z0.value is not None and z0.value.b<0
    # Explicit finite-coupon witness at half par coupon.
    z2=fit(f+issues(num('.5')),target,ref)
    assert z2.value is not None and z2.value.b<0
    return lo,hi,z0,z1,zp,z2,premium