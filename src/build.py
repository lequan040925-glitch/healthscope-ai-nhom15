"""Build a local teaching snapshot. No identifiers are written to the output."""
from pathlib import Path
import csv, collections, json, sys, datetime as dt, re, sqlite3
from zoneinfo import ZoneInfo
from decimal import Decimal
BASE=Path(__file__).resolve().parents[1]
P=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else BASE.parent
S=P/'10k_synthea_covid19_csv'/'10k_synthea_covid19_csv'
NY=ZoneInfo('America/New_York')
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
def require(ok, msg):
    if not ok: raise ValueError(msg)
def money(val):
    x=Decimal(val)*100
    require(x==int(x),'Unexpected precision')
    return int(x)
def cleanlabel(s):
    return ' '.join(s.split()).strip()
def main():
    org={r['Id']:cleanlabel(r['NAME']) for r in read(S/'organizations.csv')}
    geo={r['Id']:r['COUNTY'] for r in read(S/'patients.csv')}
    ref=list(read(P/'Dot_3_Quan/Ban_giao_v3/Du_lieu_doi_chieu/Theo_ngay.csv'))
    weather={}; vm=collections.Counter()
    for r in read(P/'Ban_Giao_Dot2_Quan/04_Du_Lieu_Sach_PowerBI/vw_d5_weather_clinical_impact.csv'):
        k=r['obs_date'],r['county_name']
        require(k not in weather,'Duplicate county-day')
        weather[k]=(float(r['temp_mean_c']),float(r['snowfall_cm']))
        vm[k]=int(Decimal(r['emergency_encounters'])+Decimal(r['inpatient_encounters']))
    start=dt.date(2018,1,1)
    dates=[(start+dt.timedelta(days=i)).isoformat() for i in range(851)]
    require([x['ngay'] for x in ref]==dates and len(weather)==11914,'Invalid scope')
    require(all(sum(key[0]==d for key in weather)==14 for d in dates),'Incomplete county-day')
    db=sqlite3.connect(':memory:')
    db.executescript((BASE/'src'/'queries.sql').read_text('utf8').split('-- REPORT QUERIES')[0])
    db.executemany('INSERT INTO calendar VALUES (?)',[(d,) for d in dates])
    data=[]
    for r in read(S/'encounters.csv'):
        if not '2018'<=r['START'][:4]<='2020':continue
        t=dt.datetime.fromisoformat(r['START'].replace('Z','+00:00'))
        require(t.tzinfo is not None,'Missing timezone')
        d=t.astimezone(NY).date().isoformat()
        if not dates[0]<=d<=dates[-1]:continue
        kind=r['ENCOUNTERCLASS']
        acute=int(kind in {'inpatient','urgentcare','emergency'})
        cov=int('covid' in (r['DESCRIPTION']+' '+r['REASONDESCRIPTION']).lower())
        data.append((r['Id'],d,r['PATIENT'],r['ORGANIZATION'],geo[r['PATIENT']],kind,acute,cov,
                     money(r['TOTAL_CLAIM_COST']),money(r['PAYER_COVERAGE'])))
    db.executemany('INSERT INTO encounter VALUES (?,?,?,?,?,?,?,?,?,?)',data)
    db.row_factory=sqlite3.Row
    rows=[dict(r) for r in db.execute('SELECT * FROM day_card ORDER BY day')]
    check=collections.Counter({(r[0],r[1]):r[2] for r in db.execute('SELECT day,county,count(*) FROM encounter WHERE acute=1 GROUP BY day,county')})
    require(check==vm,'D5 county mismatch')
    for a,b in zip(rows,ref):
        for col,src in [('total','tong_luot'),('n','tiep_nhan'),('ip','noi_tru'),('cov','covid'),('both','giao_tiep_nhan_covid')]:
            require(a[col]==int(b[src]),str((a['day'],col,a[col],b[src])))
        a.update(hohap=int(b['ho_hap']),h=[],g=[])
    idx={a['day']:a for a in rows}
    for d,k,n in db.execute('SELECT day,org,count(*) AS n FROM encounter WHERE acute=1 GROUP BY day,org ORDER BY day,n DESC,org'):
        if len(idx[d]['h'])<3:idx[d]['h'].append([org[k],n])
    for d,k,n in db.execute('SELECT day,county,count(*) AS n FROM encounter WHERE acute=1 GROUP BY day,county ORDER BY day,n DESC,county'):
        if len(idx[d]['g'])<3:idx[d]['g'].append([k.removesuffix(' County'),n,*weather[d,k]])
    require(sum(a['total'] for a in rows)==57735 and sum(a['n'] for a in rows)==7754,'Totals mismatch')
    peak=max(rows,key=lambda a:a['n'])
    require([peak[k] for k in ['n','total','people','sites','cov','both','claim','paid']]==[172,941,171,67,162,161,2211218,985904],'Peak mismatch')
    js=json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    html=(BASE/'src'/'demo.template.html').read_text('utf8').replace('/*SNAPSHOT*/[]',js)
    (BASE/'01_Demo_HealthScope.html').write_text(html,'utf8')
    db.close()
    print('Matched 851 days and 11,914 county-days. Peak',peak)
if __name__=='__main__':main()
