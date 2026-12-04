import {test} from 'node:test';
import assert from 'node:assert/strict';
import {DATA} from '../shared/world.js';
import {mapGeometry,fitMap,DOT_COLORS} from '../src/minimap.js';
test('all blocks and rope connections fit fixed map at desktop and compact sizes',()=>{
 for(const stage of [DATA.village,...DATA.stages])for(const [w,h]of [[230,164],[180,126]]){
  const geometry=mapGeometry(stage,DATA.facilities),fit=fitMap(geometry,w,h);
  const points=geometry.boxes.flatMap(b=>[b.lo[0],b.hi[0]].flatMap(x=>[b.lo[1],b.hi[1]].flatMap(y=>[b.lo[2],b.hi[2]].map(z=>[x,y,z]))));
  for(const r of stage.ropes)points.push([r.x,r.bottom,r.z],[r.x,r.top+1.4,r.z]);
  for(const p of points){const [x,y]=fit.project(p);assert.ok(x>=9.9&&x<=w-9.9&&y>=9.9&&y<=h-9.9);}
  assert.deepEqual(fit.project(stage.spawn),fitMap(geometry,w,h).project(stage.spawn));
 }
});
test('five distinct marker colors',()=>assert.equal(new Set(Object.values(DOT_COLORS)).size,5));
