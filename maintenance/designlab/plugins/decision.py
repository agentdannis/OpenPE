"""Screening never grants release. Pointwise inverse without interpolation."""
from math import isfinite

def assess(rule,y):
    if y is None:return {'state':'missing'}
    if not isfinite(y): raise ValueError('invalid metric')
    if rule['kind']!='hard' or rule.get('bound') is None:return {'state':'observe'}
    op=rule['op']; limit=rule['bound']
    if op not in ('<','<=','>','>=') or not isfinite(limit):raise ValueError('unsupported criterion')
    margin=(limit-y) if op.startswith('<') else (y-limit)
    ok=margin>0 or (margin==0 and '=' in op)
    return dict(state='inside' if ok else 'outside',margin=margin)

def sweep(rows,x,metrics,rules,required):
    pts=sorted(rows,key=lambda r:r[x])
    slopes=[]
    for a,b in zip(pts,pts[1:]):
        dx=b[x]-a[x]
        if dx<=0:raise ValueError('repeated coordinate')
        slopes.append(dict(interval=[a[x],b[x]],slope={k:(b[k]-a[k])/dx for k in metrics}))
    def allowed(p,keys):
        return bool(keys) and all(assess(rules[k],p.get(k))['state']=='inside' for k in keys)
    return dict(points=pts,secants=slopes,screened={k:[p[x] for p in pts if allowed(p,[k])] for k in required},
                joint=[p[x] for p in pts if allowed(p,required)],unbounded=[k for k in required if rules[k]['kind']!='hard'])
