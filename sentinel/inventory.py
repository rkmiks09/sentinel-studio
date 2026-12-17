"""Deterministic local checks; flags are observations, not diagnoses."""
def assess(package):
    inv=package['inventory']; results=[]
    def add(rule,resource,observation,next_check):
        if len(results)<100:results.append({'rule':rule,'resource':str(resource)[:80],'observation':observation,'next_check':next_check})
    for r in inv.get('describe_volumes',[]):
        if not isinstance(r,dict):continue
        if r.get('encrypted') is False:add('EBS_ENCRYPTION',r.get('id'),'Volume reported unencrypted','Confirm data classification and approved encryption migration plan.')
        if r.get('state')=='available':add('EBS_UNATTACHED',r.get('id'),'Volume reported unattached','Confirm owner, recovery requirements and billing before considering deletion; this is not proof of waste.')
    for r in inv.get('describe_instances',[]):
        if isinstance(r,dict) and r.get('public_ip_present') is True:add('EC2_PUBLIC_IP',r.get('id'),'Public IPv4 address reported','Check intended exposure, routing and security controls; public address alone does not establish exposure.')
    for r in inv.get('describe_security_groups',[]):
        if not isinstance(r,dict):continue
        rules=r.get('ingress',[])
        if not isinstance(rules,list):continue
        for rule in rules:
            if not isinstance(rule,dict):continue
            if rule.get('world_ipv4') is True or rule.get('world_ipv6') is True:
                start,end=rule.get('from_port'),rule.get('to_port')
                admin=rule.get('protocol')=='-1' or (type(start) is int and type(end) is int and (start<=22<=end or start<=3389<=end))
                add('SG_WORLD_ADMIN' if admin else 'SG_WORLD_INGRESS',r.get('id'),'World-source ingress rule reported (includes administrative port or all protocols)' if admin else 'World-source ingress rule reported','Check intended access, attached interfaces and routing. Never remove a rule without approved impact review.')
    for r in inv.get('describe_db_instances',[]):
        if not isinstance(r,dict):continue
        if r.get('encrypted') is False:add('RDS_ENCRYPTION',r.get('id'),'DB instance reported unencrypted','Confirm data classification and approved migration options; do not change the database.')
        if r.get('publicly_accessible') is True:add('RDS_PUBLIC_SETTING',r.get('id'),'PubliclyAccessible flag is true','Inspect subnet, route and security controls; this flag alone is not proof of public reachability.')
        if r.get('backup_retention_days')==0:add('RDS_RETENTION_ZERO',r.get('id'),'Reported automated backup retention is zero','Verify actual protection and recovery objectives; no backup configuration change authorized.')
    for r in inv.get('describe_load_balancers',[]):
        if isinstance(r,dict) and r.get('state') in ('failed','active_impaired'):add('ELB_STATE',r.get('id'),'Load balancer reports '+r['state'],'Request target health, listener, event and relevant metric evidence; state does not identify root cause.')
    return results

def dependencies(package):
    """Bounded graph of reported relationships, not a reachability proof."""
    inv=package.get('inventory',{}); nodes={}; links=[]; omitted=0
    for op,rows in inv.items():
        for row in rows:
            ident=row.get('id')
            if isinstance(ident,str) and ident and len(ident)<=100 and len(nodes)<500:
                nodes.setdefault(ident,{'id':ident,'type':op.removeprefix('describe_'),'observed':True})
    def edge(source,target,kind):
        nonlocal omitted
        if not isinstance(source,str) or source not in nodes or not isinstance(target,str) or not target or len(target)>100:return
        if len(links)>=1000:omitted+=1;return
        if target not in nodes:
            if len(nodes)>=500:omitted+=1;return
            nodes[target]={'id':target,'type':'unresolved_reference','observed':False}
        item={'source':source,'target':target,'relationship':kind}
        if item not in links:links.append(item)
    for op,rows in inv.items():
        for row in rows:
            ident=row.get('id')
            for key,kind in [('vpc','belongs_to_vpc'),('subnet','in_subnet')]:edge(ident,row.get(key),kind)
            for key,kind in [('security_groups','uses_security_group'),('volumes','attached_volume'),('subnets','associated_subnet')]:
                vals=row.get(key,[])
                if isinstance(vals,list):
                    for v in vals:edge(ident,v,kind)
    return {'nodes':list(nodes.values()),'edges':links,'omitted_edges':omitted,'warning':'Imported relationships only; partial inventory and per-run pseudonyms. Not a connectivity, exposure or blast-radius proof.'}
