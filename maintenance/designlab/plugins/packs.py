"""Portable, inert knowledge and recipes. Never import code from a package."""
from kernel.graph import digest, Graph
import re
from itertools import combinations

def check(ok,why):
    if not ok: raise ValueError(why)
def token(s):
    return isinstance(s,str) and re.fullmatch('[a-zA-Z][a-zA-Z0-9._-]{0,80}',s)
def validate(p):
    check(set(p)=={'schema','author','version','items'} and p['schema']=='designlab/1','package schema')
    check(token(p['author']) and isinstance(p['version'],str) and re.fullmatch(r'\d+\.\d+\.\d+',p['version']),'identity')
    check(isinstance(p['items'],dict) and p['items'],'empty package')
    for key,item in p['items'].items():
        check(token(key) and set(item)=={'scope','roles','law','mechanism','intent','relation','metrics','steps'},'item schema')
        for k in ('law','mechanism','intent','relation'):
            check(isinstance(item[k],str) and item[k].strip(),'empty '+k)
        for k in ('scope','metrics'):
            v=item[k]
            check(isinstance(v,dict) and v and all(token(n) and isinstance(s,str) and s.strip() for n,s in v.items()),k)
        roles=item['roles']
        check(isinstance(roles,list) and roles and all(map(token,roles)) and len(set(roles))==len(roles),'roles')
        g=Graph('.')
        check(isinstance(item['steps'],list) and item['steps'],'recipe')
        for s in item['steps']:
            check(set(s)=={'output','needs','capability','gate'} and all(token(s[k]) for k in ('output','capability','gate')) and
                  isinstance(s['needs'],list) and all(map(token,s['needs'])),'step schema')
            g.add(s['output'],s['needs'],{},1,None)
        g.validate()
    return p

def matches(a,b):
    return all(a[k]==b[k] for k in a.keys() & b.keys())

def merge(packs,aliases=None):
    """Only human-approved qualified aliases. Different claims are never overwritten."""
    aliases=aliases or {}
    groups={}; sources={}; conflicts=[]
    for p in packs:
        validate(p)
        src=p['author']+'@'+p['version']
        check(sources.setdefault(src,digest(p))==digest(p),'different content at '+src)
        for k,v in p['items'].items():
            ref=src+'/'+k
            name=aliases.get(ref,k)
            check(token(name),'alias')
            ident=digest(v)
            record=groups.setdefault(name,{}).setdefault(ident,dict(item=v,sources=[]))
            if ref not in record['sources']: record['sources'].append(ref)
            record['sources'].sort()
    for name,group in sorted(groups.items()):
        for a,b in combinations(sorted(group),2):
            x,y=[group[i]['item'] for i in (a,b)]
            if matches(x['scope'],y['scope']):
                conflicts.append(dict(name=name,variants=[a,b],fields=sorted(k for k in x if x[k]!=y[k])))
    return dict(groups=groups,conflicts=conflicts,packages=sources,aliases=aliases)

def bind(merged,context,roles,units,capabilities):
    result={}
    for name,group in sorted(merged['groups'].items()):
        choices={h:r for h,r in group.items() if matches(context,r['item']['scope'])}
        if not choices:continue
        errors=[]
        if len(choices)!=1:errors.append('conflict or incomplete scope')
        for entry in choices.values():
            item=entry['item']
            errors.extend('scope '+k for k in item['scope'] if k not in context)
            errors.extend('role '+k for k in item['roles'] if not roles.get(k))
            errors.extend('unit '+k for k,v in item['metrics'].items() if units.get(k)!=v)
            errors.extend('capability '+s['capability'] for s in item['steps']
                          if (s['capability'],s['gate']) not in capabilities)
        result[name]=dict(status='review' if errors else 'bound',issues=sorted(set(errors)),choices=sorted(choices))
    return result

def execute(item,registry):
    """Only call trusted local functions and stop at the first unmet postcondition."""
    g=Graph('.'); by={}
    for s in item['steps']:
        k=s['output']; by[k]=s; g.add(k,s['needs'],{},1,None)
    order=g.validate(); results={}
    for k in order:
        s=by[k]
        if (s['capability'],s['gate']) not in registry: return dict(blocked=k,results=results)
    for k in order:
        s=by[k]; fn,test=registry[s['capability'],s['gate']]
        value=fn({n:results[n] for n in s['needs']})
        if not test(value):return dict(blocked=k,results=results)
        results[k]=value
    return dict(blocked=None,results=results)

def proposals(merged):
    """Offer pairs for semantic review. Overlap is not equivalence."""
    pairs=[]
    for a,b in combinations(sorted(merged['groups']),2):
        for x in merged['groups'][a].values():
            for y in merged['groups'][b].values():
                i,j=x['item'],y['item']
                common=sorted(i['metrics'].keys() & j['metrics'].keys())
                if common and matches(i['scope'],j['scope']):
                    pairs.append(dict(names=[a,b],metrics=common,unit_conflicts=[k for k in common if
                        i['metrics'][k]!=j['metrics'][k]],sources=[x['sources'],y['sources']]))
    return pairs

def select(merged,binding,decisions,context,roles,units,capabilities):
    """Resolve exactly reviewed variants without changing the source packages."""
    selected={};pending={}
    if not set(decisions)<=set(binding):raise ValueError('unknown decision')
    for name,b in binding.items():
        key=None
        if name in decisions:
            d=decisions[name]
            check(set(d)=={'reviewer','reason','choice','candidates'} and
                  all(isinstance(d[k],str) and d[k].strip() for k in ('reviewer','reason')) and
                  d['candidates']==b['choices'] and d['choice'] in b['choices'],'stale or invalid review')
            key=d['choice']
            sub={'groups':{name:{key:merged['groups'][name][key]}}}
            b=bind(sub,context,roles,units,capabilities)[name]
        if b['status']=='bound':
            selected[name]=merged['groups'][name][key or b['choices'][0]]
        else:pending[name]=b
    return dict(selected=selected,pending=pending,decisions=decisions,packages=merged['packages'],
                aliases=merged['aliases'],context=context)
