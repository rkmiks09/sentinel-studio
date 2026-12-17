"""Local operator-attested resolution records and conservative RCA reports.
No model calls; a human attestation is not independent verification.
"""
import re
from pydantic import BaseModel, ConfigDict, Field
from fastapi import HTTPException
from .db import uid, now

SCHEMA='''CREATE TABLE IF NOT EXISTS resolutions(
 id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, account_id TEXT NOT NULL,
 case_id TEXT NOT NULL, created_at TEXT NOT NULL, payload BLOB NOT NULL,
 FOREIGN KEY(workspace_id,account_id,case_id) REFERENCES council_cases(workspace_id,account_id,id));
 CREATE INDEX IF NOT EXISTS resolution_scope ON resolutions(workspace_id,account_id,created_at);'''
class Resolution(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    cause:str=Field(min_length=5,max_length=2000)
    action:str=Field(min_length=5,max_length=3000)
    outcome:str=Field(min_length=5,max_length=2000)
    evidence_ids:list[str]=Field(min_length=1,max_length=12)
    attested:bool

def tokens(s):return set(re.findall(r'[a-z0-9_-]{3,}',s.casefold()))-{'the','and','with','this','that','from','for','are','was','not'}

def related_resolutions(c,k,w,a,case_id,query,unseal,context,limit=3):
    q=tokens(query); candidates=[]
    for r in c.execute('SELECT * FROM resolutions WHERE workspace_id=? AND account_id=? AND case_id<>? ORDER BY created_at DESC LIMIT 500',(w,a,case_id)):
        data=unseal(k,r['payload'],context(w,a,r['case_id'],'resolution:'+r['id']))
        overlap=q & tokens(data['question']+' '+data['cause']+' '+data['action'])
        if overlap:candidates.append({'id':r['id'],'case_id':r['case_id'],'created_at':r['created_at'],**data,'matched_terms':sorted(overlap),'score':len(overlap)})
    return sorted(candidates,key=lambda x:x['score'],reverse=True)[:limit]

def register(app,db,protected,account,getkey,scoped,items,public,seal,unseal,context,mutex):
    with db.connect() as c:c.executescript(SCHEMA)
    prefix='/api/workspaces/{w}/accounts/{a}/council'
    def rows(c,k,w,a,case_id=None):
        return [{'id':r['id'],'case_id':r['case_id'],'created_at':r['created_at'],**unseal(k,r['payload'],context(w,a,r['case_id'],'resolution:'+r['id']))} for r in c.execute('SELECT * FROM resolutions WHERE workspace_id=? AND account_id=?'+(' AND case_id=?' if case_id else '')+' ORDER BY created_at DESC LIMIT 500',(w,a,case_id) if case_id else (w,a))]
    @app.post(prefix+'/{i}/resolution',dependencies=protected,status_code=201)
    def save(w:str,a:str,i:str,body:Resolution):
        if not body.attested:raise HTTPException(422,'Operator attestation required')
        k=getkey()
        with mutex,db.connect() as c:
            r=scoped(c,w,a,i,True);case=public(r,k,w,a); hist=items(c,k,w,a,i)
            allowed={x['id'] for x in hist if x['kind'] in ('note','image','inventory')}
            if not set(body.evidence_ids)<=allowed:raise HTTPException(422,'Evidence must belong to this case and be operator-supplied')
            j=uid(); t=now(); data=body.model_dump()|{'question':case['question'],'verification':'operator_attested_not_independently_verified'}
            c.execute('INSERT INTO resolutions VALUES(?,?,?,?,?,?)',(j,w,a,i,t,seal(k,data,context(w,a,i,'resolution:'+j))))
            return {'id':j,'created_at':t,**data}
    @app.get(prefix+'/{i}/memory',dependencies=protected)
    def memory(w:str,a:str,i:str):
        k=getkey()
        with db.connect() as c:
            r=scoped(c,w,a,i);case=public(r,k,w,a)
            return {'results':related_resolutions(c,k,w,a,i,case['question'],unseal,context,10),'warning':'Historical operator-attested resolutions only; revalidate against current evidence. Search covers latest 500 records; nothing is sent to AI.'}
    @app.get(prefix+'/{i}/dependencies',dependencies=protected)
    def graph(w:str,a:str,i:str):
        k=getkey()
        with db.connect() as c:
            scoped(c,w,a,i); hist=items(c,k,w,a,i)
            from .inventory import dependencies
            inv=next((x for x in hist if x['kind']=='inventory'),None)
            if not inv:return {'nodes':[],'edges':[],'warning':'No imported inventory for this case.'}
            return dependencies(inv['package'])
    @app.get(prefix+'/{i}/snapshots',dependencies=protected)
    def snapshots(w:str,a:str,i:str):
        k=getkey()
        with db.connect() as c:
            scoped(c,w,a,i)
            # Never retrieve other account histories. Return metadata, not packages.
            out=[]
            for r in c.execute("SELECT * FROM council_items WHERE workspace_id=? AND account_id=? AND kind='inventory' ORDER BY rowid DESC LIMIT 100",(w,a)):
                data=unseal(k,r['payload'],context(w,a,r['case_id'],r['id']))['package']
                out.append({'id':r['id'],'case_id':r['case_id'],'region':data.get('region'),'collected_at':data.get('collected_at'),'stable_identity':bool(data.get('identity_namespace'))})
            return {'snapshots':out,'warning':'Latest 100 imported inventories from this account; select only snapshots from the same actual AWS account.'}
    @app.get(prefix+'/{i}/drift',dependencies=protected)
    def drift(w:str,a:str,i:str,baseline:str,current:str):
        from .drift import compare
        k=getkey()
        with db.connect() as c:
            scoped(c,w,a,i)
            def get(j):
                r=c.execute("SELECT * FROM council_items WHERE workspace_id=? AND account_id=? AND id=? AND kind='inventory'",(w,a,j)).fetchone()
                if not r:raise HTTPException(404,'Inventory not found in this account')
                return unseal(k,r['payload'],context(w,a,r['case_id'],r['id']))['package']
            try:return compare(get(baseline),get(current))
            except ValueError as e:raise HTTPException(422,str(e)) from None
    @app.get(prefix+'/{i}/report',dependencies=protected)
    def report(w:str,a:str,i:str):
        k=getkey()
        with db.connect() as c:
            r=scoped(c,w,a,i); case=public(r,k,w,a); hist=items(c,k,w,a,i)
            from . import knowledge
            from .playbooks import investigation_plan
            plan,_=investigation_plan(case['question'],[x['text'] for x in hist if x['kind']=='note'],knowledge.cache_for(db))
            resolutions=rows(c,k,w,a,i)
            evidence=[{key:x[key] for key in ('id','kind','created_at','label','sha256','text','summary','findings') if key in x} for x in hist if x['kind'] in ('note','image','inventory')]
            ai=[{key:x[key] for key in ('sender','receiver','message','model','created_at') if key in x} for x in hist if x['kind']=='ai']
            return {'title':'Draft incident investigation / RCA','case_id':i,'created_at':now(),'problem':case['question'],'status':'OPERATOR ATTESTED — independent review pending' if resolutions else 'OPEN / root cause not established','evidence':evidence,'operator_resolutions':resolutions,'ai_findings_unverified':ai,'local_plan':plan,'local_conversation':[{'id':x['id'],'created_at':x['created_at'],'next_evidence':x['answer']['plan']['next_evidence'],'intent':x['answer']['plan']['intent'],'input_ids':x['input_ids']} for x in hist if x['kind']=='local_turn'],'release_gate':['Verify evidence dates, scope and resource identity.','Confirm causality and affected resources; do not infer from model agreement.','Obtain change approval, risk/cost review and rollback plan.','Validate post-change outcome before client release.'],'warning':'Local draft; no automatic change, no independent verification, no external transmission. Review and redact before sharing.'}
    @app.get(prefix+'/{i}/report-printable',dependencies=protected)
    def report_printable(w:str,a:str,i:str):
        from .report_html import render
        return {'html':render(report(w,a,i)), 'warning':'Unencrypted local export. Review and redact before sharing.'}
