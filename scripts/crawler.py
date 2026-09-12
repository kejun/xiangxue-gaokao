"""Low-frequency downloader. Requires explicit official URL list and a real project URL.
Use: python scripts/crawler.py source-list.json --project-url https://your-project.example
source-list.json: [{"url":"https://www.bjeea.cn/...", "filename":"groups.pdf"}]
"""
import argparse,json,time,urllib.request,urllib.error,urllib.parse,urllib.robotparser
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('sources');p.add_argument('--project-url',required=True);p.add_argument('--out',default='raw-data');a=p.parse_args();ua='XiangxueResearch/1.0 (+%s; noncommercial)'%a.project_url;out=Path(a.out);out.mkdir(exist_ok=True);robots={};last=0
def request(url):
 global last
 time.sleep(max(0,3-(time.monotonic()-last)));last=time.monotonic()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':ua}),timeout=30)as r:return r.read()
 except urllib.error.HTTPError as e:
  if e.code in [403,429]:raise SystemExit('访问限制或限流，已熔断停止：'+str(e.code))
  raise
for item in json.load(open(a.sources)):
 u=urllib.parse.urlparse(item['url']);host=u.hostname or '';assert u.scheme=='https' and (host.endswith('.bjeea.cn') or host=='www.bjeea.cn' or host=='gaokao.chsi.com.cn' or host.endswith('.edu.cn')),'仅接受官方公开来源'
 origin=u.scheme+'://'+u.netloc
 if origin not in robots:
  rp=urllib.robotparser.RobotFileParser()
  try:rp.parse(request(origin+'/robots.txt').decode().splitlines())
  except urllib.error.HTTPError as e:
   if e.code==404:rp.parse([])
   else:raise
  robots[origin]=rp
 if not robots[origin].can_fetch(ua,item['url']):raise SystemExit('robots 禁止抓取：'+item['url'])
 name=Path(item['filename']);assert name.name==str(name),'filename必须是文件名';b=request(item['url']);(out/name).write_bytes(b);print(name,len(b))
