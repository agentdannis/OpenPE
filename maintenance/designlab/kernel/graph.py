"""Small, solver-independent DAG. All values are JSON, immutable by convention."""
from graphlib import TopologicalSorter
from pathlib import Path
import hashlib,json,time,os,tempfile

def canonical(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':'))
def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False,encoding='utf8') as f:
        f.write(canonical(data))
    os.replace(f.name,path)
class Graph:
    def __init__(self,home):
        self.home=Path(home)
        self.nodes={}; self.traces={}; self.values={}
    def add(self,name,deps,config,version,fn):
        if name in self.nodes: raise ValueError('duplicate provider '+name)
        self.nodes[name]=(tuple(deps),config,version,fn)
    def validate(self):
        edges={k:v[0] for k,v in self.nodes.items()}
        for k,ds in edges.items():
            if len(ds)!=len(set(ds)) or not set(ds)<=set(edges): raise ValueError('dependency '+k)
        return list(TopologicalSorter(edges).static_order())
    def evaluate(self,targets):
        self.validate()
        def visit(n):
            if n in self.values: return self.values[n]
            ds,cfg,ver,fn=self.nodes[n]
            args={k:visit(k) for k in ds}
            start=time.perf_counter()
            key=digest([n,ver,cfg,{d:self.traces[d]['hash'] for d in ds}])
            path=self.home/(key+'.json'); hit=False
            if path.exists():
                try:
                    record=json.loads(path.read_bytes())
                    value=record['value']
                    hit=record['key']==key and digest(value)==record['hash']
                except (KeyError,TypeError,ValueError): pass
            if not hit:
                value=fn(args,cfg)
                save(path,dict(value=value,key=key,hash=digest(value)))
            self.traces[n]=dict(key=key,hash=digest(value),hit=hit,inputs=list(ds),
                                version=ver,ms=round(1000*(time.perf_counter()-start),2))
            self.values[n]=value
            return value
        return {k:visit(k) for k in targets}
    def related(self,start,reverse=False):
        if start not in self.nodes: raise KeyError(start)
        seen=set(); todo=[start]
        while todo:
            k=todo.pop()
            if k in seen:continue
            seen.add(k)
            todo.extend([n for n,(ds,*_) in self.nodes.items() if k in ds] if reverse else self.nodes[k][0])
        return sorted(seen)
