"""SoftifyBD CFO — internal pilot. Run behind TLS and corporate MFA only.
python team.py add username staff|head|finance|cfo|board
python team.py import file.json
python team.py digest
uvicorn team:app --host 127.0.0.1
"""
import os,sys,json,sqlite3,hashlib,secrets,getpass,re
from pathlib import Path
from datetime import date,datetime,timedelta
from zoneinfo import ZoneInfo
from contextlib import contextmanager
from typing import Literal
from fastapi import FastAPI,Depends,HTTPException,Header
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic,HTTPBasicCredentials
from pydantic import BaseModel,Field
from html import escape
os.umask(0o077)
base=Path(os.environ.get('CFO_HOME',Path.home()/'.softify-cfo-v3')).resolve()
if Path(__file__).resolve().parent in [base,*base.parents]:raise RuntimeError('Use a private data path outside the source directory')
base.mkdir(mode=0o700,parents=True,exist_ok=True)
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
auth=HTTPBasic()
roles=['staff','head','finance','cfo','board']
def today():return datetime.now(ZoneInfo('Asia/Dhaka')).date()
@contextmanager
def db():
 c=sqlite3.connect(base/'team.sqlite3',timeout=8)
 c.row_factory=sqlite3.Row
 try:
  with c:yield c
 finally:c.close()
with db() as c:c.executescript("""
CREATE TABLE IF NOT EXISTS snapshots(actor TEXT, revision INTEGER, at TEXT DEFAULT CURRENT_TIMESTAMP, body TEXT, PRIMARY KEY(actor,revision));
CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,role TEXT,salt BLOB,pw BLOB);
CREATE TABLE IF NOT EXISTS work(id INTEGER PRIMARY KEY,kind TEXT,title TEXT,creator TEXT,owner TEXT,due TEXT,paisa INTEGER,status TEXT,route TEXT,revision INTEGER,note TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,at TEXT DEFAULT CURRENT_TIMESTAMP,actor TEXT,old TEXT,new TEXT);
CREATE TABLE IF NOT EXISTS feed(source TEXT,ref TEXT,day TEXT,category TEXT,paisa INTEGER,PRIMARY KEY(source,ref));
""")
def hashpw(p,s):return hashlib.scrypt(p.encode(),salt=s,n=2**15,r=8,p=1,maxmem=67108864)
def user(a:HTTPBasicCredentials=Depends(auth)):
 with db() as c:u=c.execute('SELECT * FROM users WHERE name=?',(a.username,)).fetchone()
 v=hashpw(a.password,u['salt'] if u else bytes(16))
 if not u or not secrets.compare_digest(u['pw'],v):raise HTTPException(401,'Login required',headers={'WWW-Authenticate':'Basic'})
 return u['name'],u['role']
def allowed(ok):
 if not ok:raise HTTPException(403,'Not permitted')
def write(x_cfo:str=Header()):allowed(x_cfo=='internal')
def log(c,u,old,new):c.execute('INSERT INTO audit(actor,old,new) VALUES(?,?,?)',(u,json.dumps(dict(old)),json.dumps(dict(new))))
class Item(BaseModel):
 kind:Literal['task','request']
 title:str=Field(min_length=1,max_length=240)
 owner:str=''
 due:date
 paisa:int=Field(ge=0,le=10**14)
 note:str=Field(min_length=1,max_length=1000)
class Action(BaseModel):
 revision:int
 action:Literal['submit','verify','return','approve','reject']
 note:str=Field(min_length=1,max_length=1000)
def visible(x,u,r):return r=='cfo' or u in (x['owner'],x['creator']) or x['owner']=='@'+r
@app.get('/api/work')
def listing(me=Depends(user)):
 u,r=me
 with db() as c:return [dict(x) for x in c.execute('SELECT * FROM work ORDER BY due') if visible(x,u,r)]
@app.post('/api/work',dependencies=[Depends(write)])
def add(x:Item,me=Depends(user)):
 u,r=me
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  if x.kind=='task':
   allowed(r in ['cfo','head','finance'] and x.owner!=u and c.execute('SELECT name FROM users WHERE name=?',(x.owner,)).fetchone())
   owner=x.owner;route=[];status='assigned'
  else:
   allowed(x.paisa>0)
   route=['@'+v for v in (['head','finance','cfo']+(['board'] if x.paisa>10000000 or r=='cfo' else [])) if v!=r]
   owner=route.pop(0);status='pending'
  i=c.execute('INSERT INTO work VALUES(NULL,?,?,?,?,?,?,?,?,0,?)',(x.kind,x.title,u,owner,x.due.isoformat(),x.paisa,status,json.dumps(route),x.note)).lastrowid
  log(c,u,{},c.execute('SELECT * FROM work WHERE id=?',(i,)).fetchone())
  return {'id':i}
@app.post('/api/work/{i}',dependencies=[Depends(write)])
def transition(i:int,a:Action,me=Depends(user)):
 u,r=me
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  x=c.execute('SELECT * FROM work WHERE id=?',(i,)).fetchone()
  if not x:raise HTTPException(404)
  allowed(visible(x,u,r))
  if x['revision']!=a.revision:raise HTTPException(409,'Refresh and retry')
  route=json.loads(x['route']);owner=x['owner'];status=x['status']
  if x['kind']=='task':
   if a.action=='submit':
    allowed(u==owner and status=='assigned');status='review'
   else:
    allowed(u==x['creator'] and status=='review' and a.action in ['verify','return']);status='verified' if a.action=='verify' else 'assigned'
  else:
   allowed(u!=x['creator'] and owner=='@'+r and status=='pending' and a.action in ['approve','reject','return'])
   if a.action=='approve' and route:owner=route.pop(0)
   else:status={'approve':'approved','reject':'rejected','return':'returned'}[a.action];owner=x['creator']
  c.execute('UPDATE work SET status=?,owner=?,route=?,revision=revision+1,note=? WHERE id=?',(status,owner,json.dumps(route),a.note,i))
  y=c.execute('SELECT * FROM work WHERE id=?',(i,)).fetchone();log(c,u,x,y);return dict(y)
@app.get('/api/audit')
def audit(me=Depends(user)):
 allowed(me[1]=='cfo')
 with db() as c:return [dict(x) for x in c.execute('SELECT * FROM audit ORDER BY id DESC')]
@app.get('/api/feed')
def feed(me=Depends(user)):
 allowed(me[1] in ['finance','cfo'])
 with db() as c:return [dict(x) for x in c.execute('SELECT * FROM feed ORDER BY day DESC')]
class Feed(BaseModel):
 source:Literal['ERP','CRM']
 ref:str=Field(min_length=1,max_length=120)
 day:date
 category:Literal['invoice','receipt','budget','expense','renewal']
 paisa:int=Field(ge=0,le=10**14)
def ingest(rows):
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  for row in rows:
   v=Feed.model_validate(row).model_dump(mode='json')
   old=c.execute('SELECT * FROM feed WHERE source=? AND ref=?',(v['source'],v['ref'])).fetchone()
   if old:
    if dict(old)!=v:raise ValueError('Conflicting reference, batch cancelled')
    continue
   c.execute('INSERT INTO feed VALUES(:source,:ref,:day,:category,:paisa)',v);log(c,'system/import',{},v)
@app.middleware('http')
async def headers(req,call):
 res=await call(req);res.headers['Cache-Control']='no-store';res.headers['X-Frame-Options']='DENY';res.headers['Content-Security-Policy']="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'";return res
@app.get('/',response_class=HTMLResponse)
def panel(me=Depends(user)):
 u,r=me
 return """<!doctype html><html lang="bn"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
 <style>body{max-width:990px;margin:auto;padding:3%;font:16px system-ui;color:#103447;background:#eff5f7}form,article{background:white;border-radius:14px;padding:18px;margin:12px 0}input,button,select{padding:10px;margin:4px;border:1px solid #cbdde3;border-radius:7px}button{background:#087366;color:white;cursor:pointer}p{overflow-wrap:anywhere}</style>
 <h1>Chairman & CFO · Team</h1>"""+escape(u+' • '+r)+"""<form id="f"><select name="kind"><option value="task">কাজ</option><option value="request">রিকুইজিশন</option></select>
 <input name="title" required placeholder="বিষয়"><input name="owner" placeholder="কর্মীর লগইন • কাজের জন্য"><input name="due" type="date" required><input name="amount" type="number" step=".01" min="0" value="0" required title="টাকা"><input name="note" required placeholder="বিস্তারিত"><button>জমা দিন</button></form>
 <h2>আমার তালিকা</h2><input id="q" placeholder="অনুসন্ধান"><button onclick="location.reload()">রিফ্রেশ</button><section id="list"></section>
 <script>
 async function send(path,v){let res=await fetch('/api/work'+path,{method:'POST',headers:{'Content-Type':'application/json','X-CFO':'internal'},body:JSON.stringify(v)});if(res.ok)location.reload();else alert(await res.text())}
 f.onsubmit=e=>{e.preventDefault();let v=Object.fromEntries(new FormData(f));v.paisa=Math.round(v.amount*100);send('',v)}
 fetch('/api/work').then(x=>x.json()).then(a=>{for(let x of a){let el=document.createElement('article'),p=document.createElement('p');p.textContent=[x.due,x.title,'৳'+x.paisa/100,x.creator+' → '+x.owner,x.status,x.note].join(' • ');el.append(p);for(let k of x.status==='pending'?['approve','reject','return']:x.status==='assigned'?['submit']:x.status==='review'?['verify','return']:[]){let b=document.createElement('button');b.textContent=k;b.onclick=()=>{let note=prompt('কারণ বা প্রমাণ');if(note)send('/'+x.id,{revision:x.revision,action:k,note})};el.append(b)}list.append(el)}})
 q.oninput=()=>{for(let el of list.children)el.hidden=!el.textContent.toLowerCase().includes(q.value.toLowerCase())}
 </script></html>"""
def digest():
 with db() as c:
  rows=[dict(x) for x in c.execute("SELECT id,title,owner,due,status FROM work WHERE status IN ('pending','assigned','review') AND due<=? ORDER BY due",((today()+timedelta(days=2)).isoformat(),))]
 body='\n'.join(f"{x['due']} | {x['title']} | {x['owner']} | {x['status']}" for x in rows)
 if not body:return
 if not os.getenv('CFO_SMTP'):print(body);return
 import smtplib,ssl
 from email.message import EmailMessage
 m=EmailMessage();m['Subject']='CFO • '+str(today());m['From']=os.environ['CFO_FROM'];m['To']=os.environ['CFO_TO'];m.set_content(body)
 with smtplib.SMTP_SSL(os.environ['CFO_SMTP'],465,context=ssl.create_default_context(),timeout=20) as s:
  s.login(os.environ['CFO_FROM'],os.environ['CFO_MAIL_PASSWORD']);s.send_message(m)
def register(name,role,password):
 if not re.fullmatch('[a-zA-Z0-9._-]{2,50}',name) or role not in roles or len(password)<14:raise ValueError('Check user, role and password length (14+)')
 salt=secrets.token_bytes(16)
 with db() as c:c.execute('INSERT INTO users VALUES(?,?,?,?)',(name,role,salt,hashpw(password,salt)))
class Snapshot(BaseModel):
 revision:int=Field(ge=0)
 body:str=Field(max_length=2400000)
@app.get('/api/snapshot')
def read_snapshot(me=Depends(user)):
 u,r=me;allowed(r=='cfo')
 with db() as c:
  row=c.execute('SELECT revision,body,at FROM snapshots WHERE actor=? ORDER BY revision DESC LIMIT 1',(u,)).fetchone()
  return dict(row) if row else {'revision':0,'body':None}
@app.post('/api/snapshot',dependencies=[Depends(write)])
def snapshot(x:Snapshot,me=Depends(user)):
 u,r=me;allowed(r=='cfo')
 try:
  s=json.loads(x.body)
  if not isinstance(s,dict) or not isinstance(s.get('v3'),dict) or not isinstance(s.get('months'),dict) or s.get('live'):raise ValueError()
 except (ValueError,RecursionError):raise HTTPException(422,'Invalid snapshot')
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  last=c.execute('SELECT COALESCE(MAX(revision),0) FROM snapshots WHERE actor=?',(u,)).fetchone()[0]
  if last!=x.revision:raise HTTPException(409,'Refresh snapshot before saving')
  c.execute('INSERT INTO snapshots(actor,revision,body) VALUES(?,?,?)',(u,last+1,x.body))
  log(c,u,{'revision':last},{'revision':last+1,'sha256':hashlib.sha256(x.body.encode()).hexdigest()})
  c.execute('DELETE FROM snapshots WHERE actor=? AND revision<=?',(u,last-30))
 return {'revision':last+1}
def archive():
 to=base/('backup-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
 with db() as src,sqlite3.connect(to) as dest:
  src.backup(dest)
  if dest.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise RuntimeError('Backup verification failed')
 dest.close()
 print(to)
def outbox():
 with db() as c:
  rows=c.execute("SELECT * FROM work WHERE status IN ('pending','assigned','review') AND due<=? ORDER BY due",((today()+timedelta(days=2)).isoformat(),)).fetchall()
 msgs=[]
 for x in rows:
  overdue=(today()-date.fromisoformat(x['due'])).days
  recipients={x['creator'] if x['status']=='review' else x['owner']}
  if overdue>0:recipients.add('@head' if overdue==1 else '@cfo')
  for u in sorted(recipients):
   msgs.append(dict(key=f"{today()}:{x['id']}:{x['revision']}:{u}",recipient=u,due=x['due'],task=x['id'],status=x['status'],overdue_days=max(0,overdue)))
 return msgs

if __name__=='__main__':
 if sys.argv[1]=='add':register(sys.argv[2],sys.argv[3],getpass.getpass())
 elif sys.argv[1]=='import':ingest(json.loads(Path(sys.argv[2]).read_text()))
 elif sys.argv[1]=='digest':digest()
 elif sys.argv[1]=='backup':archive()
 elif sys.argv[1]=='outbox':print(json.dumps(outbox(),ensure_ascii=False))

@app.get('/desk',response_class=HTMLResponse)
def desk(me=Depends(user)):
 allowed(me[1]=='cfo')
 html=(Path(__file__).resolve().parent/'index.html').read_text()
 bridge="""
 const teamBlock=document.createElement('article');
 $('view').before(teamBlock);
 teamBlock.innerHTML='<h2>অভ্যন্তরীণ টিম • সার্ভার</h2><a href="/">কাজ ও অনুমোদন পরিচালনা</a> · <a href="/api/audit">Audit JSON</a> · <button id="pullTeam">রিফ্রেশ</button><div id="teamData"></div><small>সার্ভার টিম তালিকা ও আমদানি। নিচের ডেমো খাতা পৃথক।</small>';
 async function pullTeam(){
 const res=await Promise.all(['/api/work','/api/feed'].map(async url=>{let r=await fetch(url);if(!r.ok)throw Error();return r.json()}));
 $('teamData').innerHTML=table(['শেষ তারিখ','বিষয়','দায়িত্ব','অবস্থা'],res[0].filter(x=>['pending','assigned','review'].includes(x.status)).map(x=>[esc(x.due),esc(x.title),esc(x.owner),esc(x.status)]))+table(['উৎস','তারিখ','রেফারেন্স','খাত','টাকা'],res[1].map(x=>[esc(x.source),esc(x.day),esc(x.ref),esc(x.category),money(x.paisa/100)]));
 }
 $('pullTeam').onclick=()=>pullTeam().catch(()=>msg('সিঙ্ক ব্যর্থ'));
 $('pullTeam').click();
 const cloud=document.createElement('div')
 teamBlock.append(cloud)
 cloud.innerHTML='<div class="strip"><button id="push3">সার্ভারে কপি রাখুন</button><button id="pull3">নিজের কপি ফেরান</button><span id="cloudStatus"></span></div>'
 let revision=-1,cloudRaw
 async function refresh3(){
 let res=await fetch('/api/snapshot')
 if(!res.ok)throw Error()
 let data=await res.json()
 revision=data.revision;cloudRaw=data.body
 $('cloudStatus').textContent='সার্ভার সংস্করণ '+revision+' • সংরক্ষণ ম্যানুয়াল'
 }
 refresh3().catch(()=>msg('সার্ভার পাওয়া যায়নি'))
 $('push3').onclick=async()=>{
 if(revision<0||prevRaw!==localStorage.getItem(key))return msg('আগে রিফ্রেশ করুন')
 if(revision&&cloudRaw!==prevRaw&&!confirm('এই ব্রাউজারের কপিকে সর্বশেষ সার্ভার সংস্করণ করবেন?'))return
 let res=await fetch('/api/snapshot',{method:'POST',headers:{'Content-Type':'application/json','X-CFO':'internal'},body:JSON.stringify({revision,body:prevRaw})})
 if(!res.ok)return msg('সংরক্ষণ হয়নি। সংস্করণ যাচাই করুন।')
 await refresh3();msg('কপি রাখা হয়েছে')
 }
 $('pull3').onclick=async()=>{
 await refresh3()
 if(!cloudRaw)return msg('আগের কপি নেই')
 if(!confirm('নিজের সর্বশেষ সার্ভার কপি দিয়ে এই ব্রাউজার পুনরুদ্ধার করবেন?'))return
 backup();localStorage.setItem(key+'.snap0',prevRaw);localStorage.setItem(key,cloudRaw);location.reload()
 }

 const viewTasks=tasks;
 tasks=()=>strip(btn('সার্ভারে কাজ দিন','delegateTeam()','main'))+viewTasks();
 function delegateTeam(){
 popup('সার্ভারে কাজ দিন',sel('code','কার্যক্রম',Object.fromEntries(seed.activities.map(x=>[x[0],x[0]+' • '+x[1]])))+field('owner','কর্মীর লগইন')+field('due','তারিখ',now(),'date')+field('note','নির্দেশনা'),'অ্যাসাইন করুন',f=>{
 fetch('/api/work',{method:'POST',headers:{'Content-Type':'application/json','X-CFO':'internal'},body:JSON.stringify({title:f.code+' • '+T(f.code)[1],owner:f.owner,due:f.due,note:f.note,kind:'task',paisa:0})}).then(r=>{if(!r.ok)throw Error();msg('সার্ভারে জমা হয়েছে');return pullTeam()}).catch(()=>msg('সার্ভার যাচাই করুন'));
 })}
 """
 return html.replace("key='softify-cfo-v3.0'","key='internal-v3-"+me[0]+"'").replace('??localStorage.getItem(v2Key)??localStorage.getItem(oldKey)','').replace("connect-src 'none'","connect-src 'self'").replace('</script></body>',bridge+'</script></body>').replace('href="../v2/"','href="/"').replace('আগের ড্যাশবোর্ড','টিম প্যানেল')
