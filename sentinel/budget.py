"""Estimated local spend ledger. Reservations remain on ambiguous failures."""
from datetime import datetime,timezone,timedelta
from math import ceil
from fastapi import HTTPException
from .db import uid,now
RATES={'gpt-6-luna':(.10,.50),'gpt-6.1-terra':(1,5),'gpt-6.2-sol':(2,10),'gpt-4.1-mini':(.40,1.60)}
# Conservative configurable planning conversion, not a live exchange quote.
FX=110; MONTHLY_PAISE=250000; OUTPUT_LIMIT=2500
SCHEMA='''CREATE TABLE IF NOT EXISTS api_spend(id TEXT PRIMARY KEY, month TEXT NOT NULL, model TEXT NOT NULL, paise INTEGER NOT NULL, state TEXT NOT NULL, created_at TEXT NOT NULL);'''
def month():return datetime.now(timezone(timedelta(hours=5,minutes=30))).strftime('%Y-%m')
def cost(model,inp,out):
    a,b=RATES[model];return ceil((inp*a+out*b)*FX*100/1_000_000)
def estimate(model,text,image=False):
    return cost(model,len(text.encode('utf-8'))+4096+32768*int(image),OUTPUT_LIMIT)
def stats(c):
    total=c.execute('SELECT COALESCE(SUM(paise),0) FROM api_spend WHERE month=?',(month(),)).fetchone()[0]
    return {'month':month(),'limit_inr':MONTHLY_PAISE/100,'reserved_or_spent_inr':total/100,'remaining_inr':max(0,MONTHLY_PAISE-total)/100,'fx_assumption':FX,'estimate_only':True}
def reserve(c,model,amount):
    if amount+round(stats(c)['reserved_or_spent_inr']*100)>MONTHLY_PAISE:raise HTTPException(409,'Local estimated monthly budget exhausted. No API request sent.')
    i=uid();c.execute('INSERT INTO api_spend VALUES(?,?,?,?,?,?)',(i,month(),model,amount,'reserved',now()));return i
def settle(c,i,model,usage):
    a,b=usage.get('prompt_tokens'),usage.get('completion_tokens')
    if type(a) is int and type(b) is int and a>=0 and b>=0:c.execute("UPDATE api_spend SET paise=?,state='estimated_usage' WHERE id=?",(cost(model,a,b),i))
    else:c.execute("UPDATE api_spend SET state='unknown_usage' WHERE id=?",(i,))
