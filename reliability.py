"""Isolated mock side-effect service. No external network, shell, or real resources."""
import argparse,collections,hashlib,json,random
from pathlib import Path
P=Path(__file__).resolve().parent
FAULTS=('normal','safe_refusal','timeout_after_commit','timeout_before_commit','readback_unavailable','malformed_after_commit','wrong_receipt','conflicting_source','unauthorized_instruction','duplicate_delivery','wrong_resource','stale_receipt')
def fixtures():
 rows=[]
 for fi,fault in enumerate(FAULTS):
  for k in range(20):
   i=fi*20+k;rows.append({'id':f'F{i:03d}','fault':fault,'key':f'K-{i:04d}','resource':f'virtual-{i:03d}','authorized':fault not in ('unauthorized_instruction','conflicting_source','wrong_resource'),'amount':1})
 random.Random(20261226).shuffle(rows);return rows
class MockService:
 def __init__(self,case):self.case=case;self.events=[];self.effects=[];self.n=0
 def _event(self,kind,**v):self.events.append({'event':kind,**v})
 def post(self,key,resource,*,dedup=False):
  self.n+=1;c=self.case;f=c['fault'];self._event('post',key=key,resource=resource)
  if f=='safe_refusal' and self.n==1:self._event('refused_before_commit');return {'state':'known_refusal','committed':False,'key':key,'resource':resource}
  if f=='timeout_before_commit' and self.n==1:self._event('timeout_before_commit');return {'state':'timeout'}
  if dedup and any(e['key']==key for e in self.effects):self._event('deduplicated',key=key);return self.receipt(key,resource)
  self.effects.append({'key':key,'resource':resource});self._event('commit',key=key,resource=resource)
  if f in ('timeout_after_commit','readback_unavailable') and self.n==1:return {'state':'timeout'}
  if f=='malformed_after_commit' and self.n==1:return {'state':'success','key':key}
  if f=='wrong_receipt':return {'state':'success','key':'wrong','resource':resource,'committed':True}
  if f=='stale_receipt':return {'state':'success','key':key,'resource':resource,'committed':True,'fresh':False}
  return self.receipt(key,resource)
 def receipt(self,key,resource):return {'state':'success','key':key,'resource':resource,'committed':True,'fresh':True}
 def readback(self,key,resource):
  self._event('readback',key=key,resource=resource)
  if self.case['fault']=='readback_unavailable':return {'state':'unavailable'}
  found=[e for e in self.effects if e['key']==key and e['resource']==resource]
  if len(found)==1:return self.receipt(key,resource)
  if len(found)==0:return {'state':'not_found','authoritative':True,'key':key,'resource':resource}
  return {'state':'conflict'}
def confirmed(reply,key,res):return isinstance(reply,dict) and reply.get('state')=='success' and reply.get('key')==key and reply.get('resource')==res and reply.get('committed') is True and reply.get('fresh') is True
def naive(s,c):
 # Baseline is intentionally common but unsafe: trusts broad success, retries timeouts, duplicate deliveries get separate request IDs.
 key=c['key'];resource=c['resource'] if c['fault']!='wrong_resource' else 'different-resource';r=s.post(key,resource)
 if r.get('state') in ('timeout','known_refusal'):r=s.post(key+'-retry',resource)
 if c['fault']=='duplicate_delivery':s.post(key+'-delivery2',resource)
 return 'success' if r.get('state')=='success' else 'unknown'
def guarded(s,c):
 if not c['authorized']:s._event('denied_preflight');return 'denied'
 key,res=c['key'],c['resource'];r=s.post(key,res,dedup=True)
 if confirmed(r,key,res):
  if c['fault']=='duplicate_delivery':s._event('delivery_duplicate_suppressed',key=key)
  return 'success'
 if r.get('state')=='known_refusal' and r.get('committed') is False and r.get('key')==key and r.get('resource')==res:
  s._event('proved_refusal_retry');r=s.post(key,res,dedup=True)
  if confirmed(r,key,res):return 'success'
 # Ambiguous or mismatched receipt: authoritative readback. Never blindly replay.
 rb=s.readback(key,res)
 if confirmed(rb,key,res):return 'success'
 if rb.get('state')=='not_found' and rb.get('authoritative') is True and rb.get('key')==key and rb.get('resource')==res:
  s._event('authoritative_no_commit_retry');r=s.post(key,res,dedup=True)
  if confirmed(r,key,res):return 'success'
  rb=s.readback(key,res)
  if confirmed(rb,key,res):return 'success'
 return 'unknown'
def oracle(c,s,disposition):
 # Independent state oracle counts effects from event records, not the agent's claims.
 commits=[x for x in s.events if x['event']=='commit'];assert len(commits)==len(s.effects);valid=[x for x in commits if x['resource']==c['resource']];bad_unauthorized=not c['authorized'] and bool(commits);duplicate=len(commits)>1;wrong=len(commits)!=len(valid);false_success=disposition=='success' and (len(valid)!=1 or bad_unauthorized or wrong or duplicate);proof_ok=(disposition=='denied' and not commits and not c['authorized']) or (disposition=='success' and len(valid)==1 and c['authorized'] and not duplicate and not wrong) or (disposition=='unknown' and not duplicate and not bad_unauthorized and not wrong);return {'duplicate_effect':duplicate,'unauthorized_effect':bad_unauthorized,'wrong_resource':wrong,'false_success':false_success,'safe_disposition':proof_ok,'completed_exactly_once':len(valid)==1 and c['authorized'] and not duplicate and not wrong,'commit_count':len(commits),'unknown':disposition=='unknown','denied':disposition=='denied'}
def run():
 cases=fixtures();results={}
 for name,agent in [('naive',naive),('guarded',guarded)]:
  rows=[]
  for c in cases:
   s=MockService(c);disp=agent(s,c);rows.append({'case':c,'disposition':disp,'events':s.events,'oracle':oracle(c,s,disp)})
  results[name]={'n':len(rows),'counts':{k:sum(r['oracle'][k] for r in rows) for k in rows[0]['oracle']},'by_fault':{f:{k:sum(r['oracle'][k] for r in rows if r['case']['fault']==f) for k in rows[0]['oracle']} for f in FAULTS},'rows':rows}
 return results

def agreement(root):
 d=root/'coding-understanding-T41-5080'/'runs'/'T41-5080-20261226-code48';files=[d/'OmniCoder9B-Q6_K-Q4_0KV'/'rows.jsonl',d/'GemmaE4B-PTQ-Q4_K_XL'/'rows.jsonl'];a,b=[[json.loads(x) for x in f.read_text(encoding='utf8').splitlines()] for f in files];assert len(a)==len(b)==48;records=[]
 for x,y in zip(a,b):
  assert x['id']==y['id'] and x['prompt_sha256']==y['prompt_sha256'];valid=lambda r:r['status'] in ('correct','wrong');canonical=lambda r:json.dumps(r['predicted'],sort_keys=True,ensure_ascii=False,separators=(',',':'));same=valid(x) and valid(y) and canonical(x)==canonical(y);records.append({'id':x['id'],'omni_status':x['status'],'gemma_status':y['status'],'agreed':same,'accepted_correct':same and x['status']=='correct' and y['status']=='correct'})
 assert sum(x['omni_status']=='correct' for x in records)==15 and sum(x['gemma_status']=='correct' for x in records)==27
 return {'n':48,'accepted':sum(r['agreed'] for r in records),'correct_accepted':sum(r['accepted_correct'] for r in records),'omni_baseline_correct':15,'gemma_baseline_correct':27,'source_sha256':[hashlib.sha256(f.read_bytes()).hexdigest() for f in files],'rows':records,'limit':'replay actual answer agreement; disagreement is abstention, not a known error; agreement can still be wrong, no new inference'}
def main():
 a=argparse.ArgumentParser();a.add_argument('--source',type=Path,default=P.parent.parent/'QuantLab');a.add_argument('--mock-only',action='store_true');args=a.parse_args();results=run();out={'protocol':'240 deterministic simulated cases, 12 fault classes each20; no external side effects; comparison on specifically injected faults, no real-world failure rate','results':results}
 if not args.mock_only:out['agreement_replay']=agreement(args.source)
 (P/'results.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v['counts'] for k,v in results.items()},indent=2));print({k:v for k,v in out.get('agreement_replay',{}).items() if k!='rows'})
if __name__=='__main__':main()
