import tempfile,os,secrets
with tempfile.TemporaryDirectory() as d:
 os.environ['CFO_HOME']=d
 import team
 from fastapi.testclient import TestClient
 client=TestClient(team.app,headers={'X-CFO':'internal'})
 creds={r:(r,secrets.token_hex(14)) for r in team.roles}
 for r,(u,p) in creds.items():team.register(u,r,p)
 assert client.get('/api/work').status_code==401
 def call(r,uri='',status=200,**kw):
  x=client.post('/api/work'+uri,auth=creds[r],json=kw)
  assert x.status_code==status,x.text
  return x.json()
 def act(r,num,rev,what,code=200):return call(r,'/'+str(num),code,revision=rev,action=what,note='test')
 fields=dict(title='demo',note='test',due=str(team.today()),paisa=11000000)
 call('staff',kind='request',**fields)
 call('staff',kind='request',status=409,**fields)
 assert client.get('/api/work',auth=creds['staff']).json()[0]['actions']==[]
 assert 'approve' in client.get('/api/work',auth=creds['head']).json()[0]['actions']
 act('staff',1,0,'approve',403)
 for i,r in enumerate(['head','finance','cfo','board']):y=act(r,1,i,'approve')
 assert y['status']=='approved'
 call('cfo',kind='task',owner='staff',**fields)
 assert not any(x['id']==2 for x in client.get('/api/work',auth=creds['finance']).json())
 act('staff',2,0,'submit');act('staff',2,1,'verify',403);act('cfo',2,0,'verify',409)
 assert act('cfo',2,1,'verify')['status']=='verified'
 row=dict(source='ERP',ref='demo',category='invoice',day=str(team.today()),paisa=100)
 team.ingest([row,row])
 try:team.ingest([{**row,'ref':'second'},{**row,'paisa':999}])
 except ValueError:pass
 else:raise AssertionError
 assert len(client.get('/api/feed',auth=creds['cfo']).json())==1
 assert client.get('/api/audit',auth=creds['staff']).status_code==403
 assert client.get('/',auth=creds['cfo']).status_code==200
 snap=dict(revision=0,body='{"v3":{},"months":{}}');assert client.post('/api/snapshot',auth=creds['cfo'],json=snap).status_code==200;assert client.post('/api/snapshot',auth=creds['cfo'],json=snap).status_code==409;assert client.get('/api/snapshot',auth=creds['staff']).status_code==403;team.archive()
 print('PASS')
