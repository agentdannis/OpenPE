"""Append observations independently of predicted revisions. Do not write to designs."""
from kernel.graph import digest,canonical
from pathlib import Path
import math,hashlib,json

def ingest(home,entry,expected,raw):
    if set(entry)!={'identity','role','value','uncertainty','instrument','probe','bandwidth_Hz','serial','raw_sha256','operator','date'}:
        raise ValueError('record schema')
    if digest(entry['identity'])!=digest(expected): raise ValueError('measurement conditions differ')
    if entry['role'] not in ['calibration','holdout']: raise ValueError('partition')
    for k in ['instrument','probe','serial','operator','date']:
        if not isinstance(entry[k],str) or not entry[k].strip(): raise ValueError(k)
    for k in ['value','uncertainty','bandwidth_Hz']:
        if type(entry[k]) not in (int,float) or not math.isfinite(entry[k]): raise ValueError(k)
    if entry['uncertainty']<0 or entry['bandwidth_Hz']<=0: raise ValueError('measurement metadata')
    h=hashlib.sha256(raw).hexdigest()
    if not raw or h!=entry['raw_sha256']: raise ValueError('raw evidence mismatch')
    home=Path(home); home.mkdir(parents=True,exist_ok=True)
    for e in records(home):
        if e['raw_sha256']==h and e['role']!=entry['role']:raise ValueError('data leakage')
    file=home/(h+'.raw')
    if not file.exists():
        with file.open('xb') as f:f.write(raw)
    if file.read_bytes()!=raw:raise ValueError('stored evidence corrupt')
    name=digest(entry); path=home/(name+'.json')
    if not path.exists():
        with path.open('x',encoding='utf8') as f:f.write(canonical(entry))
    return name

def records(home):
    for path in sorted(Path(home).glob('*.json')):
        entry=json.loads(path.read_bytes())
        if digest(entry)!=path.stem: raise ValueError('edited observation')
        raw=path.with_name(entry['raw_sha256']+'.raw')
        if hashlib.sha256(raw.read_bytes()).hexdigest()!=entry['raw_sha256']:raise ValueError('raw integrity')
        yield entry

def residual(e,prediction,model):
    delta=e['value']-prediction
    return dict(record=digest(e),role=e['role'],model=model,predicted=prediction,observed=e['value'],
                delta=delta,outside_measurement_uncertainty=abs(delta)>e['uncertainty'],state='review')
