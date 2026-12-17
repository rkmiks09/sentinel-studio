"""Bounded, deterministic, transient tools. No AWS calls, persistence or AI.
Inputs are explicitly supplied observations, not live infrastructure.
"""
import csv
import io
import ipaddress
import json
import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

REFERENCES={
 'cidr':'https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html',
 'route':'https://docs.aws.amazon.com/vpc/latest/userguide/route-tables-priority.html',
 'iam':'https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html',
 'cost':'https://docs.aws.amazon.com/cost-management/latest/userguide/ce-advanced.html',
 'backup':'https://docs.aws.amazon.com/aws-backup/latest/devguide/restore-testing.html',
}
class ToolInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    tool:Literal['cidr','route','iam','cost','backup']
    data:str=Field(min_length=1,max_length=12000)

def require(ok, message):
    if not ok: raise ValueError(message)

def network(s):
    require(isinstance(s,str) and '/' in s,'Supply explicit CIDR notation.')
    return ipaddress.ip_network(s,strict=True)

def cidr(data):
    values=[x.strip() for x in data.splitlines() if x.strip()]
    require(1<=len(values)<=60,'Supply 1–60 CIDRs, one per line.')
    nets=[network(x) for x in values]; rows=[]; overlaps=[]
    for i,n in enumerate(nets):
        # This is arithmetic under standard AWS IPv4 subnet assumptions, not allocation discovery.
        usable=str(n.num_addresses-5) if n.version==4 and 16<=n.prefixlen<=28 else 'Not evaluated'
        rows.append([str(n),str(n.network_address),str(n.broadcast_address),str(n.num_addresses),usable])
        for j,m in enumerate(nets[:i]):
            if n.version==m.version and n.overlaps(m):overlaps.append(f'{m} overlaps {n}')
    return result('CIDR address analysis',f'{len(nets)} supplied networks; {len(overlaps)} overlapping pairs.',
        ['CIDR','First address','Last address','Total addresses','Standard AWS IPv4 usable'],rows,overlaps[:100]+([f'{len(overlaps)-100} additional overlapping pairs not displayed.'] if len(overlaps)>100 else []),
        'Standard IPv4 AWS subnet calculation reserves five addresses; exceptions and actual AWS validity/allocation are not assessed. Overlap alone is not a connectivity finding. Noncanonical CIDRs are rejected.','cidr')

def route(data):
    v=json.loads(data);require(isinstance(v,dict) and set(v)=={'destination','routes'},'Use destination and routes JSON fields.')
    require(isinstance(v['destination'],str),'Destination must be an IP address.')
    dest=ipaddress.ip_address(v['destination']); r=v['routes'];require(isinstance(r,list) and 1<=len(r)<=150,'Supply 1–150 explicit CIDR routes.')
    matches=[]
    for idx,entry in enumerate(r):
        require(isinstance(entry,dict) and set(entry)=={'cidr','target','state'},'Each route requires cidr, target and state.')
        n=network(entry['cidr']); target=entry['target'];state=entry['state']
        require(isinstance(target,str) and 0<len(target)<=120 and state in ('active','blackhole','unknown'),'Invalid target or state.')
        if dest.version==n.version and dest in n:matches.append((n.prefixlen,str(n),target,state))
    matches.sort(key=lambda x:-x[0]); best=[m for m in matches if m[0]==matches[0][0]] if matches else []
    summary='No matching explicit CIDR in supplied routes.' if not best else 'Equal-prefix ambiguity: inspect AWS route origin/priority.' if len(best)>1 else f'Most specific supplied route: {best[0][1]} → {best[0][2]} ({best[0][3]}).'
    return result('Route candidate lookup',summary,['CIDR','Target','State','Prefix length'],[[n,t,s,p] for p,n,t,s in matches],[],
        'One supplied table only. Prefix lists, route origins, propagated-route priority, actual associations, return routing, SGs and NACLs are not evaluated. Not proof of connectivity.','route')

def strings(v):
    return [v] if isinstance(v,str) else v if isinstance(v,list) and all(isinstance(x,str) for x in v) else []

def iam(data):
    v=json.loads(data);require(isinstance(v,dict) and 'Statement' in v,'Supply an IAM policy JSON document with Statement.')
    s=v['Statement'];s=[s] if isinstance(s,dict) else s;require(isinstance(s,list) and 1<=len(s)<=100,'Supply 1–100 statements.')
    rows=[]; notes=[]
    for i,x in enumerate(s,1):
        require(isinstance(x,dict) and x.get('Effect') in ('Allow','Deny'),'Each statement requires Allow or Deny Effect.')
        effect=x['Effect']; flags=[]; actions=strings(x.get('Action')); resources=strings(x.get('Resource'))
        if effect=='Allow':
            if any('*' in z or '?' in z for z in actions):flags.append('Action wildcard: review scope')
            if '*' in resources:flags.append('Resource wildcard: review service requirements')
            if 'NotAction' in x or 'NotResource' in x:flags.append('Complement expression: manual review')
            principal=x.get('Principal'); principal_values=strings(principal) if not isinstance(principal,dict) else [a for b in principal.values() for a in strings(b)]
            if any('*' in z for z in principal_values):flags.append('Wildcard principal: inspect trust/resource scope')
            if 'NotPrincipal' in x:flags.append('NotPrincipal: manual review')
            if 'Condition' in x:flags.append('Conditions present; not evaluated')
        else:flags.append('Deny statement: scope and applicability not evaluated')
        if not actions and 'NotAction' not in x:flags.append('Action missing or unsupported format')
        rows.append([i,effect,'; '.join(actions)[:180] or ('NotAction' if 'NotAction' in x else '—'),'; '.join(flags) or 'No supported lint flag'])
    return result('IAM policy review',f'{len(rows)} statements inspected for selected patterns. No access decision computed.', ['Statement','Effect','Actions (excerpt)','Review flags'],rows,notes,
        'Lint only, not IAM Access Analyzer or policy simulation. Actual authorization needs principal, resource, request context, resource policy, SCP/RCP, boundary, session policy and applicable conditions. Wildcards are not always defects.','iam')

def amount(s):
    require(isinstance(s,str) and len(s)<=32 and re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]{1,6})?|\.[0-9]{1,6})',s.strip()),'Use plain decimal costs, no exponents.')
    try: v=Decimal(s.strip())
    except (InvalidOperation,TypeError): raise ValueError('Costs must be plain decimal numbers.')
    require(v.is_finite() and abs(v)<=Decimal('1000000000') and v.as_tuple().exponent>=-6,'Use finite costs within ±1 billion and up to six decimals.')
    return v

def num(v):return format(v,'f')

def cost(data):
    reader=csv.DictReader(io.StringIO(data));require(reader.fieldnames==['service','baseline','current','currency','metric'],'Use exact header: service,baseline,current,currency,metric')
    agg=defaultdict(lambda:[Decimal(0),Decimal(0)]); units=set(); metrics=set()
    for i,row in enumerate(reader):
        require(i<300 and None not in row and all(v is not None for v in row.values()),'Malformed CSV or more than 300 rows.')
        service=row['service'].strip();cur=row['currency'].strip();metric=row['metric'].strip()
        require(0<len(service)<=100 and service.lower() not in ('total','grand total','subtotal') and cur in ('USD','INR','EUR','GBP') and metric in ('UnblendedCost','AmortizedCost','NetUnblendedCost','NetAmortizedCost','BlendedCost'),'Use service rows (no totals), supported currency and a consistent cost metric.')
        units.add(cur);metrics.add(metric);agg[service][0]+=amount(row['baseline']);agg[service][1]+=amount(row['current'])
    require(agg and len(units)==1 and len(metrics)==1,'All rows must use one currency and one cost metric.')
    cur=next(iter(units));metric=next(iter(metrics)); b=sum(x[0] for x in agg.values()); c=sum(x[1] for x in agg.values()); delta=c-b
    rows=[[k,num(v[0]),num(v[1]),num(v[1]-v[0]),f'{(v[1]-v[0])/v[0]*100:.2f}%' if v[0]>0 else 'N/A'] for k,v in sorted(agg.items(),key=lambda x:x[1][1]-x[1][0],reverse=True)]
    return result('Cost variance comparison',f'{cur} {num(b)} → {num(c)}; net variance {num(delta)} ({metric}).',['Service','Baseline','Current','Difference','Change'],rows,[],
        'Operator must supply matching date lengths, account scope, filters and cost basis. Credits/negative amounts are retained. Not an AWS bill forecast, savings promise or root cause. CSV is a normalized template, not an arbitrary Cost Explorer export.','cost')

def timestamp(s):
    require(isinstance(s,str),'Use ISO 8601 timestamps with timezone offsets.')
    t=datetime.fromisoformat(s.replace('Z','+00:00'));require(t.tzinfo is not None,'Timezone offset required.');return t

def backup(data):
    v=json.loads(data);require(isinstance(v,dict) and set(v)=={'as_of','resources'},'Supply as_of and resources.')
    asof=timestamp(v['as_of']);r=v['resources'];require(isinstance(r,list) and 1<=len(r)<=150,'Supply 1–150 resources.')
    rows=[];seen=set()
    for x in r:
        require(isinstance(x,dict) and set(x)=={'resource','rpo_hours','latest_completed_point'},'Each resource requires resource, rpo_hours and latest_completed_point.')
        label=x['resource'];rpo=x['rpo_hours'];p=x['latest_completed_point']
        require(isinstance(label,str) and 0<len(label)<=120 and label not in seen and type(rpo) in (int,float) and 0<rpo<=87600,'Invalid resource or RPO. Resource labels must be unique.');seen.add(label)
        if p is None: rows.append([label,rpo,'Unknown','No supplied completed point']);continue
        hours=(asof-timestamp(p)).total_seconds()/3600;require(hours>=0,'Recovery point cannot be newer than as_of.')
        rows.append([label,rpo,round(hours,2),'Outside supplied RPO threshold' if hours>rpo else 'Within supplied age threshold'])
    return result('Recovery point age review',f'{len(rows)} resources compared with operator-provided RPO targets.',['Resource alias','RPO hours','Point age hours','Observation'],rows,[],
        'Age is based only on supplied completed recovery point timestamps. Does not prove backup completeness, restorability, application consistency or RTO. Actual restore testing requires separately approved infrastructure and may incur AWS costs.','backup')

def result(title,summary,columns,rows,notes,limitation,tool):
    return {'title':title,'summary':summary,'columns':columns,'rows':rows,'notes':notes,'limitation':limitation,'reference':REFERENCES[tool],'mode':'local_transient','aws_calls':0,'ai_calls':0}
TOOLS={'cidr':cidr,'route':route,'iam':iam,'cost':cost,'backup':backup}
def register(app,protected):
    @app.post('/api/engineering',dependencies=protected)
    def evaluate(body:ToolInput):
        try:return TOOLS[body.tool](body.data)
        except (ValueError,TypeError,OverflowError,RecursionError):raise HTTPException(422,'Invalid tool input. Check the example format, limits, addresses, timestamps and required fields.') from None
