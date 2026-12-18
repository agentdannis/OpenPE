import ast,copy,hashlib,unittest,tempfile,sys,json
from pathlib import Path
from kernel.graph import Graph,digest
from plugins import packs,bench,decision

def sample(author='A'):
    return dict(schema='designlab/1',author=author,version='1.0.0',items=dict(stress=dict(
        law='inductance',mechanism='switching',intent='limit peak',relation='pair',
        scope={'topology':'converter'},roles=['switch'],metrics={'peak':'V'},
        steps=[dict(output='wave',needs=[],capability='simulate',gate='complete'),
               dict(output='peak',needs=['wave'],capability='maximum',gate='finite')])))
def binding():return ({'topology':'converter'},{'switch':['other-id']},{'peak':'V'},
                      {('simulate','complete'),('maximum','finite')})

class GraphTests(unittest.TestCase):
    def test_isolation(self):
        for file in Path('kernel').glob('*.py'):
            for node in ast.walk(ast.parse(file.read_text())):
                if isinstance(node,(ast.ImportFrom,ast.Import)):
                    for name in [node.module] if isinstance(node,ast.ImportFrom) else [n.name for n in node.names]:
                        self.assertIn(name.split('.')[0],sys.stdlib_module_names)
    def test_cache(self):
        def run(home,board,limit):
            g=Graph(home)
            g.add('wave',[],board,1,lambda d,c:c*2)
            g.add('decision',['wave'],limit,1,lambda d,c:d['wave']<c)
            g.evaluate(['decision'])
            return g
        with tempfile.TemporaryDirectory() as h,tempfile.TemporaryDirectory() as cold:
            a=run(h,2,7);b=run(h,2,3);c=run(h,1,3)
            self.assertTrue(b.traces['wave']['hit']);self.assertFalse(b.traces['decision']['hit'])
            self.assertNotEqual(a.values,b.values)
            self.assertFalse(c.traces['wave']['hit'])
            self.assertEqual(c.values,run(cold,1,3).values)
            self.assertEqual(c.related('wave',True),['decision','wave'])
            Path(h,c.traces['wave']['key']+'.json').write_text('{}')
            self.assertFalse(run(h,1,3).traces['wave']['hit'])
    def test_cycle(self):
        g=Graph('.');g.add('a',['b'],{},1,None)
        with self.assertRaises(ValueError):g.validate()
        g.add('b',['a'],{},1,None)
        with self.assertRaises(ValueError):g.validate()

class Fusion(unittest.TestCase):
    def test_merge_and_resolve(self):
        a,b,c=map(sample,'ABC'); c['items']['stress']['relation']='separate'
        b['items']['extra']=copy.deepcopy(b['items']['stress'])
        m=packs.merge([a,b,c])
        self.assertEqual(m,packs.merge([c,b,a]))
        self.assertEqual(len(m['conflicts']),1)
        self.assertEqual(len(m['groups']['stress']),2)
        self.assertEqual(len(m['groups']['stress'][digest(a['items']['stress'])]['sources']),2)
        self.assertTrue(packs.proposals(m))
        x=packs.bind(m,*binding())
        s=packs.select(m,x,{},*binding())
        self.assertEqual(set(s['pending']),{'stress'})
        self.assertEqual(set(s['selected']),{'extra'})
        decision={'stress':dict(reviewer='reviewer',reason='tested',choice=digest(a['items']['stress']),candidates=x['stress']['choices'])}
        self.assertFalse(packs.select(m,x,decision,*binding())['pending'])
        decision['stress']['candidates']=[]
        with self.assertRaises(ValueError):packs.select(m,x,decision,*binding())
    def test_scope_units(self):
        a,b=sample(),sample('B');b['items']['stress']['scope']['topology']='different'
        m=packs.merge([a,b]);self.assertFalse(m['conflicts'])
        ctx,roles,units,cap=binding()
        self.assertEqual(packs.bind(m,ctx,roles,units,cap)['stress']['status'],'bound')
        for args in [({},roles,units,cap),(ctx,{},units,cap),(ctx,roles,{'peak':'mV'},cap),(ctx,roles,units,{})]:
            self.assertEqual(packs.bind(m,*args)['stress']['status'],'review')
    def test_alias(self):
        a,b=sample(),sample('B');b['items']['same']=b['items'].pop('stress')
        self.assertEqual(len(packs.merge([a,b],{'B@1.0.0/same':'stress'})['groups']),1)
    def test_reject(self):
        a=sample();b=sample();b['items']['stress']['relation']='new'
        with self.assertRaises(ValueError):packs.merge([a,b])
        for attr,val in [('schema','bad'),('code','do not run')]:
            with self.assertRaises(ValueError):packs.merge([{**a,attr:val}])
    def test_recipe(self):
        a=sample()['items']['stress']
        registry={('simulate','complete'):(lambda d:[1,3],bool),('maximum','finite'):(lambda d:max(d['wave']),bool)}
        self.assertEqual(packs.execute(a,registry)['results']['peak'],3)
        registry['simulate','complete']=(lambda d:[],bool)
        self.assertEqual(packs.execute(a,registry)['blocked'],'wave')
        self.assertEqual(packs.execute(a,{})['blocked'],'wave')

class Physics(unittest.TestCase):
    def test_no_interpolation(self):
        rule=dict(kind='hard',op='<',bound=2)
        x=decision.sweep([dict(l=i,y=j) for i,j in enumerate([1,3,1])],'l',['y'],{'y':rule},['y'])
        self.assertEqual(x['joint'],[0,2])
        self.assertEqual(decision.assess(rule,2)['state'],'outside')
        self.assertEqual(decision.assess(rule,None)['state'],'missing')
    def test_evidence(self):
        raw=b'synthetic-test';expected=dict(pair=['p','n'],unit='V')
        entry=dict(identity=expected,role='holdout',value=5,uncertainty=.1,instrument='test',probe='test',bandwidth_Hz=100,
                   serial='test',operator='test',date='2026-01-01',raw_sha256=hashlib.sha256(raw).hexdigest())
        with tempfile.TemporaryDirectory() as h:
            bench.ingest(h,entry,expected,raw)
            self.assertEqual(len(list(bench.records(h))),1)
            for x in [dict(entry,role='calibration'),dict(entry,identity=dict(expected,unit='A')),dict(entry,value=float('nan'))]:
                with self.assertRaises(ValueError):bench.ingest(h,x,expected,raw)
            self.assertEqual(bench.residual(entry,3,'v1')['delta'],2)
            next(Path(h).glob('*.raw')).write_bytes(b'changed')
            with self.assertRaises(ValueError):list(bench.records(h))
