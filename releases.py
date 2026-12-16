"""Optional independent reconciliation to the individual TreasuryDirect releases."""
import time,csv,sys,hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from decimal import Decimal as D
from urllib.request import urlopen,Request

def get_xml(cache,dt,f):
    path=cache/f
    if not path.exists():
        time.sleep(.7)
        problem=None
        for prefix in ('www.',''):
            url='https://'+prefix+'treasurydirect.gov/instit/annceresult/press/preanre/'+dt[:4]+'/'+f
            try:
                with urlopen(Request(url,headers={'User-Agent':'Public Treasury release comparison'}),timeout=18) as r:
                    content=r.read()
                ET.fromstring(content)
                path.write_bytes(content)
                break
            except Exception as exc: problem=exc
        if not path.exists(): raise RuntimeError(url,problem)
    return ET.parse(path).getroot(),hashlib.sha256(path.read_bytes()).hexdigest()

def compare(cache):
    cache.mkdir(exist_ok=True,parents=True)
    def rows(name):
        with (Path(__file__).resolve().parent/'data'/name).open(encoding='utf8')as f:
            return list(csv.DictReader(f))
    p=rows('purchases.csv')
    result=[]
    for o in rows('operations.csv'):
        if o['bucket'] not in ('10Y to 20Y','20Y to 30Y'): continue
        f=o['result_file']
        b,h=get_xml(cache,o['date'],f)
        assert b.findtext('settlementDT')==o['settlement'],(f,b.findtext('settlementDT'))
        assert D(b.findtext('totalParAmountAccepted'))==D(o['par_USD'])
        xml=[(z.findtext('maturityDate'),D(z.findtext('couponRate')),D(z.findtext('weightedAverageAcceptedPrice')),D(z.findtext('parAmountAccepted'))) for z in b.findall('securityDetails') if D(z.findtext('parAmountAccepted') or '0')>0]
        api=[(z['maturity'],D(z['coupon_pct']),D(z['price_per100']),D(z['par_USD'])) for z in p if z['operation']==o['id']]
        assert sorted(xml)==sorted(api),(f,xml[:1],api[:1])
        result.append((f,len(api),h))
        print(f,len(api),flush=True)
    assert len(result)==53 and sum(z[1] for z in result)==301
    with (cache/'checked.csv').open('w',encoding='utf8',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('file','positive_lines','sha256'))
        w.writerows(result)
    print('Verified 53 individual releases and 301 lines.')

if __name__=='__main__': compare(Path(sys.argv[1]))