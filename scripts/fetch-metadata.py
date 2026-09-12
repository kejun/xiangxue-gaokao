from pathlib import Path
import subprocess,time,concurrent.futures,re,sys
root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True);base='https://hudong.moe.gov.cn'
r=subprocess.run(['curl','-L','--max-time','30','-sS',base+'/robots.txt'],capture_output=True,text=True)
print('robots',r.stdout[:1000],flush=True)
if re.search(r'Disallow:\s*/\s*(?:\n|$)',r.stdout):raise SystemExit('robots denies root')
def get(page):
 p=root/f'meta-page{page}.html'
 if p.exists() and '<tr' in p.read_text():return page,'cached'
 for attempt in range(2):
  r=subprocess.run(['curl','-L','--max-time','35','-sS','-A','XiangxueDataAudit/1.1 (official public school list; 3s paced)','-w','\n%{http_code}',f'{base}/school/wcmdata/getDataIndex.jsp?listid=10000101&page={page}&keyword='],capture_output=True,text=True)
  body,_,status=r.stdout.rpartition('\n')
  if status in ['403','429']:raise RuntimeError('access or rate limit '+status)
  if status=='200' and '<tr' in body:p.write_text(body);return page,'ok'
  time.sleep(4)
 return page,'failed'
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
 jobs=[]
 for page in range(1,149):
  jobs.append(ex.submit(get,page));time.sleep(3)
  for j in jobs:
   if j.done() and not getattr(j,'reported',False):print(j.result(),flush=True);j.reported=True
 for j in jobs:
  if not getattr(j,'reported',False):print(j.result(),flush=True)

if any(j.result()[1]=='failed' for j in jobs):raise SystemExit('Incomplete source pages; rerun to resume failed pages before importing')
