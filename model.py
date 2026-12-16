"""Contractual schedules, Treasury extract, spot curve, moments and shock kernels."""
from dataclasses import dataclass
from datetime import date
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from calendar import monthrange
import csv
from bounds import I,num,Q
from prepare import LONG, PARAM, quarter

RAW=Path(__file__).resolve().parent/'data'
Z=num(0)
ONE=num(1)
YEAR=num('365.25')
GRID=tuple(range(-300,301,50))
EPS=num('0.0000051')
DATE=date.fromisoformat

def rows(f):
    with (RAW/(f+'.csv')).open(encoding='utf8',newline='') as stream:
        return list(csv.DictReader(stream))

def advance(t,j):
    y,m=divmod(12*t.year+t.month-1+j,12)
    m+=1
    if t.day==monthrange(t.year,t.month)[1]:
        return date(y,m,monthrange(y,m)[1])
    assert t.day<=28
    return date(y,m,t.day)

@lru_cache(None)
def schedule(maturity,settle):
    assert settle<maturity
    u=maturity
    ds=[]
    while u>settle:
        ds.append(u)
        u=advance(u,-6)
    return u,tuple(reversed(ds))

@dataclass
class Item:
    name: str
    settle: date
    mat: date
    coupon: I
    clean: I
    accrued: I
    amount: I
    kind: str

def entry(z,op,i):
    if op is not None:
        dt=DATE(op['settlement'])
        tag=op['id']+'-'+str(i)
        amt=num(z['par_USD'])/10**9
        kind='long' if op['bucket'] in LONG else 'other'
    else:
        dt=DATE(z['issue'])
        tag=z['id']
        amt=(num(z['total_USD'])-num(z['soma_USD']))/10**9
        kind=z['type']
    c=num(z['coupon_pct'])/100
    m=DATE(z['maturity'])
    assert dt<m and amt.a>0
    l,ds=(dt,(m,)) if kind=="Bill" else schedule(m,dt)
    a=c*(dt-l).days/(2*(ds[0]-l).days)
    if op is None:
        reported=num(z['accrued_per1000'])/1000
        err=a-reported
        assert -num('0.000000005').a<=err.a<=err.b<=num('0.000000005').a
        a=reported
    return Item(tag,dt,m,c,num(z['price_per100'])/100,a,amt,kind)

def curve(row):
    b0,b1,b2,b3,t1,t2=map(lambda k:num(row[k]),PARAM)
    assert t1.a>0 and t2.a>0
    def rate(t):
        v,w=t/t1,t/t2
        x,y=(-v).exp(),(-w).exp()
        p=(1-x)/v
        return (b0+b1*p+b2*(p-x)+b3*((1-y)/w-y))/100
    for i in range(1,31):
        e=rate(num(i))*100-num(row['SVENY%02d'%i])
        assert max(abs(e.a),abs(e.b))<=num('.000051').a
    return rate

@dataclass
class Leg:
    name: str
    p: I
    lo: I
    hi: I
    f: I
    a: I
    d: I
    c: I
    pv: I
    coupon: I
    res: tuple
    amount: I

    def g(self,W):
        return self.d if W is None else self.a-W*self.f

def total(legs):
    def component(k):
        return sum((getattr(i,k)*i.amount for i in legs),Z)
    return Leg('retired',*(component(k) for k in 'p lo hi f a d c pv coupon'.split()),
               tuple(sum((i.res[j]*i.amount for i in legs),Z) for j in range(len(legs[0].res))),ONE)

def projection(t,rate,shift_bp=0,grid=GRID):
    @lru_cache(None)
    def kernel(dt):
        x=num((dt-t).days)/YEAR
        assert 0<x.a<=x.b<=30*Q
        v=(-(rate(x)+num(shift_bp)/10000)*x).exp()
        def rem(bp):
            if not bp: return x*x
            h=num(bp)/10000
            return 2*((-h*x).exp()-1+h*x)/(h*h)
        return (v,v*x,v*x*x)+tuple(v*rem(b) for b in grid)

    def one(q):
        c=q.coupon
        # Net proceeds accumulated to t, after servicing any interim payment.
        dirty=q.clean+q.accrued
        wait=num((t-q.settle).days)/YEAR
        assert wait.a>=0
        p=dirty*(wait/25).exp()
        lo=dirty-EPS
        hi=(dirty+EPS)*(wait*2/25).exp()
        v=[Z]*(3+len(grid))
        for dt in ((q.mat,) if q.kind=="Bill" else schedule(q.mat,q.settle)[1]):
            cash=c/2+int(q.mat==dt)
            if not cash.b: continue
            if dt<=t:
                age=num((t-dt).days)/YEAR
                p-=cash*(age/25).exp()
                lo-=cash*(age*2/25).exp()
                hi-=cash
            else:
                v=[a+cash*b for a,b in zip(v,kernel(dt))]
        assert lo.b<p.a and p.b<hi.a
        f=num(int(q.mat>t))
        return Leg(q.name,p,lo,hi,f,num(max((q.mat-t).days,0))/YEAR,v[1],v[2],v[0],c*f,tuple(v[3:]),q.amount)
    return one

@dataclass
class Period:
    end: date
    label: str
    stock: I
    wam: I
    rate: object
    menu: list
    buys: list
    long: list
    def trial(self,bp=0,grid=GRID):
        fn=projection(self.end,self.rate,bp,grid)
        m=list(map(fn,self.menu))
        l=list(map(fn,self.long))
        q=list(map(fn,(i for i in self.buys if i.kind!='long')))
        assert all(x.lo.a>0 for x in m+l)
        return m,total(l),total(l+q),total(q)

def periods():
    ops={q['id']:q for q in rows('operations')}
    n=defaultdict(int)
    b=defaultdict(list)
    cash=defaultdict(int)
    for z in rows('purchases'):
        k=z['operation']
        n[k]+=1
        cash[k]+=int(z['par_USD'])
        q=entry(z,ops[k],n[k])
        b[quarter(q.settle.isoformat())].append(q)
    assert len(ops)==102 and sum(n.values())==753
    for k,z in ops.items():
        assert n[k]==int(z['lines']) and num(z['par_USD']).a==Q*cash[k]
    menus=defaultdict(list)
    for z in rows('auctions'):
        menus[quarter(z['issue'])].append(entry(z,None,0))
    stocks=defaultdict(list)
    control=defaultdict(int)
    for z in rows('stock'):
        t=z['quarter']
        v=num(z['outstanding_USD_million'])/1000
        stocks[t].append((v,DATE(z['maturity'])))
        control[t,z['class']]+=v
    for z in rows('stock_controls'):
        dif=control[z['quarter'],z['class']]*1000-num(z['reported_USD_million'])
        assert max(abs(dif.a),abs(dif.b))<Q//10000
    curves={r['quarter']:r for r in rows('curve')}
    assert set(stocks)==set(curves)==set(menus)==set(b) and len(curves)==10
    for t in sorted(stocks):
        dt=DATE(t)
        F=sum((v for v,m in stocks[t]),Z)
        W=sum((v*(m-dt).days for v,m in stocks[t]),Z)/YEAR/F
        L=[q for q in b[t] if q.kind=='long']
        assert 5*Q<W.a<W.b<7*Q and all(q.mat>dt for q in L)
        yield Period(dt,str(dt.year)+'Q'+str(dt.month//3),F,W,curve(curves[t]),menus[t],b[t],L)
