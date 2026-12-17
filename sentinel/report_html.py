"""Standalone printable RCA draft; no script, remote resources or raw attachments."""
from html import escape
import json

CSS='''@page{size:A4;margin:18mm}*{box-sizing:border-box}body{max-width:840px;margin:32px auto;padding:0 24px;color:#17232c;font:14px/1.6 'Segoe UI',Arial,sans-serif}header{border-bottom:3px solid #263e50;padding-bottom:20px;margin-bottom:24px}.brand{font-size:11px;font-weight:700;letter-spacing:2px;color:#426575}h1{font-size:30px;line-height:1.2;margin:8px 0}h2{font-size:18px;color:#263e50;border-bottom:1px solid #ccd7dc;padding-bottom:6px;margin:26px 0 12px}h3{font-size:14px;margin:0 0 6px;color:#263e50}p{margin:4px 0 10px;white-space:pre-wrap;overflow-wrap:anywhere}.meta{font-size:11px;color:#536573}.warning{background:#f6f2e8;border-left:4px solid #98742e;padding:12px}.entry{border-left:2px solid #c9d6dc;padding:0 0 0 12px;margin:14px 0;break-inside:avoid}li{margin:6px 0;overflow-wrap:anywhere}footer{border-top:1px solid #ccd7dc;margin-top:30px;padding-top:12px;font-size:11px;color:#536573}@media print{body{margin:0;padding:0;max-width:none}h2,h3{break-after:avoid}.warning{border:1px solid #98742e}.entry{break-inside:auto}}'''
def e(value):return escape(str(value if value is not None else ''),quote=True)
def p(value):return '<p>'+e(value)+'</p>'
def entry(title,body):return '<div class="entry"><h3>'+e(title)+'</h3>'+p(body)+'</div>'
def render(report):
    r=report; plan=r['local_plan']; out=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Sentinel RCA draft</title><style>',CSS,'</style></head><body><header><div class="brand">SENTINEL / STUDIO — OPERATIONS INTELLIGENCE</div><h1>Incident investigation / RCA</h1><div class="meta">DRAFT · ',e(r['created_at']),' · Case ',e(r['case_id']),'</div></header><div class="warning"><strong>',e(r['status']),'</strong>',p(r['warning']),'</div><h2>01 / Reported issue</h2>',p(r['problem']),'<h2>02 / Evidence register</h2>']
    for x in r['evidence']:
        detail=x.get('text') or x.get('label') or json.dumps(x.get('summary',{}),ensure_ascii=False)
        out.append(entry(x['kind']+' · '+x['id'],f"Captured in case: {x['created_at']}\n{detail}"+(f"\nSHA-256: {x['sha256']}" if x.get('sha256') else '')))
    if not r['evidence']:out.append(p('No evidence recorded.'))
    out.append('<h2>03 / Diagnostic plan (not confirmed findings)</h2>');out.append(p(plan['diagnosis']))
    n=plan.get('next_evidence',{});out.append(entry('Next evidence request',f"{n.get('agent','Atlas')}: {n.get('request','')}\nWhere: {n.get('navigation','')}\nSafety: {n.get('safety','')}"))
    for x in plan['steps']:out.append(entry(x['agent']+' · '+x['action'],f"Console: {x['navigation']}\nEvidence: {x['evidence']}\nSafety: {x['risk']}\nReference: {x['reference']}"))
    out.append('<h2>04 / Investigation conversation</h2>')
    for x in r.get('local_conversation',[]):out.append(entry('Local request · '+x['created_at'],x['next_evidence']['request']+'\nEvidence IDs available at this turn: '+(', '.join(x['input_ids']) or 'none')))
    for x in r['ai_findings_unverified']:out.append(entry('Unverified AI finding · '+x['sender']+' / '+x['model'],x['message']))
    if not r.get('local_conversation') and not r['ai_findings_unverified']:out.append(p('No saved local replies or AI findings.'))
    out.append('<h2>05 / Operator-attested outcome</h2>')
    for x in r['operator_resolutions']:out.append(entry('Operator attestation · '+x['created_at'],f"Cause: {x['cause']}\nApproved action: {x['action']}\nObserved outcome: {x['outcome']}\nSupporting evidence IDs: {', '.join(x['evidence_ids'])}"))
    if not r['operator_resolutions']:out.append(p('No attested resolution. Root cause remains open.'))
    out.extend(['<h2>06 / Risk, cost and validation</h2>',entry('Cost',plan['cost']),entry('Rollback',plan['rollback']),entry('Validation',plan['validation']),'<h2>07 / Client release checklist</h2><ul>'])
    out.extend('<li>'+e(x)+'</li>' for x in r['release_gate']);out.append('</ul><footer>Generated locally. This unencrypted export must be reviewed and redacted before sharing. Raw images are not embedded. To make a PDF, open in a browser and print to PDF.</footer></body></html>')
    return ''.join(out)
