"""Deterministic diagnostic plans. No inference, no AWS calls, no state changes."""
from .knowledge import SEEDS
# Each item is a proposed check, not a finding. Navigation can vary by console version.
PLANS = {
 'ec2_state': [
 ('Titan','Identify exact EC2 lifecycle state','EC2 → Instances → select instance → Details','Instance alias, Region, exact state (pending/running/stopping/stopped/shutting-down/terminated), state transition reason if shown, and when state changed','Do not start, stop, reboot or recreate the instance; do not assume a stopped instance is a failed running instance.'),
 ('Chronos','Correlate lifecycle change with existing events','CloudTrail → Event history; EC2 → Events','Existing StartInstances, StopInstances or TerminateInstances events, timestamps, sanitized actor and scheduled events; distinguish correlation from causality','Do not create a trail, expose raw identities or change schedules.'),
 ('Titan','Branch on the reported state','EC2 → Instances → Details; existing Auto Scaling activity where applicable','For stopped: state reason and expected schedule; pending: elapsed time and launch errors; terminated: termination reason and replacement/backup context; running: status checks and reachability','A terminated instance cannot be restarted. Review approved recovery options instead; no automatic remediation.'),
 ],
 'ec2_launch': [
 ('Titan','Capture the exact start or launch error','EC2 → Instances → Details; existing launch error notification','Exact error code/message, current state and state reason, Region and availability zone','No repeated launch or start attempts.'),
 ('Shield','Distinguish permission, capacity, quota and configuration failures','Existing EC2 error details; Service Quotas or IAM console if relevant and authorized','Relevant quota/usage, sanitized permission error or configuration metadata; collect only applicable evidence','Do not request quota increases, change IAM, type or placement without approval.'),
 ],
 'ec2_stopping': [
 ('Titan','Confirm transition duration and state','EC2 → Instances → Details; EC2 → Events','Exact stopping duration, state reason and scheduled events','Never force-stop solely from this checklist; review data integrity and escalation.'),
 ('Chronos','Review the existing stop event and incident timeline','CloudTrail → Event history','Stop event timestamp and sanitized caller; approved change window','No new trails or force-stop operation.'),
 ],
 'ec2_status': [
 ('Titan','Identify which status check failed','EC2 → Instances → Status checks','System, instance and attached EBS check results, time window and instance state','Do not reboot or stop until impact and recovery are approved.'),
 ('Pulse','Review corresponding existing metrics and logs','CloudWatch → Metrics; EC2 → Monitor and troubleshoot → Get system log where applicable','Existing status metrics and sanitized OS boot/system log, matching timestamps','Do not enable additional paid telemetry.'),
 ],
 'ssm': [
 ('Titan','Check managed node and agent state','Systems Manager → Fleet Manager / managed nodes; EC2 → Instances','Same Region, managed-node online state, exact Session Manager error and existing agent status','Do not install or restart agent without approval.'),
 ('Shield','Inspect existing instance profile permissions','EC2 → Instance details → IAM role; IAM → Roles','Sanitized attached role and relevant SSM permissions','Do not attach or broaden a role automatically.'),
 ('Nexus','Inspect existing SSM endpoint path','VPC → Endpoints, route tables and security groups','Applicable regional SSM endpoint connectivity, DNS and HTTPS access from the node','Do not create interface endpoints or NAT gateways; potential charges apply.'),
 ],
'alb': [
 ('Nexus','Inspect target health reason','EC2 → Target Groups → select target group → Targets','Target status, reason code, affected target count and time window','Read-only; do not deregister targets.'),
 ('Titan','Check listener and health-check configuration','EC2 → Load Balancers → Listeners and rules; Target Groups → Health checks','Listener rule destination, target protocol/port, health-check path and matcher','Do not change health check to mask application failure.'),
 ('Titan','Check application readiness','Existing approved OS access or application monitoring','Process/listening port, local response to health-check path, application logs with timestamps','Do not restart or install tools without approval.'),
 ('Shield','Trace security controls','EC2 → Security Groups; VPC → Network ACLs and Subnets','ALB and target security groups, target port, relevant NACL return path','Do not broaden inbound rules.'),
 ('Pulse','Correlate metrics and changes','CloudWatch → Metrics; CloudTrail → Event history','Existing target health and error metrics, recent change timestamps','Use existing console data; do not enable new telemetry.'),
],
'backup': [
 ('Vault','Read failed job status','AWS Backup → Jobs → Backup jobs','Status message, resource type, job window and role alias','Do not retry or delete recovery points yet.'),
 ('Vault','Check backup assignment and rule','AWS Backup → Backup plans → resource assignments and rules','Plan assignment, schedule, lifecycle and vault metadata','Avoid editing production retention.'),
 ('Shield','Check key and role permissions','KMS → Customer managed keys; IAM → Roles','Relevant key state and redacted policies; no secret values','No permission changes before authorization.'),
],
'cost': [
 ('Ledger','Compare matching billing periods','Billing and Cost Management → Cost Explorer','Existing CSV export grouped by service, Region, usage type and account alias','Do not call paid Cost Explorer APIs.'),
 ('Ledger','Distinguish price, quantity and credits','Billing → Bills and exported usage','Units, usage dates, rates, credits and currency','Do not estimate savings without usage and pricing evidence.'),
 ('Optimus','Check possible resource drivers','Relevant service inventory or sanitized collector export','Resource state, capacity and utilization evidence','No rightsizing or deletion without impact assessment.'),
],
'iam': [
 ('Shield','Identify denied action and principal','IAM → Roles or Users; existing error details','Redacted principal alias, action, resource type and request context','Do not share access keys or grant administrator access.'),
 ('Shield','Compare authorization boundaries','IAM → Policies; Organizations → Policies if authorized','Identity/resource policies, permission boundary, session policy and SCP if applicable','Explicit deny takes precedence; no production policy edits.'),
],
'ec2': [
 ('Titan','Identify instance and status check symptoms','EC2 → Instances → Status checks','Instance state, status checks, time and recent changes','Do not stop or reboot before approval.'),
 ('Nexus','Check connectivity path','EC2 → instance Networking; VPC → Route tables and Network ACLs','Subnet, route targets, relevant security rules and source network','Do not open SSH/RDP to the world.'),
 ('Pulse','Check resource pressure','CloudWatch → Metrics; existing OS monitoring','CPU, disk and network metrics; application/OS evidence','Do not enable new paid monitoring.'),
],
'vpc': [
 ('Nexus','Map the forward and return paths','VPC → Subnets → Route tables; Transit Gateway where relevant','Source/destination CIDRs, associations and next hops','No route or attachment changes.'),
 ('Shield','Check network filtering','VPC → Security groups and Network ACLs','Applicable port/protocol rules and return traffic rules','No broad rules or firewall bypass.'),
],
'efs': [
 ('Titan','Identify mount error and mount target','EFS → File systems → Network','Mount error, mount target state, availability zone and mount method','Do not recreate mount targets.'),
 ('Nexus','Check NFS connection path','VPC → Security groups, route tables and network ACLs','Relevant TCP 2049 access, client DNS and source/destination routing','Do not broadly open NFS ports.'),
 ('Pulse','Check performance symptoms separately','CloudWatch → Metrics → EFS','Existing throughput and client workload metrics; exact incident time','Do not enable monitoring or change throughput mode without cost review.'),
],
 'tgw': [
 ('Nexus','Inspect association for traffic ingress','VPC → Transit gateway attachments and route tables → Associations','Source attachment state, associated route table and destination CIDR','Do not change associations.'),
 ('Nexus','Inspect forwarding route and reverse path','Transit gateway route tables → Routes and Propagations; VPC → Route tables','Matched route, blackhole flag, target attachment, destination return route','No route changes without approved impact and rollback.'),
],
 'rds': [
 ('Matrix','Identify database condition','RDS → Databases → instance → Connectivity & security','Status, engine, endpoint/port and exact client error','Do not reboot or fail over.'),
 ('Nexus','Trace connectivity and security','RDS subnet group; VPC → Security groups and routes','Client source, routing, DNS and DB port rule','Do not expose database publicly.'),
 ('Pulse','Compare connection and resource metrics','RDS → Monitoring','Existing connection count, CPU, memory and event timestamps','Do not enable additional monitoring without review.'),
],
 'ecs': [
 ('Docker','Inspect stopped task and deployment events','ECS → Clusters → Services → Events; Tasks → stopped task','Stop reason, container exit code and event timeline; redacted','Do not force deploy or restart yet.'),
 ('Nexus','Inspect target health and dependency access','EC2 → Target Groups; VPC → subnets and security groups','Task ENI routing and target health; execution role metadata for image access','No security or IAM expansion.'),
],
 'ebs': [
 ('Titan','Identify storage attachment and capacity','EC2 → Volumes','Volume state, type, attachment, provisioned IOPS/throughput','No detach or resize without backup and impact review.'),
 ('Pulse','Compare storage and OS evidence','CloudWatch → Metrics → EBS; existing OS monitoring','Existing volume metrics and filesystem utilization, same time window','Do not infer disk-full from EBS capacity alone.'),
],
 's3': [
 ('Shield','Identify denied action and effective controls','S3 → Buckets → Permissions; IAM → Roles','Action, sanitized resource alias, identity/bucket policy, ownership, encryption and endpoint policy if relevant','Never make bucket public or retrieve objects for diagnosis.'),
],
 'dns': [
 ('Nexus','Compare authoritative and affected resolver answers','Route 53 → Hosted zones; existing approved DNS lookup','Record type, TTL, public/private association and resolver context','No record changes without rollback.'),
],
 'vpn': [
 ('Nexus','Compare tunnel and routing state','VPC → Site-to-Site VPN connections → Tunnel details','Tunnel status, BGP state, advertised routes, timestamp; no pre-shared keys','No tunnel reset or route change.'),
],
 'kms': [
 ('Shield','Inspect key state and permissions','KMS → Customer managed keys; IAM → Roles','Key status, Region, relevant redacted key and identity policies, grant metadata','Never retrieve decrypted values or edit policy without approval.'),
],
 'cloudwatch': [
 ('Pulse','Check alarm dimensions and time alignment','CloudWatch → Alarms → selected alarm','Namespace, metric, dimension, statistic, period, evaluation settings, missing-data treatment','Do not treat missing data as confirmed failure.'),
],
 'trail': [
 ('Chronos','Inspect available change history','CloudTrail → Event history','Event time, operation, affected resource alias and sanitized identity','Do not export unredacted event bodies or enable a new trail.'),
],
}

def structured(results):
    known={x[0]:x for x in SEEDS}; seen=set(); steps=[]
    for row in results:
        topic=row['id'].removesuffix('-cached')
        if topic in seen or topic not in known:continue
        seen.add(topic)
        if len(seen)>3:break
        _,title,path,summary=known[topic]
        tasks=PLANS.get(topic,[('Oracle','Review relevant diagnostic checks','Open relevant service console and official reference','Current symptom, timestamp, redacted configuration and matching diagnostic evidence', 'No changes until impact and permissions are reviewed.')])
        for agent,action,nav,evidence,risk in tasks:
            steps.append(dict(agent=agent,action=action,navigation=nav,evidence=evidence,risk=risk,reference='https://docs.aws.amazon.com/'+path,topic=title))
    return {'diagnosis':'Insufficient evidence — root cause not established.', 'steps':steps,'validation':'Compare before/after evidence in the same time window; record actual result. No corrective change proposed or executed by this offline plan.', 'rollback':'Not applicable to read-only checks. Any later change requires an approved, resource-specific rollback plan.', 'cost':'Offline plan makes no paid AI or AWS calls. Console operations may have their own pricing; use existing evidence and avoid enabling services.'}


def investigation_plan(question,notes=(),cache_path=None):
    from .intent import route
    from .knowledge import search, BASE
    intent=route(question,notes)
    query=question+' '+ ' '.join(notes)
    references=search(query,8,cache_path=cache_path)
    seed={x[0]:x for x in SEEDS}
    def seed_row(key):
        i,title,path,summary=seed[key]
        return {'id':i,'title':title,'url':BASE+path,'summary':summary,'score':0,'type':'routed troubleshooting summary'}
    ordered=[seed_row(key) for key in [intent['primary'],*intent['secondary']] if key in seed]
    # Only explicit routed topics generate diagnostic steps; retrieval stays supplementary.
    plan=structured(ordered)
    plan['intent']=intent
    if plan['steps']:
        first=plan['steps'][0]
        plan['next_evidence']={'agent':first['agent'],'request':first['evidence'],'navigation':first['navigation'],'safety':first['risk']}
        # Acknowledge a state already reported by the operator, without treating it as verified.
        state=intent['reported_state']
        if state and intent['primary'] in ('ec2_state','ec2_stopping','ec2'):
            prompts={
                'stopped':'Please share the state transition reason if available, approximate stop time, and relevant existing StopInstances event or expected stop schedule.',
                'pending':'Please share how long it has been pending, the current state reason and any existing launch error.',
                'terminated':'Please share the termination time and available reason or existing TerminateInstances event; confirm whether approved replacement or backup exists.',
                'stopping':'Please share how long the transition has lasted, any state reason and relevant scheduled events.',
                'shutting-down':'Please share transition time and existing termination event; do not attempt to restart the terminating instance.',
                'running':'Please share the current system, instance and attached EBS status checks where available, plus the exact remaining symptom.'}
            if state in prompts:plan['next_evidence']['request']=prompts[state]
        if intent['primary']=='alb':
            # Exact reported reason codes are evidence requests, not independently established facts.
            import re
            for note in reversed([question,*notes]):
                matches=re.findall(r'\b(?:Target\.ResponseCodeMismatch|Target\.Timeout|Target\.FailedHealthChecks|Target\.NotInUse|Elb\.InitialHealthChecking)\b',note,re.I)
                if not matches:continue
                reason=matches[-1].lower()
                branches={
                    'target.responsecodemismatch':(1,'You reported Target.ResponseCodeMismatch. Share the health-check path, matcher and observed HTTP response code from an existing approved check. Do not change the matcher simply to mark a failing application healthy.'),
                    'target.timeout':(2,'You reported Target.Timeout. Share the health-check timeout and port, whether the application is listening, and existing local response timing or logs. Also provide the ALB-to-target security group path. A timeout alone does not prove a network fault.'),
                    'target.failedhealthchecks':(1,'You reported Target.FailedHealthChecks. Share target protocol, port, health-check settings and existing application logs for the failing time window.'),
                    'target.notinuse':(1,'You reported Target.NotInUse. Share the target group listener/rule association, target availability zone and enabled load balancer zones.'),
                    'elb.initialhealthchecking':(0,'You reported initial health checking. Share registration time, current state and health-check interval; distinguish initialization from sustained failure.')}
                idx,request=branches[reason];step=plan['steps'][idx];plan['next_evidence']={'agent':step['agent'],'request':request,'navigation':step['navigation'],'safety':step['risk']};break
    else:
        plan['next_evidence']={'agent':'Atlas','request':'Which AWS service is affected, what is the exact error or state, and when did it start?','navigation':'Identify the affected service and account/Region alias.','safety':'Do not make changes based on an unclassified symptom.'}
    primary_ids={r['id'] for r in ordered}
    refs=ordered+[r for r in references if r['id'].removesuffix('-cached') in primary_ids and r['id'].endswith('-cached')]
    # Include secondary explicitly routed topics even if lexical search misses them.
    return plan,refs[:8]
