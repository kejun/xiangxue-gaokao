"""Parse downloaded BJEea HTML/PDF files by coordinates. No invented rows."""
import re,json,sys,html,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
src=Path(sys.argv[1]);out=Path(__file__).resolve().parents[1]/'public/data';out.mkdir(parents=True,exist_ok=True)
date='2026-09-12'
urls={'groups2024':'https://www.bjeea.cn/html/gkgz/tzgg/2024/0720/85632.html','groups2025':'https://www.bjeea.cn/html/gkgz/tzgg/2025/0720/87252.html','groups2026':'https://www.bjeea.cn/html/gkgz/tzgg/2026/0720/88283.html','rank2024':'https://www.bjeea.cn/html/gkgz/fujian/2024/0625/85432.html','rank2025':'https://www.bjeea.cn/html/gkgz/tzgg/2025/0625/87165.html','rank2026':'https://www.bjeea.cn/html/gkgz/tzgg/2026/0624/88238.html'}
def prov(key):return dict(source_url=urls[key],crawl_date=date)
def cells(path):
 s=path.read_text();return [[html.unescape(re.sub('<[^>]*>','',c)).strip() for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>',r,re.S|re.I)] for r in re.findall(r'<tr\b[^>]*>(.*?)</tr>',s,re.S|re.I)]
def pages(key):
 path=src/(key+'.xml')
 if not path.exists():subprocess.run(['pdftotext','-bbox',str(src/(key+'.pdf')),str(path)],check=True)
 root=ET.parse(path);return [[dict(t=w.text or '',x=float(w.attrib['xMin']),y=float(w.attrib['yMin'])) for w in p] for p in root.findall('.//{*}page')]
ranks=[]
for year in [2024,2025,2026]:
 key=f'rank{year}'
 if year==2024:
  for c in cells(src/(key+'.html')):
   if len(c)==3 and all(x.isdigit() for x in c):ranks.append(dict(year=year,score=int(c[0]),count=int(c[1]),rank_cum=int(c[2]),**prov(key)))
 else:
  for words in pages(key):
   for w in words:
    if 100<w['x']<190 and w['t'].isdigit() and len(w['t'])==3:
     row=[z for z in words if abs(z['y']-w['y'])<2 and z['t'].isdigit()];cnt=[z for z in row if 240<z['x']<340];cum=[z for z in row if 390<z['x']<500]
     if len(cnt)==len(cum)==1:ranks.append(dict(year=year,score=int(w['t']),count=int(cnt[0]['t']),rank_cum=int(cum[0]['t']),**prov(key)))
rankmap={(r['year'],r['score']):r['rank_cum'] for r in ranks};records=[];unparsed=[]
for year in [2024,2025,2026]:
 key=f'groups{year}'
 if year==2024:
  for c in cells(src/(key+'.html')):
   if len(c)>=6 and c[0].isdigit() and re.fullmatch(r'\d{4}',c[1]):
    if c[5].isdigit():records.append(dict(year=year,school_id=c[1],school=c[2],code=c[3],name=c[4],score=int(c[5]),**prov(key)))
 else:
  for page_no,words in enumerate(pages(key)):
   # Anchor each row to the school code. Wrapped names are bounded by neighboring row midpoints.
   anchors=sorted([w for w in words if 45<w['x']<85 and re.fullmatch(r'\d{4}',w['t'])],key=lambda w:w['y'])
   for i,a in enumerate(anchors):
    lo=(anchors[i-1]['y']+a['y'])/2 if i else a['y']-14;hi=(a['y']+anchors[i+1]['y'])/2 if i+1<len(anchors) else a['y']+14
    row=sorted([w for w in words if lo<=w['y']<hi],key=lambda w:(round(w['y']/3),w['x']))
    school=''.join(w['t'] for w in row if 80<w['x']<202 and not w['t'] in ['北','京','教','育','考','试','院'])
    code=[w['t'] for w in row if 200<w['x']<222 and re.fullmatch(r'\d{2}',w['t'])]
    name=''.join(w['t'] for w in row if 220<w['x']<330 and w['t'] not in ['北','京','教','育','考','试','院'])
    score=[w['t'] for w in row if 330<w['x']<365 and re.fullmatch(r'\d{3}',w['t'])]
    if len(code)==len(score)==1:records.append(dict(year=year,school_id=a['t'],school=school,code=code[0],name=name,score=int(score[0]),**prov(key)))
    else:unparsed.append([key,page_no+1,a['t'],code,score])
prefix={'10':'北京','11':'北京','12':'天津','13':'河北','14':'山西','15':'内蒙古','21':'辽宁','22':'吉林','23':'黑龙江','31':'上海','32':'江苏','33':'浙江','34':'安徽','35':'福建','36':'江西','37':'山东','41':'河南','42':'湖北','43':'湖南','44':'广东','45':'广西','46':'海南','50':'重庆','51':'四川','52':'贵州','53':'云南','54':'西藏','61':'陕西','62':'甘肃','63':'青海','64':'宁夏','65':'新疆','71':'台湾','81':'香港','82':'澳门','03':'江苏','04':'湖南'}
schools={};groups=[]
for r in records:
 if r['year']==2026:schools[r['school_id']]=dict(id=r['school_id'],name=r['school'],province=prefix.get(r['school_id'][:2],'待核对'),city='待核对',tags=[],nature='待核对',department='待核对',**prov('groups2026'))
for r in records:
 if r['year']!=2026:continue
 # Subject/cooperation changes break historic matching even when group codes remain identical.
 history=[x for x in records if x['school_id']==r['school_id'] and x['code']==r['code'] and x['name']==r['name']]
 subjects=[s for s in ['物理','化学','生物','政治','历史','地理'] if s in r['name']]
 groups.append(dict(id=r['school_id']+'-'+r['code'],school_id=r['school_id'],code=r['code'],name=r['name'],subjects=subjects,relation='any' if '或' in r['name'] else 'all',history=[dict(year=x['year'],score=x['score'],rank=rankmap.get((x['year'],x['score'])),source_url=x['source_url'],crawl_date=date)for x in sorted(history,key=lambda x:x['year'])],majors=[],plan_verified=False,rules_verified=False,comparable=False,**prov('groups2026')))
data=dict(years=[2024,2025,2026],schools=list(schools.values()),groups=groups,ranks=ranks)
(out/'core.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
report={'version':'2026.09.12','crawl_date':date,'years':data['years'],'schools':len(schools),'groups':len(groups),'official_records_by_year':{str(y):sum(r['year']==y for r in records)for y in data['years']},'rank_rows_by_year':{str(y):sum(r['year']==y for r in ranks)for y in data['years']},'three_year_groups':sum(len(g['history'])==3 for g in groups),'plans_verified':0,'rules_verified':0,'coverage_rate':None,'coverage_note':'已解析官方普通批投档表；全国在京招生计划总量尚未核对，不能声称覆盖率达90%。','sources':urls,'unparsed':unparsed,'limitations':['2027招生计划及选科变更未核验','同代码组内专业构成跨年未逐组核验','组线位次由该年一分一段累计人数推导，不是同分考生精确排位','保研率、院校标签、分专业录取分及章程限制待取得']}
(out/'data-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in report.items()if k not in ['sources','limitations']},ensure_ascii=False))
