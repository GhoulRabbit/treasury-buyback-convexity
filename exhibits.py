"""Generate LaTeX table bodies and the exact coordinates of the drawing."""
from pathlib import Path
import csv,sys
from collections import Counter
from decimal import Decimal as E
from prepare import quarter,LONG

ROOT=Path(__file__).resolve().parent
def generate(data,output):
    def load(name):return list(csv.DictReader((data/(name+'.csv')).open(encoding='utf8')))
    def two(name,keys):
        return {tuple(row[k]for k in keys.split()):row for row in load(name)}
    def a(q,k,n=2,m=1):return f'{E(q[k])*m:.{n}f}'if q[k]!='outside'else r'\textit{n.f.}'
    def pair(data,key,place=None):
        return [data[key,s,place] if place else data[key,s] for s in ('D','W')]
    def row(v):
        return ' & '.join(map(str,v))+r' \\'
    def command(name,vals):
        return '\\newcommand{\\'+name+'}{%\n'+'\n'.join(vals)+'%\n}\n'
    quantities=load('inputs')
    f=two('frontier','quarter metric')
    d=two('dual','quarter metric claim')
    a0=two('annual','quarter')
    k=two('capacity','quarter system')
    q=two('coupons','quarter metric')
    r=two('pool','quarter metric')
    stress=load('curves')
    ops=list(csv.DictReader((ROOT/'data/operations.csv').open(encoding='utf8')))
    def period(t): return t[:4]+'Q'+str(int(t[5:7])//3)
    n=Counter(period(quarter(b['settlement']))for b in ops if b['bucket'] in LONG)
    sample=[];price=[];capacity=[];mix=[];margin=[];shifts=[]
    for b in quantities:
        t=b['quarter']
        sample.append(row([t,n[t],b['lines'],a(b,'face',3),a(b,'dirty',3),a(b,'carried',3),a(b,'stock',2,E('.001')),a(b,'wam',3),b['menu']]))
        x,y=pair(f,t)
        price.append(row([t,a(x,'minimum'),a(y,'minimum'),a(x,'min_drop',3),a(y,'min_drop',2),a(a0[t,],'central_millions',1)]))
        capacity.append(row([t]+[a(k[t,id],'min_cap_low',2,100)for id in ('D','W','DW','DV','WV','DWV')]))
        p,w=pair(r,t)
        c,j=pair(q,t)
        mix.append(row([t,a(p,'required_low',3),a(w,'required_low',3),a(p,'observed_ratio',3),a(p,'pooled_min'),a(w,'pooled_min'),a(c,'critical_low',3),a(j,'critical_low',3)]))
        s,h=pair(d,t,'adaptive')
        g,u=pair(d,t,'common')
        margin.append(row([t,a(g,'lower_per_upper_cash'),a(u,'lower_per_upper_cash'),a(s,'lambda'),a(s,'lower_per_upper_cash'),a(h,'lambda'),a(h,'lower_per_upper_cash'),a(a0[t,],'coupon_floor',1,10000)]))
    for step in (-200,-100,0,100,200):
        v=[f'{step:+d}' if step else 0]
        for name in ('D','W'):
            sel=[z for z in stress if z['metric']==name and int(z['parallel_bp'])==step]
            y=[E(z['central_minimum'])for z in sel if z['central_minimum']!='outside']
            v+=[format(min(y),'.2f'),sum(i>0 for i in y),len(y)]
        shifts.append(row(v))
    draw=[]
    diag={i['label']:i for i in load('diagram')}
    def x(i):return float(diag[i]['D'])
    def y(i):return float(diag[i]['C'])
    def at(u,v):return f'({(u-11)*3.8:.5f},{(v-155)*.032:.5f})'
    draw.append(r'\draw[thin] (0,5.6) -- (0,0) -- (12.54,0);')
    for i in (11,11.5,12,12.5,13,13.5,14):
        draw.append(r'\draw '+at(i,155)+r' -- ++(0,-.08) node[below] {'+str(i)+'};')
    for i in (160,200,240,280,320):
        draw.append(r'\draw '+at(11,i)+r' -- ++(-.08,0) node[left] {'+str(i)+'};')
    draw.append(r'\node at (6.25,-.9) {First discounted moment per dollar (years)};')
    draw.append(r'\node[rotate=90] at (-1.23,2.8) {Convexity per dollar (years$^2$)};')
    lo,hi='A0805','A0801'
    slope=(y(hi)-y(lo))/(x(hi)-x(lo))
    def line(v):return y(lo)+slope*(v-x(lo))
    for a1,b1,style in [(11.2,x(lo),'thin,dashed'),(x(lo),x(hi),'thick'),(x(hi),14.22,'thin,dashed')]:
        draw.append(r'\draw['+style+'] '+at(a1,line(a1))+' -- '+at(b1,line(b1))+';')
    for label in diag:
        if x(label)<11 or label=='retired':continue
        xy=at(x(label),y(label))
        if label in (lo,hi):
            draw.append(r'\fill '+xy+' circle (2pt);')
        else:draw.append(r'\draw[fill=white] '+xy+' circle (1.8pt);')
    draw.append(r'\node[below right,inner sep=2pt] at '+at(x(lo),y(lo))+' {2046};')
    draw.append(r'\node[below right,inner sep=2pt] at '+at(x(hi),y(hi))+' {2056};')
    u=x('retired')
    draw.append(r'\draw[<->] '+at(u,y('retired')+1.8)+' -- '+at(u,line(u)-1.6)+r' node[midway,right] {22.30};')
    draw.append(r'\draw[fill=white] '+at(u,line(u))+' circle (1.55pt);')
    draw.append(r'\fill '+at(u,y('retired'))+r' ++(-.06,-.06) rectangle ++(.12,.12);')
    draw.append(r'\node[below] at '+at(u,y('retired')-2)+' {Retired basket};')
    text='% Generated from the certified outputs.\n'
    for name,vals in [('SampleRows',sample),('PriceRows',price),('CapRows',capacity),('MixRows',mix),('MarginRows',margin),('CurveRows',shifts),('SupportFig',draw)]:
        text+=command(name,vals)
    output.write_bytes(text.encode())

if __name__=='__main__':
    generate(Path(sys.argv[1]),Path(sys.argv[2]))