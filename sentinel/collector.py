"""Standalone, explicit operator-run collector. Plan is the default and uses no AWS SDK.
Strict mode blocks all currently unverified operations. The optional reviewed mode
requires a customer-authorized, dated pricing review; it is not a zero-charge guarantee.
"""
import argparse, json, os, hashlib, hmac, re
from datetime import date, datetime, timezone
from pathlib import Path

OPERATIONS={
'describe_instances':('Reservations','DescribeInstances'),
'describe_volumes':('Volumes','DescribeVolumes'),
'describe_vpcs':('Vpcs','DescribeVpcs'),
'describe_subnets':('Subnets','DescribeSubnets'),
'describe_security_groups':('SecurityGroups','DescribeSecurityGroups'),
'describe_route_tables':('RouteTables','DescribeRouteTables'),
'describe_load_balancers':('LoadBalancers','DescribeLoadBalancers'),
'describe_target_groups':('TargetGroups','DescribeTargetGroups'),
'describe_db_instances':('DBInstances','DescribeDBInstances'),
'list_backup_plans':('BackupPlansList','ListBackupPlans'),
'list_backup_vaults':('BackupVaultList','ListBackupVaults'),
}
REFERENCE='https://aws.amazon.com/ec2/pricing/on-demand/'
MAX_PAGES=10
EXTRA={
 'describe_load_balancers':('elbv2','elasticloadbalancing','PageSize','Marker','NextMarker','https://aws.amazon.com/elasticloadbalancing/pricing/','https://docs.aws.amazon.com/elasticloadbalancing/latest/APIReference/API_DescribeLoadBalancers.html'),
 'describe_target_groups':('elbv2','elasticloadbalancing','PageSize','Marker','NextMarker','https://aws.amazon.com/elasticloadbalancing/pricing/','https://docs.aws.amazon.com/elasticloadbalancing/latest/APIReference/API_DescribeTargetGroups.html'),
 'describe_db_instances':('rds','rds','MaxRecords','Marker','Marker','https://aws.amazon.com/rds/pricing/','https://docs.aws.amazon.com/AmazonRDS/latest/APIReference/API_DescribeDBInstances.html'),
 'list_backup_plans':('backup','backup','MaxResults','NextToken','NextToken','https://aws.amazon.com/backup/pricing/','https://docs.aws.amazon.com/aws-backup/latest/APIReference/API_ListBackupPlans.html'),
 'list_backup_vaults':('backup','backup','MaxResults','NextToken','NextToken','https://aws.amazon.com/backup/pricing/','https://docs.aws.amazon.com/aws-backup/latest/APIReference/API_ListBackupVaults.html'),
}
def spec(op):
    return EXTRA.get(op,('ec2','ec2','MaxResults','NextToken','NextToken',REFERENCE,'https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_'+OPERATIONS[op][1]+'.html'))

def plan(region):
    return {'mode':'strict-plan','region':region,'aws_calls':0,'operations':[{'operation':op,'iam_action':spec(op)[1]+':'+name,'api_reference':spec(op)[6],'pricing_reference':spec(op)[5],'pricing_status':'unverified; blocked','maximum_pages':MAX_PAGES} for op,(_,name) in OPERATIONS.items()], 'warning':'Read-only is not equivalent to free. No live operation verified for strict zero-cost collection.'}

def reviewed(review,region):
    if review.get('region')!=region or not review.get('authorized') or not review.get('execution_environment_reviewed'):raise ValueError('Review must authorize this Region and execution environment')
    today=date.today(); verified=date.fromisoformat(review['review_date']); age=(today-verified).days
    if not 0<=age<=30:raise ValueError('Review expired or future dated')
    ops=review.get('operations',{})
    if not isinstance(ops,dict) or not ops:raise ValueError('No reviewed operations')
    for op,rec in ops.items():
        if op not in OPERATIONS or not isinstance(rec,dict) or rec.get('no_additional_charge_confirmed') is not True or not isinstance(rec.get('pricing_evidence'),str) or len(rec['pricing_evidence'].strip())<20:raise ValueError('Missing operation-specific operator pricing evidence')
    return list(ops)

def mask(key,value):return 'ref-'+hmac.new(key,str(value).encode(),hashlib.sha256).hexdigest()[:16] if value else None

def summarize(op,rows,key):
    result=[]
    for r in rows:
        if op=='describe_instances':
            for x in r.get('Instances',[]):
                result.append({'id':mask(key,x.get('InstanceId')),'type':x.get('InstanceType'),'state':x.get('State',{}).get('Name'),'vpc':mask(key,x.get('VpcId')),'subnet':mask(key,x.get('SubnetId')),'security_groups':[mask(key,y.get('GroupId')) for y in x.get('SecurityGroups',[])],'volumes':[mask(key,y.get('Ebs',{}).get('VolumeId')) for y in x.get('BlockDeviceMappings',[])], 'public_ip_present':bool(x.get('PublicIpAddress'))})
        elif op=='describe_volumes':result.append({'id':mask(key,r.get('VolumeId')),'type':r.get('VolumeType'),'size_gib':r.get('Size'),'state':r.get('State'),'encrypted':r.get('Encrypted'),'iops':r.get('Iops'),'throughput':r.get('Throughput')})
        elif op=='describe_vpcs':result.append({'id':mask(key,r.get('VpcId')),'state':r.get('State'),'default':r.get('IsDefault')})
        elif op=='describe_subnets':result.append({'id':mask(key,r.get('SubnetId')),'vpc':mask(key,r.get('VpcId')),'available_ips':r.get('AvailableIpAddressCount'),'public_ip_on_launch':r.get('MapPublicIpOnLaunch'),'state':r.get('State')})
        elif op=='describe_security_groups':
            def rules(entries):return [{'protocol':x.get('IpProtocol'),'from_port':x.get('FromPort'),'to_port':x.get('ToPort'),'world_ipv4':any(y.get('CidrIp')=='0.0.0.0/0' for y in x.get('IpRanges',[])),'world_ipv6':any(y.get('CidrIpv6')=='::/0' for y in x.get('Ipv6Ranges',[])),'source_groups':[mask(key,y.get('GroupId')) for y in x.get('UserIdGroupPairs',[])]} for x in entries]
            result.append({'id':mask(key,r.get('GroupId')),'vpc':mask(key,r.get('VpcId')),'ingress':rules(r.get('IpPermissions',[])),'egress':rules(r.get('IpPermissionsEgress',[]))})
        elif op=='describe_route_tables':result.append({'id':mask(key,r.get('RouteTableId')),'vpc':mask(key,r.get('VpcId')),'routes':[{'state':x.get('State'),'default_ipv4':x.get('DestinationCidrBlock')=='0.0.0.0/0','default_ipv6':x.get('DestinationIpv6CidrBlock')=='::/0','target_type':next((k for k in ('GatewayId','NatGatewayId','TransitGatewayId','NetworkInterfaceId','VpcPeeringConnectionId','InstanceId','EgressOnlyInternetGatewayId') if x.get(k)),None)} for x in r.get('Routes',[])],'subnets':[mask(key,x.get('SubnetId')) for x in r.get('Associations',[]) if x.get('SubnetId')]})
        elif op=='describe_load_balancers':result.append({'id':mask(key,r.get('LoadBalancerArn')),'type':r.get('Type'),'scheme':r.get('Scheme'),'state':r.get('State',{}).get('Code'),'vpc':mask(key,r.get('VpcId')),'subnets':[mask(key,x.get('SubnetId')) for x in r.get('AvailabilityZones',[])],'security_groups':[mask(key,x) for x in r.get('SecurityGroups',[])]})
        elif op=='describe_target_groups':result.append({'id':mask(key,r.get('TargetGroupArn')),'vpc':mask(key,r.get('VpcId')),'target_type':r.get('TargetType'),'protocol':r.get('Protocol'),'port':r.get('Port'),'health_protocol':r.get('HealthCheckProtocol'),'load_balancers':[mask(key,x) for x in r.get('LoadBalancerArns',[])]})
        elif op=='describe_db_instances':result.append({'id':mask(key,r.get('DBInstanceArn') or r.get('DbiResourceId')),'engine':r.get('Engine'),'status':r.get('DBInstanceStatus'),'class':r.get('DBInstanceClass'),'encrypted':r.get('StorageEncrypted'),'multi_az':r.get('MultiAZ'),'publicly_accessible':r.get('PubliclyAccessible'),'backup_retention_days':r.get('BackupRetentionPeriod')})
        elif op=='list_backup_plans':result.append({'id':mask(key,r.get('BackupPlanArn') or r.get('BackupPlanId'))})
        elif op=='list_backup_vaults':result.append({'id':mask(key,r.get('BackupVaultArn')),'recovery_points':r.get('NumberOfRecoveryPoints'),'locked':r.get('Locked')})
    return result

def key_namespace(key):
    return hmac.new(key,b'sentinel-snapshot-namespace-v1',hashlib.sha256).hexdigest()[:32]

def create_key(path):
    # Local account-specific secret; never place inside an inventory package.
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:
        f.write(os.urandom(32))

def load_key(path):
    with path.open('rb') as f: key=f.read(33)
    if len(key)!=32: raise ValueError('Expected 32-byte account-specific key')
    return key

def collect(client,ops,region,identity_key=None):
    key=identity_key if identity_key is not None else os.urandom(32)
    if len(key)!=32: raise ValueError('Invalid identity key')
    data={}; audit=[]
    for op in ops:
        field,_=OPERATIONS[op]; service,_,page_arg,token_arg,token_out,_,_=spec(op); target=client[service] if isinstance(client,dict) else client; next_token=None; rows=[]; status='partial'; count=0; seen_tokens=set()
        try:
            for _ in range(MAX_PAGES):
                args={page_arg:100};
                if next_token:args[token_arg]=next_token
                count+=1; response=getattr(target,op)(**args)
                if not isinstance(response,dict) or not isinstance(response.get(field),list):raise ValueError('Unexpected response shape')
                rows.extend(summarize(op,response[field],key));next_token=response.get(token_out)
                if not next_token:status='complete';break
                if not isinstance(next_token,str) or next_token in seen_tokens:raise ValueError('Invalid pagination token')
                seen_tokens.add(next_token)
        except Exception as e:
            status='error:'+type(e).__name__ # never output provider bodies/credentials
        data[op]=rows; audit.append({'operation':op,'attempted_calls':count,'status':status,'count':len(rows)})
    return {'format':'sentinel-inventory-1','region':region,'collected_at':datetime.now(timezone.utc).isoformat(),'mode':'operator-reviewed-not-cost-guaranteed','audit':audit,'inventory':data,'identity_namespace':key_namespace(key) if identity_key is not None else None,'limitations':['IDs use the optional account-specific key; otherwise per-run pseudonyms cannot be compared. Namespace does not establish AWS account identity.','No tags, account ID, raw IPs, secrets or credentials exported.','Inventory may be partial. No configuration changes performed by this script; additional charges have not been independently excluded.']}

def main():
    p=argparse.ArgumentParser();p.add_argument('--region');p.add_argument('--new-identity-key',type=Path);p.add_argument('--identity-key',type=Path);p.add_argument('--profile');p.add_argument('--review',type=Path);p.add_argument('--execute-reviewed',action='store_true');p.add_argument('--output',type=Path);a=p.parse_args()
    if a.new_identity_key:
        if a.execute_reviewed or a.identity_key or a.review or a.output or a.region or a.profile:p.error('Key generation is a standalone local operation')
        try:create_key(a.new_identity_key)
        except OSError:p.error('Cannot create key; choose a new path')
        print('Account-specific key created locally; protect it and do not upload it. No AWS calls.');return
    if not a.region or not re.fullmatch(r'[a-z]{2}(?:-[a-z0-9]+)+-\d+',a.region):p.error('Invalid AWS Region')
    if not a.execute_reviewed:print(json.dumps(plan(a.region),indent=2));return
    if not a.review or not a.output:p.error('Reviewed execution requires --review and --output')
    if a.output.exists():p.error('Output exists; choose a fresh path')
    try:ops=reviewed(json.loads(a.review.read_text(encoding='utf-8')),a.region)
    except (ValueError,KeyError,OSError,TypeError) as e:p.error('Invalid or incomplete pricing review; no AWS call made')
    try: identity_key=load_key(a.identity_key) if a.identity_key else None
    except (OSError,ValueError):p.error("Invalid identity key; no AWS call made")
    import boto3
    from botocore.config import Config
    # Existing operator-approved session only; SDK credential provider may refresh credentials.
    session=boto3.Session(profile_name=a.profile,region_name=a.region)
    client={service:session.client(service,config=Config(retries={'total_max_attempts':1},connect_timeout=10,read_timeout=25)) for service in sorted({spec(op)[0] for op in ops})}
    result=collect(client,ops,a.region,identity_key)
    with a.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print('Local inventory written. Review and redact before transferring. No automatic upload.')
if __name__=='__main__':main()
