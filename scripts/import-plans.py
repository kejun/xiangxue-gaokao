import re,json,html,sys
from pathlib import Path
src=Path(sys.argv[1]);out=Path(__file__).resolve().parents[1]/'public/data';data=json.loads((out/'core.json').read_text());manifest=json.loads((out/'data-manifest.json').read_text());groups={g['id']:g for g in data['groups']};schools={s['id']:s for s in data['schools']};seen=set();missing=[];plan_groups=set();plan_schools=set();rows_total=0
for g in data['groups']:g['majors']=[];g['plan_verified']=False
def category(n):
 for title,words in [('计算机类',['计算机','软件','网络工程','信息安全','数据科学','人工智能','物联网']),('电子电气类',['电气','电子','通信','集成电路','自动化','微电子']),('医学类',['医学','护理','药学','口腔','康复']),('经济管理类',['经济','金融','管理','会计','财务','工商','营销','审计']),('人文社科类',['语言','文学','历史','新闻','法学','政治','社会','英语','哲学']),('机械土木类',['机械','土木','建筑','车辆','交通','工程力学']),('理学类',['数学','物理学','化学','生物','统计'])]:
  if any(w in n for w in words):return title
 return '其他'
files=sorted(src.glob('majors-page*.html'),key=lambda p:int(re.search(r'page(\d+)',p.name).group(1)))
assert len(files)==24,'当前源共24页，必须全部取得再标计划已获取'
for file in files:
 s=file.read_text();assert '共24页' in s
 for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',s,re.S|re.I):
  c=[html.unescape(re.sub('<[^>]*>','',v)).strip()for v in re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.S|re.I)]
  if len(c)!=10 or not re.fullmatch(r'\d{4}',c[0]) or c[5]!='本科普通批':continue
  gm=re.search(r'\{(\d{2})\}',c[4]);assert gm,c
  gid=c[0]+'-'+gm.group(1);key=gid+'-'+c[2];assert key not in seen,'重复专业 '+key;seen.add(key);rows_total+=1;plan_groups.add(gid);plan_schools.add(c[0]);g=groups.get(gid)
  if not g:
   missing.append({'school_id':c[0],'school':c[1],'group':gm.group(1),'major':c[3]})
   g=dict(id=gid,school_id=c[0],code=gm.group(1),name=c[4].split('}')[1],subjects=[x for x in ['物理','化学','历史','政治','生物','地理']if x in c[4]],relation='all',history=[],majors=[],plan_verified=False,rules_verified=False,comparable=False,source_url='https://query.bjeea.cn/queryService/rest/plan/115/'+c[0],crawl_date='2026-09-12')
   groups[gid]=g;data['groups'].append(g)
  subjects=[x for x in ['物理','化学','历史','政治','生物','地理']if x in c[4]]
  g['majors'].append(dict(code=c[2],name=c[3],category=category(c[3]),plan=int(c[6])if c[6].isdigit()else None,subjects=subjects,relation='any' if '一门' in c[4]or'或' in c[4]else'all',duration=c[7]or'待核对',tuition=c[8]or'待核对',language=c[9]or'不限',note='',source_url='https://query.bjeea.cn/queryService/rest/plan/115/'+c[0],crawl_date='2026-09-12'))
  g['plan_verified']=True
  # Official plan name has no PDF wrapping ambiguity.
  schools[c[0]]['name']=c[1]
for g in groups.values():
 if not g['history'] and any('边防军人子女预科班' in m['name']for m in g['majors']):g['data_note']='专项资格待核验：该组为边防军人子女预科班，普通考生不可据此判断可报；官方计划已取得，但本次普通批投档表无该组线。'
 for m in g['majors']:
  if m['name'].count('(')+m['name'].count('（')!=m['name'].count(')')+m['name'].count('）'):m['note']='官方计划查询返回的专业名称不完整，完整培养项目名称待校方核对'
manifest['groups']=len(groups);manifest['plans_verified']=sum(g.get('plan_verified',False)for g in groups.values());manifest['plan_major_records']=rows_total;manifest['plan_group_count']=len(plan_groups);manifest['plan_school_count']=len(plan_schools);manifest['coverage_rate']=round(len(plan_groups&{g['id']for g in groups.values()if g['history']})/len(plan_groups)*100,2);manifest['coverage_note']=f"以2026年官方本科普通批计划中的 {len(plan_groups)} 个专业组为分母，投档线匹配 {len(plan_groups&{g['id']for g in groups.values()if g['history']})} 组，覆盖 {manifest['coverage_rate']}%。这不代表2027年覆盖率。";manifest['unmatched_plan_groups']=sorted(gid for gid in plan_groups if not groups[gid]['history']);manifest['sources']['plans2026']='https://query.bjeea.cn/queryService/rest/plan/115';(out/'core.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')));(out/'data-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print(json.dumps({k:manifest[k]for k in ['plans_verified','plan_major_records','plan_group_count','plan_school_count','coverage_rate','coverage_note','unmatched_plan_groups']},ensure_ascii=False))
