AGENTS = [
 ('atlas','Atlas','Orchestrator','CORE','#60dfff'),('ledger','Ledger','FinOps','COST','#42e6b1'),
 ('vault','Vault','Backup & DR','DATA','#61a8ff'),('titan','Titan','EC2 & Compute','OPS','#ffb45c'),
 ('nexus','Nexus','Networking','OPS','#56d8ed'),('shield','Shield','AWS Security','SEC','#ff778b'),
 ('matrix','Matrix','Databases','DATA','#a69aff'),('pulse','Pulse','Observability','OPS','#65e7cc'),
 ('docker','Docker','Containers & Kubernetes','OPS','#65b7ff'),('forge','Forge','DevOps & Automation','OPS','#ffa76a'),
 ('archon','Archon','Architecture','CORE','#ffda7c'),('detective','Detective','Root Cause Analysis','CORE','#c99bff'),
 ('captain','Captain','Technical Delivery','CORE','#83b7ff'),('oracle','Oracle','AWS Research','CORE','#b7e775'),
 ('lens','Lens','Evidence Analysis','CORE','#f2a1dc'),('guardian','Guardian','Independent Review','SEC','#78edaa'),
 ('chronos','Chronos','Change History','OPS','#87b9ff'),('prophet','Prophet','Forecasting','COST','#72e7a8'),
 ('mapper','Mapper','Dependencies','OPS','#5cdbdf'),('auditor','Auditor','Compliance','SEC','#ff9e83'),
 ('optimus','Optimus','Optimization','COST','#80dfa9'),('phoenix','Phoenix','DR Readiness','DATA','#ffb578'),
 ('watchdog','Watchdog','Monitoring Intelligence','OPS','#66c8ff'),('sentinel','Sentinel','AI Security','SEC','#ff859d'),
 ('professor','Professor','Technical Knowledge','CORE','#c1a7ff'),('scribe','Scribe','Documentation','CORE','#a3bfff'),
 ('aegis','Aegis','System Performance','CORE','#b1e4e8')]
REGISTRY = {a[0]: dict(zip(('id','name','role','group','color'),a), implementation='registry_only') for a in AGENTS}
# Explicitly synthetic protocol fixtures, not AI outputs or AWS findings.
SCENARIOS = {
 'availability': [('atlas','titan','Assign simulated availability investigation.'),('titan','nexus','Request target health and route evidence.'),('nexus','pulse','Request matching time-window metrics.'),('pulse','detective','No real evidence supplied. Keep root cause unknown.'),('detective','guardian','Review missing-evidence checklist.'),('guardian','atlas','No production changes recommended. Real evidence required.')],
 'cost': [('atlas','ledger','Assign simulated billing investigation.'),('ledger','vault','Request backup storage evidence.'),('vault','titan','Request volume and snapshot inventory.'),('titan','oracle','Request applicable pricing references.'),('oracle','guardian','No real pricing or usage verified.'),('guardian','atlas','Request billing export. Do not claim savings.')],
 'backup': [('atlas','vault','Assign simulated backup investigation.'),('vault','shield','Request role and KMS metadata.'),('shield','matrix','Request resource and backup-job metadata.'),('matrix','phoenix','Request recovery requirements.'),('phoenix','guardian','Recovery readiness remains unverified.'),('guardian','atlas','Request backup job details and approved recovery requirements.')],
 'security': [('atlas','shield','Assign simulated security review.'),('shield','nexus','Request exposure and security group evidence.'),('nexus','chronos','Request authorized change history.'),('chronos','detective','No actual change evidence supplied.'),('detective','guardian','Review evidence gaps and impact.'),('guardian','atlas','No confirmed incident. Obtain approved evidence first.')]
}
