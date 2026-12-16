"""Rebuild the analytic extract from the source files. Python 3.12, no dependencies."""
from __future__ import annotations
import argparse, csv, hashlib, io, json
from pathlib import Path
from datetime import date
from decimal import Decimal as D
from urllib.request import urlopen, Request
from collections import defaultdict, Counter
from calendar import monthrange

ROOT = Path(__file__).resolve().parent
BEGIN, END = '2024-04-01', '2026-09-30'
LONG = {'10Y to 20Y', '20Y to 30Y'}
PARAM = 'BETA0 BETA1 BETA2 BETA3 TAU1 TAU2'.split()

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def quarter(dt):
    t = date.fromisoformat(dt)
    m = 3 * ((t.month + 2)//3)
    return date(t.year, m, monthrange(t.year,m)[1]).isoformat()

def write(path, fields, rows):
    with path.open('w', encoding='utf8', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(fields.split())
        writer.writerows(rows)

def extract(source, output):
    def get(name):
        j = json.loads((source/(name+'.full.json')).read_bytes())
        assert len(j['data']) == j['meta']['total-count']
        return j['data']

    output.mkdir(parents=True, exist_ok=True)
    ops = {}
    def key(z):
        return z['operation_date'],z['operation_start_time_est']
    for z in get('buybacks_operations'):
        if not BEGIN <= z['settlement_date'] <= END: continue
        if z['operation_type']!='Liquidity Support' or z['security_type']!='Nominal Coupons': continue
        if z['total_par_amt_accepted']=='null': continue
        assert key(z) not in ops
        ops[key(z)] = z
    buys = defaultdict(list)
    for z in get('buybacks_security_details'):
        if key(z) not in ops: continue
        a = D(z['par_amt_accepted'])
        if not a: continue
        assert a>0 and a==int(a)
        buys[key(z)].append((z['maturity_date'],z['coupon_rate_pct'],z['weighted_avg_accepted_price'],int(a)))
    rows,blocks = [],[]
    for i,k in enumerate(sorted(ops),1):
        z = ops[k]
        pieces = sorted(buys[k])
        assert sum(s[3] for s in pieces)==D(z['total_par_amt_accepted'])
        assert len(pieces)==int(z['nbr_issues_accepted'])
        name = 'O%03d'%i
        rows.append([name,*k,z['settlement_date'],z['maturity_bucket'],len(pieces),
                     z['total_par_amt_accepted'],z['results_xml']])
        blocks.extend([[name,*s] for s in pieces])
    write(output/'operations.csv','id date start_ET settlement bucket lines par_USD result_file',rows)
    write(output/'purchases.csv','operation maturity coupon_pct price_per100 par_USD',blocks)
    menu = []
    for z in get('auctions_query'):
        dt = z['issue_date']
        if not BEGIN<=dt<=END: continue
        typ = z['security_type']
        if typ=='Bill':
            if z['maturity_date']<=quarter(dt): continue
            rate,a = '0','0'
        elif typ in ('Note','Bond') and z['inflation_index_security']=='No' and z['floating_rate']=='No':
            rate,a = z['int_rate'],z['accrued_int_per1000']
            if a=='null':
                assert dt==z['dated_date']
                a = '0'
        else: continue
        p = z['price_per100']
        assert D(p)>0 and D(rate)>=0 and D(a)>=0
        assert D(z['total_accepted'])-D(z['soma_accepted']) == sum(D(z[k]) for k in
            ('comp_accepted','noncomp_accepted','fima_noncomp_accepted'))
        menu.append([dt,z['maturity_date'],z['auction_date'],typ,z['security_term'],rate,p,a,
                     z['total_accepted'],z['soma_accepted']])
    rows = [['A%04d'%i,*z] for i,z in enumerate(sorted(menu),1)]
    write(output/'auctions.csv','id issue maturity auction type term coupon_pct price_per100 accrued_per1000 total_USD soma_USD',rows)
    # Unmatured balances. Reopenings share a single outstanding amount.
    fields = {'Bills Maturity Value':'Total Unmatured Treasury Bills','Notes':'Total Unmatured Treasury Notes',
              'Bonds':'Total Unmatured Treasury Bonds','Inflation-Protected Securities':'Total Treasury TIPS',
              'Floating Rate Notes':'Total Treasury Floating Rate Notes'}
    bal,control,seen = defaultdict(D),{},set()
    for z in get('stock'):
        t,sec,m = z['record_date'],z['security_class1_desc'],z['maturity_date']
        if sec not in fields: continue
        if m=='null':
            if z['security_class2_desc']==fields[sec]:
                assert (t,sec) not in control
                control[t,sec]=D(z['outstanding_amt'])
            continue
        if z['outstanding_amt']=='null': continue
        k=t,z['security_class2_desc']
        assert k not in seen and m>t
        seen.add(k)
        bal[t,sec,m]+=D(z['outstanding_amt'])
    totals = defaultdict(D)
    for (t,sec,m),v in bal.items(): totals[t,sec]+=v
    assert totals.keys()==control.keys() and len(control)==50
    assert max(abs(totals[k]-v) for k,v in control.items()) < D('.0001')
    write(output/'stock.csv','quarter class maturity outstanding_USD_million',
          [[*k,v] for k,v in sorted(bal.items())])
    write(output/'stock_controls.csv','quarter class reported_USD_million',
          [[*k,v] for k,v in sorted(control.items())])
    raw=(source/'gsw.csv').read_text(encoding='utf-8-sig')
    rows=csv.DictReader(io.StringIO(raw[raw.index('Date,'):]))
    z={r['Date']:r for r in rows if BEGIN<=r['Date']<=END and r['SVENY01']!='NA'}
    sample=[]
    rates=['SVENY%02d'%n for n in range(1,31)]
    for t in sorted({t for t,s in totals}):
        last=max(d for d in z if d<=t)
        assert 0<=(date.fromisoformat(t)-date.fromisoformat(last)).days<=4
        sample.append([t,last]+[z[last][k] for k in PARAM+rates])
    write(output/'curve.csv','quarter asof '+' '.join(PARAM+rates),sample)
    print(len(ops),'completed operations,',len(blocks),'positive lines,',len(menu),'auction terms,',len(seen),'outstanding balances')
    for f in sorted(output.glob('*.csv')):
        print(f.name,sha(f))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path,help='raw file directory')
    ap.add_argument('output',type=Path,help='new extract directory')
    ap.add_argument('--fetch',action='store_true',help='download missing public files')
    args=ap.parse_args()
    assert __debug__
    assert args.output.resolve()!=(ROOT/'data').resolve()
    if args.fetch:
        args.source.mkdir(parents=True,exist_ok=True)
        for z in json.loads((ROOT/'sources.json').read_text(encoding='utf8'))['files']:
            f=args.source/z['name']
            if not f.exists():
                with urlopen(Request(z['url'],headers={'User-Agent':'US Treasury funding research'}),timeout=160) as response:
                    f.write_bytes(response.read())
            if sha(f)!=z['sha256']:
                print(f.name,'different raw vintage, compare analytic hashes')
    extract(args.source,args.output)
    for f in sorted(args.output.glob('*.csv')):
        assert sha(f)==sha(ROOT/'data'/f.name),f.name+' has changed'

if __name__=='__main__':
    main()