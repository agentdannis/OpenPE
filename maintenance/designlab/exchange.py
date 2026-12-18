"""Read-only, offline knowledge exchange. The only output is JSON on stdout."""
import argparse,json,sys
from pathlib import Path
from plugins import packs
from kernel.graph import canonical

def load(file):
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj: raise ValueError('duplicate key '+k)
            obj[k]=v
        return obj
    return json.loads(Path(file).read_bytes(),object_pairs_hook=unique)

def combine(files,aliases,local=None,decisions=None,mode='fusion'):
    if not files:raise ValueError('missing packages')
    merged=packs.merge([load(k) for k in files],load(aliases) if aliases else {})
    if local is None:return dict(**merged,review_pairs=packs.proposals(merged))
    matches=packs.bind(merged,*local)
    if mode=='bind':return matches
    result=packs.select(merged,matches,load(decisions) if decisions else {},*local)
    result['review_pairs']=packs.proposals(merged)
    result['state']='proposal'
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files',nargs='+')
    parser.add_argument('--aliases')
    parser.add_argument('--target')
    parser.add_argument('--decisions')
    args=parser.parse_args()
    local=None
    if args.target:
        t=load(args.target)
        local=t['context'],t['roles'],t['units'],{tuple(a) for a in t['capabilities']}
    elif args.decisions:raise ValueError('decisions need target')
    print(canonical(combine(args.files,args.aliases,local,args.decisions)))

if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,KeyError,OSError) as exc:
        print(canonical(dict(state='blocked',error=str(exc))),file=sys.stderr)
        sys.exit(2)
