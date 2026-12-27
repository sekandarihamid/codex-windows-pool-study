"""Recalculate published observations using Python 3.10+."""
import csv
from pathlib import Path

def read(name):
    with Path(__file__).with_name(name+'.csv').open() as f:
        return list(csv.DictReader(f))

p=read('pool')
assert len(p)==37
for label,i,j in [('before',13,14),('early',15,23),('later',25,33)]:
    a,b=p[i],p[j]
    assert a['boot']==b['boot']
    seconds=int(b['elapsed_s'])-int(a['elapsed_s'])
    change=(int(b['efsm_bytes'])-int(a['efsm_bytes']))/2**20
    print(label,seconds,round(change,3),'MiB',round(60*change/seconds,4),'MiB/min')
n=read('network')
assert len(n)==9
for field in ['enotfound','reconnect']:
    totals=[sum(int(r[field]) for r in n if r['window']==w) for w in ['before','disconnect','reconnect']]
    print(field,totals)
    assert totals==({'enotfound':[0,876,12],'reconnect':[2,585,26]}[field])
b=read('baseline')
print('baseline CPU %',round(100*float(b[-1]['cpu_s_delta'])/float(b[-1]['elapsed_s'])/int(b[-1]['cores']),3))
print('baseline Efsm byte delta',int(b[-1]['efsm_bytes'])-int(b[0]['efsm_bytes']))

