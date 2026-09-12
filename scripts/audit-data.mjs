import fs from 'node:fs';
const dir='public/data/';
const data=JSON.parse(fs.readFileSync(dir+'core.json','utf8'));
const manifest=JSON.parse(fs.readFileSync(dir+'data-manifest.json','utf8'));
const schoolMap=new Map(data.schools.map(s=>[s.id,s]));
const majors=data.groups.flatMap(g=>g.majors);
const present=v=>v!==null&&v!==undefined&&v!==''&&v!=='待核对';
const coverage=[];
for(const [field,label] of [['province','院校地区'],['city','院校所在地'],['nature','办学性质'],['department','主管部门']])coverage.push({label,present:data.schools.filter(s=>present(s[field])).length,total:data.schools.length});
for(const [field,label] of [['plan','专业计划数'],['duration','专业学制'],['tuition','专业学费'],['language','专业语种']])coverage.push({label,present:majors.filter(m=>present(m[field])).length,total:majors.length});
coverage.push({label:'专业组计划目录',present:data.groups.filter(g=>g.majors.length).length,total:data.groups.length});
coverage.push({label:'2026 专业组投档线',present:data.groups.filter(g=>g.history.some(h=>h.year===2026&&h.score!==null)).length,total:data.groups.length});
coverage.push({label:'招生章程已逐组核验',present:data.groups.filter(g=>g.rules_verified).length,total:data.groups.length});
manifest.version='2026.09.12.2';
manifest.sources.project985='https://www.moe.gov.cn/srcsite/A22/s7065/200612/t20061206_128833.html';
manifest.sources.project211='https://www.moe.gov.cn/srcsite/A22/s7065/200512/t20051223_82762.html';
manifest.audit={date:'2026-09-12',coverage,
 beijing_schools:data.schools.filter(s=>s.province==='北京').length,
 beijing_metadata:data.schools.filter(s=>s.province==='北京'&&present(s.city)&&present(s.nature)&&present(s.department)).length,
 tags:Object.fromEntries(['双一流','985','211'].map(t=>[t,data.schools.filter(s=>s.tags.includes(t)).length])),
 missing_school_metadata:data.schools.filter(s=>!present(s.city)||!present(s.nature)||!present(s.department)).map(s=>({id:s.id,name:s.name})),
 unmatched_groups:data.groups.filter(g=>!g.majors.length||!g.history.length).map(g=>({id:g.id,school:schoolMap.get(g.school_id).name,note:g.data_note||'待核对',source_url:g.source_url})),
 missing_exact_ranks:data.groups.flatMap(g=>g.history.filter(h=>h.score!==null&&h.rank===null).map(h=>({id:g.id,school:schoolMap.get(g.school_id).name,year:h.year,score:h.score,note:'分数落在官方最高合并段，不拆分或虚构精确位次'}))),
 incomplete_major_names:data.groups.flatMap(g=>g.majors.filter(m=>(m.name.match(/[（(]/g)||[]).length!==(m.name.match(/[）)]/g)||[]).length).map(m=>({id:g.id,school:schoolMap.get(g.school_id).name,code:m.code,name:m.name}))),
 limitations:['2027招生政策、计划和选科要求尚待核验','逐校章程、分专业录取最低分、保研率及转专业政策尚未完整取得','历史组内专业构成未逐年核验，不能保证跨年同代码可比','没有标签不等于已核验为非该层次；独立学院不继承举办高校标签']};
manifest.limitations=manifest.audit.limitations;
fs.writeFileSync(dir+'data-manifest.json',JSON.stringify(manifest,null,2));
console.log(JSON.stringify({coverage,beijing_metadata:manifest.audit.beijing_metadata,tags:manifest.audit.tags,missing_school_metadata:manifest.audit.missing_school_metadata.length,unmatched_groups:manifest.audit.unmatched_groups.length,incomplete_major_names:manifest.audit.incomplete_major_names.length},null,2));
