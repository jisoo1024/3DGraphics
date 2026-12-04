import test from 'node:test';
import assert from 'node:assert/strict';
import {DATA,World} from '../shared/world.js';
import {Player} from '../shared/physics.js';
import {Pilot} from './pilot.js';

test('four compass branches complete with real inputs and active hazards',()=>{
 for(const stage of DATA.stages.filter(s=>!s.sections?.length))for(const route of stage.routes){
  const world=new World({...stage,route,recoveries:[],rejoin_indices:[]}),p=world.add('p'),pilot=new Pilot();
  for(let i=0;i<120*90&&!p.finished;i++)world.step(new Map([['p',pilot.controls(world,p)]]));
  assert.equal(p.finished,true,`${stage.name}, ${route[3]}`);assert.equal(p.respawn_count,0);assert.equal(p.hit_count,stage.boosts.length);assert.deepEqual(pilot.visited,Array.from({length:stage.route.length-2},(_,i)=>i+1));
 }
});

test('broken bridges contain no hidden landing surface; walking falls, jumping crosses',()=>{
 for(const stage of DATA.stages.filter(s=>s.gaps.length)){
  const floor=stage.boxes[0];assert.ok(Math.abs((floor.hi[0]-floor.lo[0])*(floor.hi[2]-floor.lo[2])-52*52)<1e-6);
  assert.equal(stage.routes.length,4);assert.equal(stage.gaps.length,4);
  assert.deepEqual([...stage.route_names].sort(),['east','north','south','west']);
  for(const gap of stage.gaps){
   const midpoint=gap.start.map((v,i)=>(v+gap.end[i])/2);
   assert.equal(stage.boxes.some(b=>Math.abs(b.hi[1]-midpoint[1])<.1&&[0,2].every(i=>b.lo[i]<midpoint[i]&&midpoint[i]<b.hi[i])),false);
   const walk=new Player({...stage,spawn:gap.start});
   const delta=[gap.end[0]-gap.start[0],gap.end[2]-gap.start[2]],length=Math.hypot(...delta);
   for(let i=0;i<90;i++)walk.step({move:delta.map(v=>v/length)});
   assert.ok(walk.pos[1]<gap.start[1]-.4);
   const [x,y,z]=gap.end,goal={lo:[x-.7,y,z-.7],hi:[x+.7,y+1,z+.7]};
   const world=new World({...stage,spawn:gap.start,route:[gap.start,gap.end],goal,hazards:[],monkeys:[],recoveries:[],rejoin_indices:[]});
   const p=world.add('p'),pilot=new Pilot();
   for(let i=0;i<400&&!p.finished;i++)world.step(new Map([['p',pilot.controls(world,p)]]));
   assert.equal(p.finished,true,gap.name);assert.equal(p.respawn_count,0);
  }
 }
});
