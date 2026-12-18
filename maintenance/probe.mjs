import {readNativeProject} from '../electron/native-project.cjs'
import {projectFromNativeFiles} from '../lib/project.ts'
import {ProjectCore} from '../core/project-core.ts'
import C from 'clipper-lib'
import path from 'node:path'
async function load(file){
 return new ProjectCore(projectFromNativeFiles(await readNativeProject(path.resolve(file))))
}
function paths(z){
 return (z.filledPolygons??[]).map(p=>p.points.map(({x,y})=>({X:Math.round(x*1e6),Y:Math.round(y*1e6)})))
}
async function run(){
 const core=await load(process.argv[2])
 const board=()=>core.getSnapshot().project.pcb
 core.execute('layout.fill',{boardId:board().id})
 const b=board()
 const k=(await load(process.argv[3])).getSnapshot().project.pcb
 const rows=[]
 for(const z of b.zones.filter(z=>!z.keepout&&z.fillEnabled!==false)){
  const ref=k.zones.find(q=>q.id===z.id&&q.layer===z.layer)
  if(!ref)throw Error('Missing zone '+z.id)
  const a=paths(z),d=paths(ref),c=new C.Clipper(),out=[]
  if(a.length)c.AddPaths(a,C.PolyType.ptSubject,true)
  if(d.length)c.AddPaths(d,C.PolyType.ptClip,true)
  if((a.length||d.length)&&!c.Execute(C.ClipType.ctXor,out,C.PolyFillType.pftEvenOdd,C.PolyFillType.pftEvenOdd))throw Error('xor failed')
  rows.push({id:z.id,net:b.nets.find(n=>n.id===z.netId)?.name,layer:z.layer,openpe:a.length,kicad:d.length,xor_mm2:Math.abs(out.reduce((s,p)=>s+C.Clipper.Area(p),0))/1e12})
 }
 if(!rows.length)throw Error('No zones')
 console.log(JSON.stringify(rows,null,2))
}
run().catch(e=>{console.error(e);process.exitCode=1})
