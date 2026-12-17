"""Bounded, explainable incident routing, not a diagnostic model.
No network or external tools. Explicit symptom phrases take priority over
incidental words in documentation. Follow-ups are scoped to the current case.
"""
import re

# Ordered specific symptom signatures. Generic service matches are last.
RULES = [
 ('ec2_launch', r'\binsufficientinstancecapacity\b|\binstancelimitexceeded\b|\bunauthorizedoperation\b.{0,70}\b(?:launch|start)\b|\b(?:ec2|instance)\b.{0,65}\b(?:cannot|can.t|unable to|fails? to|failed to|won.t)\s+(?:launch|start)\b|\b(?:launch|start)\s+(?:failed|failure|error)\b|\b(?:instance|ec2)\b.{0,60}\bterminat(?:es|ed) immediately\b'),
 ('ec2_stopping',r'\b(?:stuck|stalled)\b.{0,35}\bstopping\b|\bstopping\b.{0,35}\b(?:stuck|stalled)\b'),
 ('ssm',r'\b(?:targetnotconnected|session manager|ssm agent|ssm offline|managed node)\b'),
 ('cost',r'\b(?:cost|bill(?:ing)?|spend|charges?)\b.{0,45}\b(?:spike|increase|increased|increasing|high|unexpected|rising|bad[h]?\w*|optimization|saving|savings)\b|\b(?:cost explorer|finops|cost spike|billing report|cost optimization)\b|\b(?:increase|high|unexpected|rising)\b.{0,25}\b(?:cost|bill|spend)\b'),
 ('backup',r'\b(?:aws backup|backup job|backup plan|backup failed|backup failure|recovery point|backup retention)\b'),
 ('alb',r'\b(?:alb|application load balancer|target group|unhealthy targets?|target health|target\.responsecodemismatch|target\.timeout|502|503|504)\b'),
 ('ec2_state',r'\b(?:ec2|instance|server)\b.{0,65}\b(?:not running|not starting|stopped|terminated|shutting.down|pending|stopping|powered off|band hai|nahi chal\w*|nhi chal\w*|start nahi|start nhi)\b|\b(?:stopped|terminated|pending)\s+(?:ec2\s+)?instance\b'),
 ('ec2_status',r'\b(?:status checks?|system check|instance check|attached ebs check)\b'),
 ('ebs',r'\b(?:ebs|disk full|disk space|filesystem|volume attachment|iops)\b'),
 ('efs',r'\b(?:efs|nfs|mount target)\b'),
 ('tgw',r'\b(?:tgw|transit gateway|blackhole)\b'),
 ('vpn',r'\b(?:vpn|bgp|direct connect tunnel)\b'),
 ('dns',r'\b(?:route\s*53|dns|nxdomain|hosted zone)\b'),
 ('rds',r'\b(?:rds|aurora|database|postgresql|mysql)\b'),
 ('ecs',r'\b(?:ecs|fargate|container task)\b'),
 ('eks',r'\b(?:eks|kubernetes|crashloopbackoff|pod pending)\b'),
 ('lambda',r'\b(?:lambda|function invocation)\b'),
 ('secrets',r'\b(?:secrets manager|secret rotation|rotation failed)\b'),
 ('s3',r'\b(?:s3|bucket policy|bucket access)\b'),
 ('kms',r'\b(?:kms|key policy)\b'),
 ('iam',r'\b(?:iam|access denied|accessdenied|permission boundary|scp|unauthorizedoperation)\b'),
 ('cloudwatch',r'\b(?:cloudwatch|alarm|missing data)\b'),
 ('trail',r'\b(?:cloudtrail|event history|audit event)\b'),
 ('sg',r'\b(?:security groups?|nacl|network acl|firewall)\b'),
 ('vpc',r'\b(?:vpc|subnet|route table|nat gateway|internet gateway)\b'),
 ('ec2',r'\b(?:ec2|instance|ssh|rdp)\b'),
 ('org',r'\b(?:organizations|control tower)\b'),
 ('well',r'\b(?:rca|runbook|playbook|root cause analysis)\b'),
]
RULES=[(k,re.compile(v,re.I)) for k,v in RULES]
STATE_ONLY=re.compile(r'^(?:it\s+is\s+|instance\s+is\s+|state\s*(?:is|:)?\s*)?(stopped|pending|terminated|stopping|shutting.down|running)\b',re.I)
LABELS={'ec2_state':'EC2 instance lifecycle','ec2_launch':'EC2 launch or start failure','ec2_stopping':'EC2 stuck stopping','ec2_status':'EC2 status check failure','ssm':'Systems Manager connectivity','alb':'Load balancer / target health','ec2':'EC2 reachability'}

def match(text):
    text=text.replace('’',"'").replace('–','-')
    return next((k for k,p in RULES if p.search(text)),None)

def route(question,notes=()):
    """Initial issue owns the route; latest explicit state can refine EC2 cases.
    Explicit secondary observations remain separate, not inferred root causes.
    """
    first=match(question); primary=first; secondary=[]; focus='Initial question'; observation=None
    for note in notes:
        m=match(note)
        state=STATE_ONLY.match(note.strip())
        if primary in ('ec2','ec2_state','ec2_launch','ec2_stopping','ec2_status') and state:
            val=state.group(1).lower()
            observation=val
            if val!='running':primary='ec2_state' if val!='stopping' else 'ec2_stopping'
            else:primary='ec2'
            focus='Latest operator-reported state (unverified)'
        elif m and not primary:
            primary=m;focus='Operator follow-up'
        elif m and m!=primary and m not in secondary:
            secondary.append(m)
    secondary=[x for x in secondary if x!=primary][:2]
    return {'primary':primary,'label':LABELS.get(primary,primary.upper() if primary else 'Unclassified issue'),'method':'deterministic symptom matching','focus':focus,'reported_state':observation,'secondary':secondary,'requires_clarification':not bool(primary)}
