"""Restore school names and regions from all four official 2026 plan pages."""
import html,json,re,sys
from pathlib import Path
source=Path(sys.argv[1]);out=Path(__file__).resolve().parents[1]/'public/data/core.json'
data=json.loads(out.read_text());found={}
files=list(source.glob('schools-page*.html'))
assert len(files)==4,'Expected all four school pages (200 rows/page).'
for file in files:
 for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',file.read_text(),re.S|re.I):
  cells=[html.unescape(re.sub('<[^>]*>','',c)).strip() for c in re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.S|re.I)]
  if len(cells)==6 and cells[0].isdigit() and re.fullmatch(r'\d{4}',cells[1]) and cells[4]=='本科普通批':
   assert cells[1] not in found,'Duplicate school: '+cells[1]
   found[cells[1]]=cells
assert all(s['id'] in found for s in data['schools']),'Incomplete school pages'
for school in data['schools']:
 row=found[school['id']];school['name']=row[2];school['province']=row[3]
out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
print('Updated official school names and regions:',len(data['schools']))
