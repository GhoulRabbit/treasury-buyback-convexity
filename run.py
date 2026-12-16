"""Recompute the exhibits and verify the funding certificates with the Python library."""
from pathlib import Path
from collections import Counter
import argparse,csv,sys,json
from bounds import Q, num, up, down
from model import periods,GRID,Z,ONE,YEAR,rows
from geometry import Point,fit as linefit,robust,central,risk_drop,maturity_drop
from extensions import pooling,grid,ratio
from capacity import validate,SYSTEMS
from prepare import sha

ROOT=Path(__file__).resolve().parent
MODES=('D','W')
def v(x,n=9):
    return format(x,'.%df'%n)
def outcome(z):
    return v(z.value) if z.value is not None else 'outside'

def blank():
    return dict(
        inputs=['quarter lines face clean dirty carried low high stock wam D C PV coupon menu minFaceFall',
                []],
        frontier=['quarter metric minimum lambda intercept primal_cash_weights gap_if_outside min_drop ',
                  []],
        dual=['quarter metric claim lambda intercept lower_per_upper_cash',[]],
        shocks=['quarter metric bp slope intercept certified_lower',[]],
        capacity=['quarter system min_cap_low min_cap_high C_per_cash',[]],
        portfolios=['quarter system auction face scale_of_accepted',[]],
        pool=['quarter metric required_low required_high observed_ratio pooled_min feasible_mix slope_at_low intercept_at_low',[]],
        coupons=['quarter metric critical_low critical_high witness_at_low separating_lambda_high intercept_high par_or_higher half_coupon nine_tenths_or_higher',[]],
        curves=['quarter parallel_bp metric robust_lower central_minimum',[]],
        example=['quarter metric auction amount share coupon maturity cash_per_face D_per_cash C_per_cash G_per_cash',[]],
        comparisons=['quarter bp D_lower W_lower',[]],
        annual=['quarter lambda intercept coupon_floor central_per_cash central_millions',[]],
        twists=['quarter metric max_bp lambda intercept lower_bound',[]],
        diagram=['quarter label D C G',[]])

def check(out):
    if not __debug__: raise RuntimeError("Run with assertions enabled")
    if sys.version_info<(3,11): raise RuntimeError("Use Python 3.11 or later")
    assert out.resolve()!=ROOT and out.resolve()!=(ROOT/'data')
    out.mkdir(parents=True,exist_ok=True)
    info=json.loads((ROOT/'sources.json').read_text(encoding='utf8'))
    for f,h in info['frozen_csv_sha256'].items():
        assert sha(ROOT/'data'/f)==h,f
    bases=json.loads((ROOT/'bases.json').read_text(encoding='utf8'))
    tab=blank()
    def add(name,*record):
        assert len(record)==len(tab[name][0].split()),(name,record)
        tab[name][1].append(record)
    counts=Counter()
    face=dirty=clean=carried=Z
    ps=list(periods())
    for t in ps:
        name,F,W=t.label,t.stock,t.wam
        menu,B,A,S=t.trial()
        counts['long']+=len(t.long)
        counts['bills']+=sum(i.kind=='Bill' for i in t.menu)
        counts['issues']+=len(menu)
        counts['retired_before_end']+=sum(i.mat<=t.end for i in t.buys)
        face+=B.f
        cl=sum(q.clean*q.amount for q in t.long)
        di=sum((q.clean+q.accrued)*q.amount for q in t.long)
        dirty+=di
        clean+=cl
        carried+=B.p
        face_fall=B.f-B.hi/min((i.lo.lower for i in menu),key=lambda x:x.a)
        assert face_fall.a>0 and B.lo.a>0
        add('inputs',name,len(t.long),*(v(x) for x in (B.f,cl,di,B.p,B.lo,B.hi,F,W,B.d,B.c,B.pv,B.coupon)),
            len(menu),down(face_fall))
        synthetic=grid(t)
        if t.label=='2026Q3':
            for x in menu+[B]:
                add('diagram',name,x.name,v(x.d/x.p),v(x.c/x.p),v(x.g(t.wam)/x.p))
        l,r,g=robust(menu,B,None,[i.coupon for i in menu],B.coupon)
        assert g.a>num('.0052').b
        minimum=linefit([Point(i.name,i.d/i.p,i.coupon/i.p)for i in menu],B.d/B.p,B.coupon/B.p)
        add('annual',name,down(l,9),down(r,30),down(g,11),v(minimum.value),v(minimum.value*B.p*1000))
        # The sign of the moment polynomial determines the adverse yield tilt.
        for key,sz,w in [('D',5,None),('W',10,num(7))]:
            upm,upb,_,_=t.trial(sz,grid=())
            dnm,dnb,_,_=t.trial(-sz,grid=())
            if key=='D':
                l,r,g=robust(dnm,upb,w,[i.c for i in dnm],upb.c,num('50.25'))
                assert l.a>30*Q and g.a>num('.9').b
            else:
                l,r,g=robust(upm,dnb,w,[i.c for i in upm],dnb.c)
                assert g.a>num('3.5').b
            add('twists',name,key,sz,down(l,9),down(r,30),down(g))
        floors={}
        for key,w,wr,sl,claim in (('D',None,None,'50.25','10'),('W',W,num(7),'14.5','4.7')):
            fit=central(menu,B,w)
            if fit.value is None:
                assert key=='W' and name=='2024Q2'
            else:
                assert fit.lower.a>0
                counts['feasible_'+key]+=1
            if key=='W':
                dw,z=maturity_drop(menu,B,F,W)
                cost=dw*YEAR*24
                assert num('1.27').b<cost.a<cost.b<num('9.61').a
            else:
                z=risk_drop(menu,B)
                cost=z.value
                assert z.lower.a>num('.30').b
            add('frontier',name,key,outcome(fit),v(fit.lam),v(fit.intercept),fit.description(),
                v(fit.lower) if fit.value is None else '',v(cost))
            for k,lam in [('common',num(sl)),('adaptive',None)]:
                l,m,lb=robust(menu,B,wr,[i.c for i in menu],B.c,lam)
                assert lb.a>num(claim).b
                if k=='adaptive':assert lb.a>num('10.3' if key=='D' else '13.7').b
                add('dual',name,key,k,down(l,9),down(m,30),down(lb))
            # R''_h <= 375 C per leg on [-.03,.03]. The cell correction exceeds
            # 375 * (.005)^2 / 8. Retired convexity in h enters with the good sign.
            floors[key]=[]
            for j,bp in enumerate(GRID):
                ds=[i.res[j]-num('.0012')*i.c for i in menu]
                l,m,lb=robust(menu,B,wr,ds,B.res[j])
                assert lb.a>num('4.3' if key=='D' else '1.36').b
                floors[key].append(lb)
                add('shocks',name,key,bp,down(l,9),down(m,30),down(lb))
            for code,z0 in [(key,fit),(key+'drop',z)]:
                for label,share in z0.support:
                    i=next(x for x in menu if x.name==label)
                    old=next(x for x in t.menu if x.name==label)
                    add('example',name,code,label,v(share*B.p/i.p),v(share),v(old.coupon),str(old.mat),v(i.p),
                        v(i.d/i.p),v(i.c/i.p),v(i.g(W)/i.p))
            lo,hi,z0,z1=pooling(menu,B,S,w)
            pool=central(menu,A,w)
            assert pool.value is not None
            if pool.value.b<0: assert (S.p/B.p-hi).a>0
            else: assert pool.lower.a>0 and (lo-S.p/B.p).a>0
            if pool.value.b<0:counts['pool_'+key]+=1
            add('pool',name,key,down(lo,10),up(hi,10),v(S.p/B.p),outcome(pool),z1.description(),
                v(z0.lam,14),down(z0.intercept,14))
            a,b,zm,zp,par,half,premium=ratio(menu,B,w,synthetic)
            assert (b-a).b<Q//10**7 and (a-num('.5')).a>0 and (num('.9')-b).a>0
            add('coupons',name,key,down(a,10),up(b,10),zm.description(),v(zp.lam,14),
                down(zp.intercept,14),outcome(par),outcome(half),outcome(premium))
        for j,bp in enumerate(GRID):
            add('comparisons',name,bp,down(floors['D'][j]),down(floors['W'][j]))
        for sysid in SYSTEMS:
            ans=validate(t,menu,B,sysid,bases[name][sysid])
            if ans is None:
                add('capacity',name,sysid,'outside','','')
                continue
            counts['joint_'+sysid]+=1
            h,x,conv=ans
            add('capacity',name,sysid,down(h,10),up(h,10),v(conv))
            for leg,weight in zip(menu,x):
                if weight.a>0:add('portfolios',name,sysid,leg.name,v(weight,13),v(weight/leg.amount,13))
        # Independent base-curve shifts. No interpolation across these scenarios.
        for bp in (-200,-100,0,100,200):
            m,b,_,_=t.trial(bp,grid=()) if bp else (menu,B,A,S)
            for key,w,wr in [('D',None,None),('W',W,num(7))]:
                l,r,lb=robust(m,b,wr,[i.c for i in m],b.c)
                cost=central(m,b,w)
                add('curves',name,bp,key,down(lb),outcome(cost))
        print(name,'checked',len(menu),'auction terms',flush=True)
    assert (counts['long'],counts['issues'],counts['bills'],counts['retired_before_end'])==(301,817,603,3)
    assert (counts['pool_D'],counts['pool_W'])==(10,8)
    assert [counts['joint_'+k]for k in SYSTEMS]==[10,9,8,9,9,4]
    assert (face-num('108.255')).a==0==(face-num('108.255')).b
    for k,(header,records) in tab.items():
        with (out/(k+'.csv')).open('w',encoding='utf8',newline='')as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(header.split())
            w.writerows(records)
    summary=dict(counts=counts,amounts_USD_bn={k:v(x,12)for k,x in zip(('face','clean','dirty','carried'),(face,clean,dirty,carried))})
    (out/'summary.json').write_bytes((json.dumps(summary,indent=2,sort_keys=True)+'\n').encode())
    print('All checks passed.',summary)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    check(ap.parse_args().out)