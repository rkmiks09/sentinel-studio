"""Deterministic specialist routing on explicitly supplied structured evidence.
No model-generated commands, AWS access or implicit extraction from prose.
"""
import json,re,hashlib
from .engineering import TOOLS
OWNERS={'cidr':'nexus','route':'nexus','iam':'shield','cost':'ledger','backup':'vault'}

def identify(text):
    s=text.strip()
    m=re.match(r'^/tool\s+(cidr|route|iam|cost|backup)\s*\n',s,re.I)
    if m:return m[1].lower(),s[m.end():]
    if s.startswith('{'):
        try: v=json.loads(s)
        except (ValueError,RecursionError):return None
        if isinstance(v,dict):
            if set(v)=={'destination','routes'}:return 'route',s
            if 'Statement' in v:return 'iam',s
            if set(v)=={'as_of','resources'}:return 'backup',s
    if s.startswith('service,baseline,current,currency,metric\n'):return 'cost',s
    lines=s.splitlines()
    if lines and all(re.fullmatch(r'[0-9a-fA-F:.]+/\d{1,3}',x.strip()) for x in lines):return 'cidr',s
    return None

def evaluate_evidence(question,history):
    out=[]; seen=set()
    for ref,text in [('case-question',question)]+[(x['id'],x['text']) for x in history if x['kind']=='note']:
        match=identify(text)
        if not match:continue
        tool,data=match
        digest=hashlib.sha256(data.encode()).hexdigest()
        if (tool,digest) in seen:continue
        seen.add((tool,digest))
        if len(out)>=5:break
        item={'tool':tool,'agent':OWNERS[tool],'evidence_id':ref,'input_sha256':digest,'mode':'deterministic_local'}
        try:
            if len(data)>12000:raise ValueError()
            result=TOOLS[tool](data)
            item.update(status='computed',result=result)
        except (ValueError,TypeError,OverflowError,RecursionError,KeyError):
            item.update(status='invalid_input',message='Structured input did not pass validation; use the matching Engineering Workbench example.')
        out.append(item)
    return out
