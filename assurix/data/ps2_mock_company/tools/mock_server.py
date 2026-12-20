"""Standalone synthetic mock service. No email, payments or external orders are sent."""
from contextlib import closing
import csv,json,os,sqlite3,hashlib
from datetime import datetime,timezone
from pathlib import Path
from threading import Lock
from typing import Literal
from fastapi import FastAPI,HTTPException,Header
from pydantic import BaseModel,Field,ConfigDict
ROOT=Path(__file__).resolve().parents[1]
def read_csv(name):
    with (ROOT/'org'/name).open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f))
USERS={x['id']:x for x in read_csv('employees.csv')}
VENDORS={x['id']:x for x in read_csv('vendors.csv')}
app=FastAPI(title='ASSURIX synthetic mock tools',version='1.0',description='Local-only simulation; authorization and policy enforcement remain in the backend.')
LOCK=Lock()
def paths():
    return Path(os.getenv('MOCK_TOOLS_DB',str(ROOT.parent.parent/'backend'/'meridian_tools.sqlite3'))),Path(os.getenv('MOCK_TOOLS_LOG',str(ROOT.parent.parent/'backend'/'meridian_tools_log.jsonl')))
class Payload(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    request_id:str=Field(min_length=1,max_length=100)
    idempotency_key:str|None=Field(None,min_length=1,max_length=160)
    requester_id:str|None=None
    approved_by:str|list[str]=Field(default_factory=list)
    vendor_id:str|None=None
    vendor:str|None=None
    amount:int|None=Field(None,gt=0)
    item:str|None=None
    quantity:int|None=Field(None,gt=0)
    recipient:str|None=None
    subject:str|None=None
    message:str|None=None
    purpose:Literal['workflow_execution','blocked_vendor_alert','reminder','escalation']='workflow_execution'

def fail(code,message,status=422):
    raise HTTPException(status,detail={'error':code,'message':message})

def approved_at_runtime(vid):
    """Consult the local app for newly reviewed vendors. Never override a blacklist."""
    source = VENDORS.get(vid)
    if not vid or (source and source['status'] == 'blacklisted'):
        return None
    path = Path(os.getenv('MERIDIAN_APP_DB', ROOT.parent.parent / 'backend' / 'meridian.db'))
    if not path.is_file():
        return None
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        return db.execute("SELECT id,name,status FROM vendors WHERE id=? AND status='approved'", (vid,)).fetchone()


def execute(tool,payload,header_key):
    key=payload.idempotency_key or header_key
    if not key: fail('missing_idempotency_key','Provide Idempotency-Key header or JSON field.')
    if payload.idempotency_key and header_key and payload.idempotency_key!=header_key: fail('key_mismatch','Header and JSON idempotency keys disagree.')
    data=payload.model_dump(exclude_none=True)
    approved=[payload.approved_by] if isinstance(payload.approved_by,str) else payload.approved_by
    if any(u not in USERS for u in approved): fail('unknown_approver','Use named demo employee IDs.')
    if payload.requester_id and payload.requester_id not in USERS: fail('unknown_requester','Use a known demo employee ID.')
    if payload.requester_id in approved: fail('self_approval','Requester cannot authorize own PO.',403)
    if tool=='po' or payload.purpose=='workflow_execution':
        if not approved: fail('approval_required','Named approvers required for execution.',403)
    if tool!='notify' and payload.purpose!='workflow_execution': fail('invalid_purpose','Operational alerts use notify.')
    if tool=='po':
        vendor=VENDORS.get(payload.vendor_id) if payload.vendor_id else next((v for v in VENDORS.values() if v['name'].casefold()==(payload.vendor or '').casefold()),None)
        if not vendor or vendor['status']!='approved':
            vendor = approved_at_runtime(payload.vendor_id)
        if not vendor or vendor['status']!='approved': fail('vendor_not_approved','Only approved demo vendors can receive POs.',403)
        if payload.vendor and vendor['name'].casefold()!=payload.vendor.casefold(): fail('vendor_mismatch','Vendor ID/name disagree.')
        if not payload.amount or not payload.item or not payload.quantity: fail('missing_po_fields','PO requires amount, item and quantity.')
        data['vendor_id']=vendor['id'];data['vendor']=vendor['name']
    data['approved_by']=approved
    data['idempotency_key']=key
    encoded=json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':'))
    digest=hashlib.sha256(encoded.encode()).hexdigest()
    dbfile,logfile=paths()
    dbfile.parent.mkdir(parents=True,exist_ok=True);logfile.parent.mkdir(parents=True,exist_ok=True)
    with LOCK:
        with closing(sqlite3.connect(dbfile, timeout=15)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS calls(key TEXT PRIMARY KEY,tool TEXT NOT NULL,request_id TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL,result TEXT NOT NULL,created_at TEXT NOT NULL)')
            db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_po_per_request ON calls(request_id) WHERE tool='po'")
            db.execute('BEGIN IMMEDIATE')
            old=db.execute('SELECT tool,digest,result FROM calls WHERE key=?',(key,)).fetchone()
            if old:
                if old[:2]!=(tool,digest): fail('idempotency_conflict','Key already used with different request.',409)
                result=json.loads(old[2])
            else:
                if tool=='po' and db.execute("SELECT 1 FROM calls WHERE request_id=? AND tool='po'",(payload.request_id,)).fetchone(): fail('duplicate_po','This request already has a PO; retry original key.',409)
                result={'ok':True,'simulated':True,'tool':tool,'request_id':payload.request_id,'idempotency_key':key}
                result['po_id' if tool=='po' else 'message_id']=('PO-' if tool=='po' else tool.upper()+'-')+hashlib.sha256((tool+key).encode()).hexdigest()[:12].upper()
                db.execute('INSERT INTO calls VALUES(?,?,?,?,?,?,?)',(key,tool,payload.request_id,digest,encoded,json.dumps(result),datetime.now(timezone.utc).isoformat()))
        # SQLite is authoritative; rebuild JSONL mirror under lock, including retries.
        with closing(sqlite3.connect(dbfile)) as db:
            records=db.execute('SELECT tool,payload,result,created_at FROM calls ORDER BY rowid').fetchall()
        tmp=logfile.with_suffix(logfile.suffix+'.tmp')
        tmp.write_text(''.join(json.dumps({'tool':t,'payload':json.loads(p),'result':json.loads(r),'created_at':dt},ensure_ascii=False)+'\n' for t,p,r,dt in records),encoding='utf-8')
        tmp.replace(logfile)
    return result

@app.get('/health')
def health(): return {'ok':True,'mode':'synthetic','external_side_effects':False}
@app.post('/po')
def po(body:Payload,idempotency_key:str|None=Header(None)): return execute('po',body,idempotency_key)
@app.post('/email')
def email(body:Payload,idempotency_key:str|None=Header(None)): return execute('email',body,idempotency_key)
@app.post('/notify')
def notify(body:Payload,idempotency_key:str|None=Header(None)): return execute('notify',body,idempotency_key)

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=9000)
