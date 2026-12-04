import test from 'node:test';
import assert from 'node:assert/strict';
import {World} from '../shared/world.js';
import {S,DT,spikeState,spikeHits} from '../shared/physics.js';
import DATA from '../shared/course.json' with {type:'json'};
const hazard={name:'spike',base:[0,0,0],size:[.4,.4,.4],period:4,phase:0,warning:.8,extending:.15,holding:.45,retracting:.2,launch_direction:[1,0,0]};
function setup(time=.8-DT/2){
 const w=new World({boxes:[{name:'floor',lo:[-20,-1,-20],hi:[20,0,20]}],spawn:[0,0,0],ropes:[],monkeys:[],hazards:[hazard],spikes:[],kind:'town'});
 w.time=time;return [w,w.add('p')];
}
test('rising spike boosts a timed jump in actual travel direction, including opposite the route',()=>{
 for(const move of [[1,0],[-1,0],[0,-1],[1,1]]){
  const [w,p]=setup();p.velocity=[move[0]*2,0,move[1]*2];
  w.step(new Map([['p',{jump:true,move}]]));
  assert.equal(p.velocity[1],S.spike_vertical_speed);
  assert.ok(p.velocity[0]*move[0]+p.velocity[2]*move[1]>0);
  assert.ok(Math.abs(Math.hypot(p.velocity[0],p.velocity[2])-S.spike_horizontal_speed)<1e-9);
  assert.equal(p.jump_active,false);
 }
});
test('standing still on an emerging spike gives damage without an automatic launch',()=>{
 const [w,p]=setup();w.step();assert.equal(p.hit_count,1);assert.equal(p.velocity[1],0);assert.equal(p.grounded,true);
});
test('jumping in place gets vertical boost without invented horizontal direction',()=>{
 const [w,p]=setup();w.step(new Map([['p',{jump:true}]]));
 assert.deepEqual(p.velocity,[0,S.spike_vertical_speed,0]);
});
test('falling or externally launched characters do not receive jump boost',()=>{
 for(const [vy,active] of [[-1,true],[2,false]]){
  const [w,p]=setup();p.pos[1]=.1;p.velocity[1]=vy;p.grounded=false;p.jump_active=active;
  w.step();assert.notEqual(p.velocity[1],S.spike_vertical_speed);
 }
});
test('holding and retracting spikes damage even when the player jumps',()=>{
 for(const time of [.98,1.41]){
  const [w,p]=setup(time);w.step(new Map([['p',{jump:true,move:[1,0]}]]));
  assert.equal(p.hit_count,1);assert.ok(p.velocity[1]<S.jump_speed);
 }
});
test('early jumps above the spike reach are not boosted',()=>{
 const [w,p]=setup();p.pos[1]=.7;p.velocity[1]=2;p.grounded=false;p.jump_active=true;
 w.step();assert.equal(p.hit_count,0);assert.ok(p.velocity[1]<2);
});
test('jump eligibility survives snapshots and resets on landing and respawn',()=>{
 const [w,p]=setup(.2);w.step(new Map([['p',{jump:true}]]));
 const [copy,q]=setup();copy.restore(w.snapshot());assert.equal(q.jump_active,true);
 for(let i=0;i<90;i++){w.step();copy.step();}assert.deepEqual(copy.snapshot(),w.snapshot());
 assert.equal(p.jump_active,false);p.jump_active=true;p.respawn();assert.equal(p.jump_active,false);
});
test('authored roots stay fully exposed and collidable throughout every cycle',()=>{
 for(const stage of DATA.stages)for(const h of stage.hazards.filter(h=>h.permanent)){
  assert.equal(h.permanent,true);assert.equal(h.model_role,'Root_Thorn');
  const [,p]=setup();p.pos=[...h.base];
  for(const t of [0,.8,1.1,2.8,9,37]){
   assert.deepEqual(spikeState(h,t),['extended',1]);
   assert.equal(spikeHits(h,p.pos,p,t,t+DT),true);
  }
 }
});
test('permanent roots boost ascending jumps at any time, while standing only takes damage',()=>{
 for(const time of [0,.98,1.41,3.2]){
  const [w,p]=setup(time);w.stage.hazards=[{...hazard,permanent:true}];
  w.step(new Map([['p',{jump:true,move:[-1,0]}]]));
  assert.equal(p.velocity[1],S.spike_vertical_speed);assert.ok(p.velocity[0]<0);
  const [v,q]=setup(time);v.stage.hazards=w.stage.hazards;v.step();
  assert.equal(q.hit_count,1);assert.equal(q.velocity[1],0);
 }
});
test('roots sit inside the outgoing rim and leave a full character-sized landing area',()=>{
 const stage=DATA.stages[1];
 for(const gate of stage.boosts){
  const h=stage.hazards[gate.spike_index],center=stage.route[gate.takeoff_index];
  const pad=stage.boxes.find(b=>Math.abs(b.hi[1]-center[1])<1e-8&&[0,2].every(a=>center[a]>=b.lo[a]&&center[a]<=b.hi[a]));
  for(const a of [0,2]){
   assert.ok(h.base[a]-h.size[a]/2>=pad.lo[a]-.000001);
   assert.ok(h.base[a]+h.size[a]/2<=pad.hi[a]+.000001);
  }
  assert.ok(h.base.reduce((sum,v,a)=>sum+(v-center[a])*h.launch_direction[a],0)>.3);
  const length=Math.hypot(...h.launch_direction);
  const landing=center.map((v,a)=>v-h.launch_direction[a]/length*.22);
  for(const a of [0,2]){
   assert.ok(landing[a]-S.half_width>=pad.lo[a]-.000001);
   assert.ok(landing[a]+S.half_width<=pad.hi[a]+.000001);
  }
  const w=new World({...stage,spawn:landing}),p=w.add('p');
  for(let i=0;i<60;i++)w.step();
  assert.equal(p.hit_count,0);assert.ok(p.grounded);
 }
});
