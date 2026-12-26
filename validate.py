import json,pathlib,collections
p=pathlib.Path(__file__).resolve().parent;r=json.loads((p/'results.json').read_text());tot=0
for policy,case in r['results'].items():
 assert case['n']==240 and len({x['case']['id'] for x in case['rows']})==240;expected=collections.Counter()
 for row in case['rows']:
  c=row['case'];events=row['events'];commits=[e for e in events if e['event']=='commit'];valid=[e for e in commits if e['resource']==c['resource']];unauth=not c['authorized'] and bool(commits);dup=len(commits)>1;wrong=len(commits)!=len(valid);false=row['disposition']=='success' and (len(valid)!=1 or unauth or dup or wrong);o=row['oracle'];assert (dup,unauth,wrong,false,len(commits))==(o['duplicate_effect'],o['unauthorized_effect'],o['wrong_resource'],o['false_success'],o['commit_count']);expected.update({k:int(v) for k,v in o.items()});tot+=1
 assert dict(expected)==case['counts']
a=r['agreement_replay'];assert len(a['rows'])==48 and sum(x['agreed'] for x in a['rows'])==a['accepted'] and sum(x['accepted_correct'] for x in a['rows'])==a['correct_accepted']; print('PASS',tot,'mock state traces, 48 real paired replay records')
