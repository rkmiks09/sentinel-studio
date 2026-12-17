"""Public, local knowledge; never indexes client evidence."""
import re, json, sqlite3
from pathlib import Path
from fastapi import Query
BASE='https://docs.aws.amazon.com/'
# Original engineering summaries, not full AWS documentation.
SEEDS=[
('alb','ALB unhealthy targets EC2 website down 502 503 504','elasticloadbalancing/latest/application/load-balancer-troubleshooting.html','Check target health reason, listener rules, target port/protocol and health-check path/matcher. Confirm application listening and ALB-to-target security group path; inspect NACL return traffic and metrics for the same time window. Do not widen access or restart until evidence supports it.'),
('ec2_state','EC2 instance lifecycle stopped pending terminated not running','AWSEC2/latest/UserGuide/ec2-instance-lifecycle.html','Identify the exact current lifecycle state and timestamp; review state reason if available and existing change history. A stopped or terminated instance is not equivalent to an unhealthy running instance. Do not start, stop or replace resources without approval.'),
('ec2_launch','EC2 instance launch start failure insufficient capacity','AWSEC2/latest/UserGuide/troubleshooting-launch.html','Capture the exact launch or start error, instance state reason, Region and availability zone. Separate capacity, quota, permission and configuration problems. Do not repeatedly retry or change instance type without authorization.'),
('ec2_stopping','EC2 instance stuck stopping shutdown','AWSEC2/latest/UserGuide/TroubleshootingInstancesStopping.html','Record duration in stopping state and available events. Escalate prolonged transitions through the approved support process; forcing a stop may risk data integrity.'),
('ec2_status','EC2 system instance attached EBS status checks','AWSEC2/latest/UserGuide/monitoring-system-instance-status-check.html','Identify which status check is impaired and the time window. System, instance and attached EBS checks have different meanings. Collect existing metrics and system logs before planning recovery.'),
('ssm','Systems Manager SSM Agent Session Manager TargetNotConnected','systems-manager/latest/userguide/session-manager-troubleshooting.html','Check managed-node online status, Region, agent state, instance profile and existing endpoint connectivity. Do not create endpoints or modify IAM as a diagnostic shortcut.'),
('ec2','EC2 instance unreachable status check SSH RDP','AWSEC2/latest/UserGuide/TroubleshootingInstances.html','Distinguish system, instance and attached EBS status checks; capture timestamps and recent changes. Verify route, security groups, NACL, OS firewall and listening service. Avoid reboot/stop until impact and recovery are approved.'),
('vpc','VPC networking route subnet NAT internet gateway connectivity','vpc/latest/userguide/VPC_Route_Tables.html','Inspect source and destination subnet associations, longest-prefix matching, route targets and return routes. Verify security groups and stateless NACLs separately. No route changes without impact assessment.'),
('sg','security group NACL firewall port connectivity','vpc/latest/userguide/vpc-security-groups.html','Compare effective rules for source and destination; security groups are stateful. Check both directions and ephemeral return ports for stateless NACLs. Avoid broad 0.0.0.0/0 rules.'),
('backup','AWS Backup failed job vault retention recovery point KMS','aws-backup/latest/devguide/troubleshooting.html','Collect job status and status message, resource ARN/type, plan rule, vault, role and encryption key policy metadata. Compare job time window and permissions. Never delete recovery points to fix a failed job.'),
('iam','IAM access denied policy SCP permission boundary role','IAM/latest/UserGuide/troubleshoot_access-denied.html','Identify principal, action, resource and context. Check identity and resource policies, explicit denies, SCP, permission boundary and session policy. Do not grant administrator access as a diagnostic shortcut.'),
('kms','KMS key encryption access denied grants','kms/latest/developerguide/key-policies.html','Check key state, Region, key policy, caller IAM permissions and applicable grants. Do not retrieve plaintext or change key policy without approval.'),
('rds','RDS database connection timeout Aurora SQL','AmazonRDS/latest/UserGuide/CHAP_Troubleshooting.html','Check database status, endpoint/port, subnet route and SG, DNS, connections and resource pressure. Separate authentication errors from transport errors. Avoid failover or reboot before approved impact review.'),
('cost','AWS cost spike billing FinOps Cost Explorer CSV','cost-management/latest/userguide/ce-what-is.html','Compare matching dates, linked account, service, Region and usage type. Separate usage from rate/credit changes. Use exported billing data; estimates must state assumptions, currency and time period.'),
('ebs','EBS volume disk full IOPS throughput snapshots','ebs/latest/userguide/ebs-volumes.html','Compare volume attachments, provisioned IOPS/throughput and workload metrics. OS filesystem utilization needs OS-level evidence. Snapshot metadata alone does not establish safe deletion.'),
('s3','S3 access denied bucket policy encryption','AmazonS3/latest/userguide/troubleshoot-403-errors.html','Check action, bucket/object resource, principal, bucket policy, ownership, public access block, endpoint policy and KMS if relevant. Never make a bucket public to test access.'),
('cloudwatch','CloudWatch alarm metrics missing data monitoring','AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html','Inspect namespace, dimensions, statistic, period, threshold and missing-data policy. Match metric timestamps and alarm state transitions; missing data does not prove an outage.'),
('trail','CloudTrail changes event history RCA audit','awscloudtrail/latest/userguide/view-cloudtrail-events.html','Compare event timestamps, identity, operation, Region and affected resource. A recent change is correlation, not proof of causation. Do not export secrets or raw sensitive request parameters.'),
('ecs','ECS service task stopped deployment container','AmazonECS/latest/developerguide/stopped-task-errors.html','Collect stopped reason, container exit code, deployment events, target health, image pull and execution role metadata. Check CPU/memory and logs without exposing environment secrets.'),
('eks','EKS Kubernetes pod pending crashloop networking','eks/latest/userguide/troubleshooting.html','Collect pod events, container status, node readiness, scheduling constraints, CNI and service endpoint evidence. Check RBAC and workload logs; avoid deleting workloads as first action.'),
('lambda','Lambda timeout error throttling concurrency','lambda/latest/dg/troubleshooting.html','Distinguish invocation errors, timeouts and throttles. Compare concurrency, duration, memory and dependency/network evidence. Never expose environment variables or function secrets.'),
('dns','Route 53 DNS resolution hosted zone record','Route53/latest/DeveloperGuide/troubleshooting.html','Check record name/type/value, authoritative name servers, public/private zone associations, TTL and resolver context. Test from the affected network; do not change records without rollback.'),
('vpn','site to site VPN tunnel down transit gateway','vpn/latest/s2svpn/VPN_Troubleshooting.html','Check tunnel state, both endpoints, route propagation, BGP state and relevant recent changes. Request sanitized customer gateway evidence; never request pre-shared keys.'),
('org','Organizations SCP Control Tower governance','organizations/latest/userguide/orgs_manage_policies_scps.html','Check applicable organization hierarchy and inherited SCPs. SCPs limit permissions; they do not grant permissions. Confirm delegated authority before changing policies.'),
('secrets','Secrets Manager rotation failed credentials','secretsmanager/latest/userguide/troubleshoot_rotation.html','Inspect rotation state, timestamps, rotation function metadata and network/IAM dependencies. Never retrieve or export secret values for diagnosis.'),
('efs','EFS NFS mount timeout file system performance','efs/latest/ug/troubleshooting-efs-mounting.html','Check mount target state and client DNS, route and port 2049 connectivity; compare security groups and mount options. Capture exact mount error. Do not create a mount target or change network rules before authorization.'),
('tgw','Transit Gateway TGW attachment propagation association blackhole','vpc/latest/tgw/how-transit-gateways-work.html','Identify ingress attachment route table association, longest matching route, destination attachment state and return path. Inspect propagation and static routes independently. Do not modify routes until impact is established.'),
('well','RCA incident runbook playbook operational excellence','wellarchitected/latest/operational-excellence-pillar/ops_ready_to_support_use_playbooks.html','Define symptom and time window, collect evidence, develop competing hypotheses, validate each, plan reversible approved change and record actual outcomes. Unknown evidence remains unknown.')]

SEEDS += [
 ('cidr_math','AWS subnet CIDR IPv4 reserved IP address sizing','vpc/latest/userguide/subnet-sizing.html','Calculate address ranges and compare overlapping networks before planning routes. Standard IPv4 AWS subnet sizing reserves five addresses; verify exceptions and actual allocation.'),
 ('route_priority','VPC route priority longest prefix match static propagated route','vpc/latest/userguide/route-tables-priority.html','Start with the most specific matching route. If equal prefixes or prefix lists are present, inspect route origin and the applicable AWS priority rules. Validate source association and return traffic independently.'),
 ('iam_evaluation','IAM explicit deny implicit deny effective policy evaluation','IAM/latest/UserGuide/reference_policies_evaluation-logic.html','Review identity, resource, organization, session and boundary policies applicable to the request. A wildcard lint warning is not an effective permission decision. Collect sanitized action and request context.'),
 ('cost_basis','FinOps amortized unblended cost metric comparison','cost-management/latest/userguide/ce-advanced.html','Match cost metrics, dates, filters and accounts before comparing spend. Investigate usage quantity and rate changes independently; account for credits and fees.'),
 ('restore_test','AWS Backup restore testing RTO RPO recovery integrity','aws-backup/latest/devguide/restore-testing.html','Compare supplied recovery-point age against the agreed RPO. A recent completed backup does not demonstrate restorability or RTO. Restore tests need separately approved resources and costs.'),
 ('s3_lifecycle','S3 lifecycle transition storage class cost increase','AmazonS3/latest/userguide/troubleshoot-lifecycle.html','Inspect transition requests, object sizes, minimum storage durations, retrieval patterns and storage overhead. Compare actual usage before changing retention or lifecycle rules.'),
 ('logs_retention','CloudWatch Logs log groups retention storage cost','AmazonCloudWatch/latest/logs/Working-with-log-groups-and-streams.html','Check log group retention and existing stored bytes, ingestion and query usage. Retention changes can remove evidence and require approval; deletion timing can be delayed.'),
 ('capacity','EC2 capacity reservation availability zone capacity planning','AWSEC2/latest/UserGuide/ec2-capacity-reservations.html','Distinguish capacity availability from quota and permission issues. Inspect existing reservations and workload constraints. Creating reservations may incur costs; no automatic action.')
]

SEEDS += [
 ('alb_target_health','ALB target health reason code timeout response code mismatch','elasticloadbalancing/latest/application/target-group-health-checks.html','Collect target health state, reason, port, protocol, health path and matcher. Compare target response with the expected success codes; verify the network and application independently.'),
 ('nlb_health','Network Load Balancer NLB target health TCP TLS UDP','elasticloadbalancing/latest/network/target-group-health-checks.html','Capture health state and configured health check. Verify listener protocol, target port and whether the application accepts traffic; check applicable security controls and source IP behavior.'),
 ('nat_gateway','NAT gateway connectivity port allocation timeout private subnet','vpc/latest/userguide/nat-gateway-troubleshooting.html','Check NAT state, subnet routing, internet gateway route, security controls and relevant existing metrics. Distinguish port exhaustion from routing and DNS issues. Creating additional NAT gateways may incur charges.'),
 ('vpc_endpoints','PrivateLink VPC interface endpoint private DNS SSM connectivity','vpc/latest/privatelink/interface-endpoints.html','Verify service name, Region, endpoint state, subnet placement, private DNS and security groups. Review endpoint policy and application DNS resolution. New endpoints may incur charges.'),
 ('direct_connect','Direct Connect BGP virtual interface down hybrid networking','directconnect/latest/UserGuide/troubleshooting.html','Capture connection and virtual interface states, peer status, BGP session details and recent changes from both sides. Coordinate with the network provider before changing production routing.'),
 ('rds_connect','RDS database endpoint connectivity timeout connection refused','AmazonRDS/latest/UserGuide/CHAP_Troubleshooting.html','Check instance status, endpoint port, source network, security groups and existing database connection metrics. Separate DNS, transport and authentication errors.'),
 ('rds_backup','RDS automated backup retention point in time recovery','AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html','Inspect retention settings, latest restorable time and recovery requirements. Do not assume a restore will meet recovery objectives without separately approved testing.'),
 ('backup_jobs','AWS Backup list jobs status failed expired completed','aws-backup/latest/APIReference/API_ListBackupJobs.html','Identify job state, protected resource alias, start and end timestamps and error classification. Check the plan, selection, role and vault metadata; never export sensitive job details unnecessarily.'),
 ('backup_vaults','AWS Backup vault lock retention recovery points','aws-backup/latest/devguide/vault-lock.html','Check vault lock status, minimum and maximum retention, plan rules and recovery point metadata. Never attempt to bypass retention or modify locked protection without authorization.'),
 ('cloudwatch_agent','CloudWatch agent missing metrics logs Linux Windows','AmazonCloudWatch/latest/monitoring/troubleshooting-CloudWatch-Agent.html','Check agent status, configuration, Region, role metadata, and existing connectivity. Capture sanitized logs; enabling new metrics or logging may incur charges.'),
 ('iam_boundary','IAM permissions boundary role policy access denied','IAM/latest/UserGuide/access_policies_boundaries.html','Inspect the boundary alongside identity policy and applicable resource and organization policies. A boundary sets a maximum permission scope and is not a standalone grant.'),
 ('iam_access_analyzer','IAM Access Analyzer policy validation findings','IAM/latest/UserGuide/access-analyzer-policy-validation.html','Review policy validation findings and relevant access context. Static lint results are not proof of effective authorization; verify using approved methods.'),
 ('ebs_performance','EBS performance latency queue IOPS throughput','ebs/latest/userguide/ebs-performance.html','Compare existing volume metrics and instance limits over the same time window. Distinguish volume-level limits from OS or workload constraints before recommending changes.'),
 ('route53_health','Route 53 DNS health check failover routing','Route53/latest/DeveloperGuide/dns-failover.html','Check record policy, health association, DNS response and caching from the affected network. Avoid modifying failover or health check resources without approved change and cost review.'),
 ('cloudfront','CloudFront origin error 502 503 504','AmazonCloudFront/latest/DeveloperGuide/troubleshooting-response-errors.html','Identify viewer error and origin response separately. Check origin DNS, TLS, timeout settings and existing logs. Do not invalidate cache or change distributions without approval.'),
 ('s3_encryption','S3 server side encryption KMS permissions','AmazonS3/latest/userguide/UsingKMSEncryption.html','Review encryption configuration, key policy and authorized principal metadata. Do not retrieve objects or plaintext keys solely for diagnosis.'),
]

def tokens(q):return [x for x in re.findall(r'[a-z0-9]+',q.lower()) if len(x)>2 and x not in {'the','and','for','with','not','how','aws','please','from','this','that','are','can','hai','kya'}][:80]

def search(q,limit=5,cache_path=None):
    terms=set(tokens(q)); rows=[]
    for i,title,path,summary in SEEDS:
        t=set(tokens(title)); s=set(tokens(summary)); score=3*len(t&terms)+len(s&terms)
        if score:rows.append({'id':i,'title':title,'url':BASE+path,'summary':summary,'score':score,'type':'original troubleshooting summary'})
    if cache_path and Path(cache_path).is_file() and terms:
        try:
            with sqlite3.connect(cache_path,timeout=2) as c:
                for i,title,url,stamp,body in c.execute('SELECT id,title,url,fetched_at,body FROM public_docs'):
                    # Only fixed official references are rendered or included in prompts.
                    if not any(i==x[0] and url==BASE+x[2] for x in SEEDS):continue
                    segments=paragraph_chunks(body)
                    scored=[(len(terms&set(tokens_for_doc(x))),x) for x in segments]
                    if not scored:continue
                    n,snippet=max(scored,key=lambda x:x[0])
                    if n>=2:rows.append({'id':i+'-cached','title':title+' / cached excerpt','url':url,'summary':snippet,'score':n*2+1,'type':'cached public documentation excerpt','fetched_at':stamp})
        except sqlite3.Error:pass
    return sorted(rows,key=lambda r:(-r['score'],r['id']))[:limit]

def paragraph_chunks(body):
    # Build snippets from complete lines/sentences; mark exceptionally long lines as excerpts.
    units=[]
    for line in body.splitlines():
        units.extend(re.split(r'(?<=[.!?])\s+',line.strip()))
    chunks=[]; cur=''
    for unit in units:
        if not unit:continue
        if len(unit)>900:
            if cur:chunks.append(cur);cur=''
            cut=unit.rfind(' ',0,880)
            chunks.append(unit[:cut if cut>0 else 880]+' … [excerpt]')
        elif len(cur)+len(unit)+1>900:
            if cur:chunks.append(cur)
            cur=unit
        else:cur=(cur+' '+unit).strip()
    if cur:chunks.append(cur)
    return chunks

def tokens_for_doc(text):return re.findall(r'[a-z0-9]+',text.lower())

def cache_for(db):return Path(db.path).parent/'public_knowledge.sqlite3' 

def register(app,protected,db):
    @app.get('/api/knowledge',dependencies=protected)
    def find(q:str=Query(min_length=2,max_length=6000)):
        return {'results':search(q,cache_path=cache_for(db)),'total_topics':len(SEEDS),'coverage':'Starter summaries and any locally cached official pages; not full AWS documentation. Check source freshness.'}
