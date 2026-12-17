"""Compare two locally imported inventories. No network, model or AWS access."""
import re,json
from datetime import datetime
from .collector import OPERATIONS

FIELDS={
 'describe_instances':('type','state','vpc','subnet','security_groups','volumes','public_ip_present'),
 'describe_volumes':('type','size_gib','state','encrypted','iops','throughput'),
 'describe_vpcs':('state','default'),
 'describe_subnets':('vpc','available_ips','public_ip_on_launch','state'),
 'describe_security_groups':('vpc','ingress','egress'),
 'describe_route_tables':('vpc','routes','subnets'),
 'describe_load_balancers':('type','scheme','state','vpc','subnets','security_groups'),
 'describe_target_groups':('vpc','target_type','protocol','port','health_protocol','load_balancers'),
 'describe_db_instances':('engine','status','class','encrypted','multi_az','publicly_accessible','backup_retention_days'),
 'list_backup_plans':(),
 'list_backup_vaults':('recovery_points','locked'),
}

def timestamp(p):
    try:
        t=datetime.fromisoformat(p['collected_at'].replace('Z','+00:00'))
        if t.tzinfo is None:raise ValueError()
        return t
    except (KeyError,ValueError,TypeError,AttributeError):raise ValueError('Both inventories need valid timezone-aware collection timestamps') from None

def canonical(v):
    if isinstance(v,list):return sorted((canonical(x) for x in v),key=lambda x:json.dumps(x,sort_keys=True))
    if isinstance(v,dict):return {k:canonical(x) for k,x in sorted(v.items())}
    return v

def complete_rows(p,op):
    rows=p.get('inventory',{}).get(op)
    records=[x for x in p.get('audit',[]) if isinstance(x,dict) and x.get('operation')==op]
    if not isinstance(rows,list) or len(records)!=1 or records[0].get('status')!='complete' or type(records[0].get('count')) is not int or records[0]['count']!=len(rows):return None
    result={}
    for r in rows:
        if not isinstance(r,dict):return None
        i=r.get('id')
        if not isinstance(i,str) or not re.fullmatch(r'ref-[0-9a-f]{16}',i) or i in result:return None
        result[i]=r
    return result

def compare(before,after):
    n=before.get('identity_namespace')
    if not isinstance(n,str) or not re.fullmatch(r'[0-9a-f]{32}',n) or n!=after.get('identity_namespace'):raise ValueError('Snapshots need matching stable account-key namespaces; old per-run pseudonyms cannot be compared')
    region=before.get('region')
    if not isinstance(region,str) or not re.fullmatch(r'[a-z]{2}(?:-[a-z0-9]+)+-\d+',region) or region!=after.get('region'):raise ValueError('Snapshots must use the same valid AWS Region')
    if timestamp(before)>=timestamp(after):raise ValueError('Baseline must have an earlier collection timestamp')
    counts={'newly_observed':0,'not_observed':0,'changed':0}; changes=[]; skipped=[]; compared=[]
    def record(kind,op,i,fields=None):
        counts[kind]+=1
        if len(changes)<200:changes.append({'kind':kind,'operation':op,'resource':i,'fields':fields or []})
    for op in OPERATIONS:
        b,a=complete_rows(before,op),complete_rows(after,op)
        if b is None or a is None:skipped.append(op);continue
        compared.append(op)
        for i in sorted(a.keys()-b.keys()):record('newly_observed',op,i)
        for i in sorted(b.keys()-a.keys()):record('not_observed',op,i)
        for i in sorted(a.keys()&b.keys()):
            fields=[k for k in FIELDS[op] if k in a[i] and k in b[i] and canonical(a[i][k])!=canonical(b[i][k])]
            if fields:record('changed',op,i,fields)
    return {'region':region,'before':before['collected_at'],'after':after['collected_at'],'counts':counts,'compared_operations':compared,'skipped_operations':skipped,'changes':changes,'omitted_changes':sum(counts.values())-len(changes),'warning':'Operator-supplied snapshots; namespace is not proof of account identity. Only operations reported complete in both are compared. Not observed does not prove deletion. Only shared supported fields are compared; no AWS actions or root-cause confirmation.'}
