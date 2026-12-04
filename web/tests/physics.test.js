import test from 'node:test';
import assert from 'node:assert/strict';
import {Player,DT,S,verticalStep,sweep,spikeHits} from '../shared/physics.js';
import {World,DATA,rewardFor,atGoal} from '../shared/world.js';
import {Pilot} from './pilot.js';
const floor={name:'floor',lo:[-100,-1,-100],hi:[100,0,100]},box=(name,lo,hi,drop_through=false)=>({name,lo,hi,drop_through});
const fixture=(boxes=[floor],spawn=[0,0,0],ropes=[])=>({boxes,spawn,ropes,monkeys:[],hazards:[],spikes:[],kind:'town',recoveries:[],rejoin_indices:[]});
const step=(p,n,input={})=>{for(let i=0;i<n;i++)p.step(input);};
test('smaller banana hitbox ignores grazes and still sweeps fast direct hits',()=>{
 for(const [z,hit] of [[.65,0],[.5,1],[0,1]]){
  const w=new World({...fixture(),goal:box('goal',[90,20,90],[91,21,91])}),p=w.add('p');
  w.projectiles=[{pos:[-2,.7,z],velocity:[480,0,0],age:0,distance:0,radius:DATA.settings.banana_radius}];
  w.step();assert.equal(p.hit_count,hit);
 }
});
test('diagonal normalization and exact configured apex at fixed 120Hz',()=>{const a=new Player(fixture()),b=new Player(fixture());step(a,120,{move:[1,0]});step(b,120,{move:[1,1]});assert.ok(Math.abs(Math.hypot(a.pos[0],a.pos[2])-Math.hypot(b.pos[0],b.pos[2]))<1e-8);const p=new Player(fixture());p.step({jump:true});step(p,Math.round(S.time_to_apex/DT)-1);assert.ok(Math.abs(p.pos[1]-S.jump_height)<1e-9);step(p,90);assert.equal(p.pos[1],0);assert.equal(p.grounded,true);});
test('30,60,144 and 5 render FPS produce identical fixed-step displacement',()=>{const run=fps=>{const p=new Player(fixture());let acc=0;for(let f=0;f<fps*2;f++){acc+=1/fps;while(acc+1e-9>=DT){p.step({move:[1,.5],jump:true});acc-=DT;}}return p.snapshot();};assert.deepEqual(run(5),run(144));assert.deepEqual(run(30),run(60));});
test('swept axis clips extreme speed at thin wall and thin floor',()=>{const p=new Player(fixture([floor,box('thin',[1,0,-1],[1.001,3,1])]));p.velocity[0]=1000;assert.equal(p.moveAxis(0,20),true);assert.ok(Math.abs(p.pos[0]-.68)<1e-10);p.pos=[0,10,0];p.moveAxis(1,-100);assert.equal(p.pos[1],0);});
test('solid ceiling blocks standing; one-way ceiling does not',()=>{const roof=box('roof',[-2,.5,-2],[2,.6,2]),p=new Player(fixture([floor,roof]));p.body_height=.4;step(p,30);assert.ok(p.body_height<=.4+1e-9);assert.equal(p.canStand(),false);roof.drop_through=true;step(p,30);assert.equal(p.canStand(),true);assert.ok(Math.abs(p.body_height-1.4)<1e-9);});
test('one-way pass from below, land on top, drop exactly one layer',()=>{const a=box('a',[-2,0,-2],[2,.2,2],true),b=box('b',[-2,.71,-2],[2,.95,2],true),p=new Player(fixture([floor,a,b]));p.step({jump:true});step(p,160);assert.equal(p.pos[1],.95);p.step({crouch:true,jump:false});p.step({crouch:true,jump:true});step(p,90);assert.equal(p.pos[1],.2);assert.equal(p.drop_platform,null);p.step({jump:false});p.step({crouch:true,jump:true});step(p,90);assert.equal(p.pos[1],0);});
test('solid co-support forbids drop; held jump never auto jumps',()=>{const p=new Player(fixture([floor,box('overlay',[-2,-.2,-2],[2,0,2],true)]));p.step({crouch:true,jump:true});assert.equal(p.drop_platform,null);step(p,200,{jump:true});assert.equal(p.pos[1],0);});
test('rope grab, stationary hold, climb, simultaneous modifiers, jump release',()=>{const p=new Player(fixture([floor],[0,0,0],[{x:.5,z:0,bottom:0,top:3}]));p.step({grab:true,climb:1});assert.ok(p.rope);step(p,60,{climb:1});assert.ok(p.pos[1]>1.4);const y=p.pos[1];step(p,30,{climb:0});assert.equal(p.pos[1],y);step(p,30,{climb:-1});assert.ok(p.pos[1]<y);p.step({jump:true,move:[1,0]});assert.equal(p.rope,null);assert.ok(p.velocity[1]>S.jump_speed-S.gravity*DT-1e-8);});
test('knockback, invulnerability, physical falling and respawn latch',()=>{const p=new Player(fixture());p.damage([0,0,-1],true);assert.equal(p.velocity[1],S.spike_vertical_speed);assert.equal(p.damage([0,0,0]),false);step(p,20,{move:[0,-1]});assert.ok(p.velocity[2]>0);p.pos[1]=-13;p.jumpDown=true;p.step({jump:true});assert.deepEqual(p.pos,p.spawn);assert.equal(p.jumpDown,true);assert.equal(p.respawn_count,1);});
test('relative segment collision catches fast projectile and chooses terrain first',()=>{assert.equal(sweep([-10,0,0],[10,0,0],[-.1,-1,-1],[.1,1,1]),.495);const stage=fixture([floor,box('wall',[-1,0,-1],[-.99,2,1])]);const w=new World(stage),p=w.add('p');w.projectiles.push({id:0,pos:[-2,.7,0],velocity:[1000,0,0],age:0,radius:.1});w.step();assert.equal(p.hit_count,0);assert.equal(w.projectiles.length,0);stage.boxes=[floor];const v=new World(stage),q=v.add('p');v.projectiles.push({id:0,pos:[-2,.7,0],velocity:[1000,0,0],age:0,radius:.1});v.step();assert.equal(q.hit_count,1);});
test('spike transitions include exposure between boundary cuts',()=>{const h={...DATA.stages[1].hazards[0],permanent:false},p=new Player(fixture());p.pos=[...h.base];const t=h.warning-h.phase;assert.equal(spikeHits(h,p.pos,p,t-.01,t+h.extending+.1),true);assert.equal(spikeHits(h,p.pos,p,3,3.01),false);});
test('snapshot preserves rope/drop/jump latches and deterministic continuation',()=>{const stage=DATA.village,a=new Player(stage),b=new Player(stage);step(a,80,{move:[.5,-1],jump:true});b.restore(a.snapshot());for(let i=0;i<200;i++){a.step({move:[1,0]});b.step({move:[1,0]});}assert.deepEqual(a.snapshot(),b.snapshot());});
test('input-only pilot clears both original courses with active hazards',()=>{const report=[];for(const stage of DATA.stages){const w=new World(stage),p=w.add('p'),pilot=new Pilot();for(let i=0;i<24000&&!p.finished;i++)w.step(new Map([['p',pilot.controls(w,p)]]));assert.equal(p.finished,true,`${stage.name}: index ${pilot.index}, pos ${p.pos}`);report.push({stage:stage.name,time:w.time,hits:p.hit_count});}console.log('Course route verification',report);assert.equal(rewardFor(0),580);assert.equal(rewardFor(300),100);});


test('heavy jump preserves takeoff momentum and bounds reversal, drag and terminal fall',()=>{
 const run=()=>{const p=new Player(fixture());step(p,30,{move:[1,0]});p.step({jump:true,move:[1,0]});return p;};
 const reverse=run(),release=run();step(reverse,24,{move:[-1,0]});step(release,24);
 assert.ok(reverse.velocity[0]>3.6);assert.ok(release.velocity[0]>4.4);
 const p=new Player(fixture([floor], [0,100,0]));step(p,180);assert.equal(p.velocity[1],-S.max_fall_speed);
 const [dy,vy]=verticalStep(S.gravity*.003,DT);assert.ok(dy<.001);assert.ok(vy<0);
 const q=run();let apex=0,ticks=0;while(!q.grounded&&ticks<120){apex=Math.max(apex,q.pos[1]);q.step({move:[1,0]});ticks++;}
 assert.ok(Math.abs(apex-S.jump_height)<1e-9);assert.ok(ticks*DT<.55);assert.ok(q.pos[0]<3.6);
});

test('goal requires a landing at the summit height',()=>{
 const stage=DATA.stages[0],p=new Player(stage),goal=stage.goal;
 p.pos=goal.lo.map((v,a)=>a===1?v:(v+goal.hi[a])/2);p.grounded=true;
 assert.equal(atGoal(p,stage),true);p.pos[1]-=1.3;assert.equal(atGoal(p,stage),false);
});
