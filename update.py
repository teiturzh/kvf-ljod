import json,urllib.request,xml.etree.ElementTree as ET,time,concurrent.futures
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
programs=json.loads(Path('programs.json').read_text(encoding='utf-8'))
previous=json.loads(Path('episodes.json').read_text(encoding='utf-8'))
byid={x['id']:x for x in previous if x.get('program') in {p['id'] for p in programs}}
def fetch(p):
 req=urllib.request.Request(p['feed'],headers={'User-Agent':'Mozilla/5.0 (compatible; KVFLjod/1.0)','Accept':'application/rss+xml,application/xml,*/*'})
 try:
  with urllib.request.urlopen(req,timeout=25) as r:root=ET.fromstring(r.read())
  items=[]
  for x in root.findall('./channel/item'):
   enc=x.find('enclosure')
   if enc is None or not enc.get('url'):continue
   url=enc.get('url');guid=(x.findtext('guid') or url).strip();date=''
   try:date=parsedate_to_datetime(x.findtext('pubDate')).date().isoformat()
   except (ValueError,TypeError):pass
   items.append(dict(id=p['id']+':'+guid,program=p['id'],title=(x.findtext('title') or 'Sending').strip(),date=date,url=url))
  return items,None
 except Exception as e:return [],str(e)
errors=[];success=0
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 futures={pool.submit(fetch,p):p for p in programs}
 for f in concurrent.futures.as_completed(futures):
  items,error=f.result()
  if error:errors.append((futures[f]['name'],error))
  else:
   success+=1
   for x in items:byid[x['id']]=x
# Do not replace good archive if remote access fails.
if success==0:raise SystemExit('Ingen feeds kunne hentes. Bevarer den gamle episodefil.')
items=sorted(byid.values(),key=lambda x:x.get('date',''),reverse=True)
Path('episodes.json').write_text(json.dumps(items,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(f'Feeds OK: {success}/{len(programs)}. Episoder i app: {len(items)}. Fejl: {len(errors)}')
for name,error in errors[:20]:print('FEJL',name,error)
