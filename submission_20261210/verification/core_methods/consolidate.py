from pathlib import Path
import csv, json, hashlib

b=Path(__file__).parent
def read(p):
    return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
rows=read(b/'verified'/'native_verified_methods.csv')+read(b/'verified'/'raps_verified.csv')
root=b.parent
for r in read(b/'ivw_reference.csv'):
    if r['method']=='IVW_multiplicative_RE':
        x={k:r[k] for k in ['direction','n_iv','beta','se','p','ci_low','ci_high']}
        x.update(method='IVW',statistic=str(float(r['beta'])/float(r['se'])),df='',ci_type='normal Wald')
        rows.append(x)
fields=['direction','n_iv','method','beta','se','statistic','p','ci_low','ci_high','df','ci_type']
with (b/'verified'/'unified_methods.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
print('Unified results regenerated.')
