import test from 'node:test';
import assert from 'node:assert/strict';
import {DATA,World,hand} from '../shared/world.js';
import {S,G,DT,Player,verticalStep} from '../shared/physics.js';
import {Pilot} from './pilot.js';
const floor={name:'floor',lo:[-100,-1,-100],hi:[100,0,100]};
const fixture=(extra={})=>({kind:'challenge',precision:false,boxes:[floor],spawn:[0,0,0],ropes:[],hazards:[],spikes:[],monkeys:[],recoveries:[],rejoin_indices:[],route:[],boosts:[],rope_route_start:-1,goal:{lo:[90,90,90],hi:[91,91,91]},...extra});

test('bananas survive beyond the old five-second and 22-metre limits',()=>{
 const w=new World(fixture());w.projectiles=[{pos:[0,10,0],velocity:[3.6,0,0],age:0,distance:0,radius:G.banana_radius}];
 for(let i=0;i<960;i++)w.step();assert.equal(w.projectiles.length,1);assert.ok(w.projectiles[0].distance>28);
 for(let i=0;i<400;i++)w.step();assert.equal(w.projectiles.length,0);
});
test('every authored rope can be hit through an unobstructed banana lane',()=>{
 const stage=DATA.stages[0];
 for(let i=0;i<stage.ropes.length;i++){
  const monkey=stage.monkeys[i],r=stage.ropes[i];
  const w=new World({...stage,monkeys:[{...monkey,phase:monkey.interval-.01}]}),p=w.add('p');
  p.pos=[r.x,r.top,r.z];p.rope=r;p.grounded=false;
  for(let j=0;j<180;j++)w.step();assert.ok(p.hit_count>=1,`rope ${i}`);
 }
});

test('monkeys fire on schedule with no player and never steer or accelerate shots',()=>{
 const m={pos:[0,5,0],interval:1,phase:.25,speed:3.6,direction:[2,0,0],range:0};
 const w=new World(fixture({monkeys:[m]}));
 for(let i=0;i<92;i++)w.step();
 assert.equal(w.projectiles.length,1);const b=w.projectiles[0],start=[...b.pos],velocity=[...b.velocity];
 for(let i=0;i<12;i++)w.step();
 assert.deepEqual(b.velocity,velocity);assert.deepEqual(velocity,[3.6,0,0]);
 assert.ok(Math.abs(b.pos[0]-start[0]-3.6*12*DT)<1e-9);assert.equal(b.pos[1],start[1]);
 const p=w.add('far');p.pos=[70,0,70];
 for(let i=0;i<720;i++)w.step();
 assert.ok(w.projectiles.length>=4);assert.ok(w.projectiles.every(b=>b.radius===G.banana_radius));
 assert.ok(w.projectiles.every(b=>b.age<G.projectile_lifetime&&b.distance<G.projectile_max_distance));
});

test('terrain, distance, lifetime and bounded pool dispose straight projectiles',()=>{
 const w=new World(fixture({boxes:[floor,{name:'wall',lo:[1,1,-2],hi:[1.01,4,2]}]}));
 w.projectiles=[{pos:[0,2,0],velocity:[1000,0,0],radius:.39,age:0,distance:0}];w.step();assert.equal(w.projectiles.length,0);
 w.projectiles=[{pos:[0,10,0],velocity:[1,0,0],radius:.39,age:G.projectile_lifetime-DT/2,distance:0}];w.step();assert.equal(w.projectiles.length,0);
 w.projectiles=[{pos:[0,10,0],velocity:[100,0,0],radius:.39,age:0,distance:G.projectile_max_distance-.1}];w.step();assert.equal(w.projectiles.length,0);
 const m={pos:[0,10,0],direction:[1,0,0],interval:.05,phase:0,speed:4,range:0},v=new World(fixture({monkeys:[m]}));
 for(let i=0;i<2400;i++)v.step();assert.ok(v.projectiles.length<=G.projectile_limit);
});

test('continuous exposed spike contact does not retrigger when immunity expires',()=>{
 const h={base:[0,0,0],size:[40,20,40],period:10,phase:1,warning:.2,extending:.1,holding:8,retracting:.1};
 const w=new World(fixture({hazards:[h]})),p=w.add('p');
 for(let i=0;i<180;i++)w.step();
 assert.equal(p.hit_count,1);assert.ok(p.grounded);assert.equal(p.velocity[1],0);
 const restored=new World(w.stage);restored.restore(w.snapshot());
 for(let i=0;i<120;i++){w.step();restored.step();}assert.deepEqual(restored.snapshot(),w.snapshot());
});

test('lower spike impulse exceeds a normal jump and lasts less than the old impulse',()=>{
 const trace=speed=>{let y=0,v=speed,apex=0,t=0;do{const [dy,next]=verticalStep(v,DT);y+=dy;v=next;apex=Math.max(apex,y);t+=DT;}while(y>0);return {apex,t};};
 const current=trace(S.spike_vertical_speed),old=trace(12);
 assert.ok(Math.abs(current.apex-S.spike_vertical_speed**2/(2*S.gravity))<.001);assert.ok(current.apex>S.jump_height);assert.ok(current.apex<old.apex);assert.ok(current.t<old.t);
});

export function normalGraph(stage,removedGate){
 const boxes=stage.boxes,edges=boxes.map(()=>[]),center=b=>b.lo.map((v,i)=>(v+b.hi[i])/2);
 const indexAt=point=>boxes.findIndex(b=>Math.abs(b.hi[1]-point[1])<1e-7&&[0,2].every(a=>point[a]>=b.lo[a]&&point[a]<=b.hi[a]));
 function reaches(a,b,speed,contactHeight=0){
  const rise=b.hi[1]-a.hi[1]-contactHeight,height=speed**2/(2*S.gravity);if(rise>height+1e-9)return false;
  const gravity=S.gravity*S.fall_gravity_multiplier,drop=height-rise,capDistance=S.max_fall_speed**2/(2*gravity);
  const descent=drop<=capDistance?Math.sqrt(2*drop/gravity):S.max_fall_speed/gravity+(drop-capDistance)/S.max_fall_speed;
  const flight=speed/S.gravity+descent;
  const distance=Math.hypot(...[0,2].map(i=>Math.max(0,Math.abs(center(a)[i]-center(b)[i])-(a.hi[i]-a.lo[i]+b.hi[i]-b.lo[i])/2-2*S.half_width)));
  return distance<=S.move_speed*(flight+DT); // Overestimates real reach, including edge overhang.
 }
 for(let a=0;a<boxes.length;a++)for(let b=0;b<boxes.length;b++)if(a!==b&&reaches(boxes[a],boxes[b],S.jump_speed))edges[a].push(b);
 for(const [i,g]of stage.boosts.entries())if(i!==removedGate){const a=indexAt(stage.route[g.takeoff_index]);for(let b=0;b<boxes.length;b++)if(reaches(boxes[a],boxes[b],S.spike_vertical_speed,stage.hazards[g.spike_index].size[1]))edges[a].push(b);}
 const reachable=new Set([0]),queue=[0];while(queue.length)for(const next of edges[queue.shift()])if(!reachable.has(next)){reachable.add(next);queue.push(next);}
 return reachable.has(indexAt(stage.route.at(-1)));
}

test('stage two authors six legacy jump boost gates',()=>{
 const stage=DATA.stages[1];assert.equal(stage.boosts.length,6);assert.ok(stage.hazards.every(h=>!h.contact_boost));assert.equal(stage.ropes.length,5);
});

test('no checkpoint changes the start spawn; falling stays physical until out of bounds',()=>{
 for(const stage of DATA.stages){
  assert.deepEqual(stage.checkpoints,[]);
  const w=new World(stage),p=w.add('p');
  const box=stage.boxes.find(b=>b.name==='Rope entry'||b.name==='Section 3 safe');
  p.pos=box.hi.map((v,a)=>a===1?v:(v+box.lo[a])/2);
  w.step();assert.deepEqual(p.spawn,stage.spawn);assert.equal(p.checkpoint_index,-1);
  p.pos=[20,1,20];w.step();assert.equal(p.respawn_count,0);assert.ok(p.pos[1]<1);
  p.pos[1]=-13;w.step();assert.deepEqual(p.pos,stage.spawn);assert.equal(p.respawn_count,1);
 }
});

test('all four stage-one branches finish through every rope; stage two uses six rising-jump boosts',()=>{
 for(const stage of DATA.stages)for(const route of stage.routes){
  const w=new World({...stage,route}),p=w.add('p'),pilot=new Pilot(),grabs=new Set();
  for(let i=0;i<12000&&!p.finished;i++){w.step(new Map([['p',pilot.controls(w,p)]]));if(p.rope)grabs.add(stage.ropes.indexOf(p.rope));}
  assert.ok(p.finished,`${stage.name} ${pilot.index}`);assert.equal(p.respawn_count,0);
  if(stage.sections?.length){assert.ok(p.hit_count>=3);assert.ok(grabs.size>=3);}else{assert.equal(p.hit_count,stage.boosts.length);assert.equal(grabs.size,stage.ropes.length);}
 }
});
