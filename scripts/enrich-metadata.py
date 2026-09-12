"""Import verified Ministry of Education school metadata and project lists.
Usage: python scripts/enrich-metadata.py SOURCE_DIRECTORY
Only exact normalized names or documented aliases are joined; never fuzzy match.
"""
from pathlib import Path
import json,re,html,sys
root=Path(sys.argv[1]);out=Path(__file__).resolve().parents[1]/'public/data'
def normal(s):return re.sub(r'\s+','',s).replace('（','(').replace('）',')')
def cells(text):
 return [[html.unescape(re.sub('<[^>]*>','',c)).strip() for c in re.findall(r'<td\b[^>]*>(.*?)</td>',r,re.S|re.I)] for r in re.findall(r'<tr\b[^>]*>(.*?)</tr>',text,re.S|re.I)]
data=json.loads((out/'core.json').read_text());registry={};allrows=[]
for p in sorted(root.glob('meta-page*.html')):
 for c in cells(p.read_text()):
  if len(c)==7 and c[0].isdigit() and re.fullmatch(r'\d{10}',c[2]):
   assert c[2] not in {r[2] for r in allrows},'Duplicate metadata row '+c[2]
   allrows.append(c);registry[normal(c[1])]=c
assert len(allrows)==2952,'Incomplete 2026 registry: expected 2952 rows, got '+str(len(allrows))
# Keep a compact factual source snapshot for repeatable audit after the remote list changes.
if len(allrows)==2952:
 reference=out.parents[1]/'data/reference';reference.mkdir(parents=True,exist_ok=True)
 (reference/'moe-school-register-2026.json').write_text(json.dumps({'source_url':'https://hudong.moe.gov.cn/qggxmd/','crawl_date':'2026-09-12','columns':['序号','学校名称','学校标识码','主管部门','所在地','办学层次','备注'],'rows':sorted(allrows,key=lambda r:int(r[0]))},ensure_ascii=False,separators=(',',':')))
# Explicit institutional aliases. Regional/campus admission codes remain separate.
aliases={'华北电力大学(北京)':'华北电力大学','北京大学医学部':'北京大学'}
branch_aliases={'北京师范大学(珠海校区)':'北京师范大学','北京信息科技大学(张家口校区)':'北京信息科技大学','北京联合大学(京津冀职教改革项目)':'北京联合大学','北京信息科技大学(京津冀职教改革项目)':'北京信息科技大学','北京工商大学(京津冀职教改革项目)':'北京工商大学','华北电力大学(保定)':'华北电力大学','东北大学秦皇岛分校':'东北大学','大连理工大学(盘锦校区)':'大连理工大学','上海交通大学医学院':'上海交通大学','复旦大学医学院':'复旦大学','浙江大学医学院':'浙江大学','山东大学威海分校':'山东大学','哈尔滨工业大学(威海)':'哈尔滨工业大学','电子科技大学(沙河校区)':'电子科技大学','中国石油大学(北京)克拉玛依校区':'中国石油大学(北京)','中国人民大学(苏州校区)':'中国人民大学','厦门大学(马来西亚分校)':'厦门大学','北京交通大学(威海校区)':'北京交通大学'}
metadata_url='https://hudong.moe.gov.cn/qggxmd/'
matched=[]
for s in data['schools']:
 n=normal(s['name']);key=aliases.get(n,branch_aliases.get(n,n));row=registry.get(key)
 if row:
  s.update(city=row[4],department=row[3],nature=row[6] or '公办',metadata_source_url=metadata_url,metadata_date='2026-09-12',metadata_name=row[1],metadata_note='教育部2026年全国普通高校名单；地点为学校登记所在地，非各专业实际就读校区')
  if n in branch_aliases:
   s['city']={'1072':'张家口市','1310':'保定市','1311':'秦皇岛市','2116':'盘锦市','3713':'威海市','3714':'威海市','4419':'珠海市','6516':'克拉玛依市','7321':'苏州市','7371':'威海市'}.get(s['id'],'待核对')
   s['metadata_note']='校区/项目代码单独保留；性质、主管部门按招生名称所指的所属大学名录匹配，校区城市仅在官方招生名称明确包含城市时填写，不据本部所在地推断。'
   s['metadata_location_source_url']='https://query.bjeea.cn/queryService/rest/plan/115'
  matched.append(s['id'])
# Military universities are outside the ordinary civilian registry; use school-owned profiles.
for school in data['schools']:
 info={'0321':('南京市','中国人民解放军陆军','https://www.aeu.edu.cn/1713/list.htm'),'0431':('长沙市','中央军委','https://www.nudt.edu.cn/xxgk/kdjj/index.htm')}.get(school['id'])
 if info:
  school.update(city=info[0],department=info[1],nature='军队院校',metadata_source_url=info[2],metadata_date='2026-09-12',metadata_name=school['name'],metadata_note='军队院校信息根据学校官方简介补充；所在地指校本部，不代表所有培养校区。')
  matched.append(school['id'])
text=(root/'double-first.txt').read_text()
names=[normal(x)for x in re.findall(r'^\s*([^\s：]+(?:大学|学院)(?:[（(][^）)]+[）)])?)：',text,re.M)]
assert len(names)==147,'Double-first list incomplete'
# Renaming checked against official Ministry registry and retained old-name provenance.
if '上海体育大学' in registry:names.append('上海体育大学')
source='https://www.moe.gov.cn/srcsite/A22/s7065/202202/W020220214318455516037.pdf'
for s in data['schools']:
 n=aliases.get(normal(s['name']),branch_aliases.get(normal(s['name']),normal(s['name'])))
 s['tags']=[t for t in s['tags'] if t!='双一流']
 if n in names:
  s['tags'].append('双一流');s.setdefault('tag_sources',{})['双一流']=source
# Historical 985 / 211 lists retain their own source and old-name mappings.
project_alias={'国防科技大学':'国防科学技术大学','海军军医大学':'第二军医大学','空军军医大学':'第四军医大学','中国石油大学(华东)':'中国石油大学','中国石油大学(北京)':'中国石油大学','中国地质大学(武汉)':'中国地质大学','中国地质大学(北京)':'中国地质大学','中国矿业大学(北京)':'中国矿业大学'}
for tag,filename,url,expected in [('985','985.html','https://www.moe.gov.cn/srcsite/A22/s7065/200612/t20061206_128833.html',39),('211','211.html','https://www.moe.gov.cn/srcsite/A22/s7065/200512/t20051223_82762.html',112)]:
 values=[normal(c)for row in cells((root/filename).read_text())for c in row if re.fullmatch(r'[\u4e00-\u9fff]+(?:大学|学院)',c)]
 assert len(set(values))==expected,(tag,len(set(values)))
 for school in data['schools']:
  n=aliases.get(normal(school['name']),branch_aliases.get(normal(school['name']),normal(school['name'])));n=project_alias.get(n,n)
  school['tags']=[t for t in school['tags']if t!=tag]
  if n in values:school['tags'].append(tag);school.setdefault('tag_sources',{})[tag]=url
(out/'core.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
m=json.loads((out/'data-manifest.json').read_text());m['sources']['school_metadata2026']=metadata_url;m['sources']['double_first2022']=source;m['metadata_registry_rows']=len(allrows);m['metadata_matched']=len(matched);m['metadata_missing']=[{'id':s['id'],'name':s['name']}for s in data['schools']if s['id']not in matched];m['double_first_matched']=sum('双一流' in s['tags'] for s in data['schools']);(out/'data-manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2))
print(json.dumps({k:m[k]for k in ['metadata_registry_rows','metadata_matched','metadata_missing','double_first_matched']},ensure_ascii=False))
