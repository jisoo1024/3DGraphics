import test from 'node:test';import assert from 'node:assert/strict';
import {DATA,World,hand} from '../shared/world.js';import {Player,S,DT,G,spikeHits,spikeBounds} from '../shared/physics.js';import {Pilot} from './pilot.js';import {Rooms} from '../server/rooms.js';
const stage=DATA.stages[1];const floor=stage.boxes[0];
const fixture=extra=>({...stage,boxes:[floor],hazards:[],monkeys:[],ropes:[],...extra});

test('stage two monkeys face their closest rope without tracking players',()=>{
 for(const m of stage.monkeys){
  const rope=[...stage.ropes].sort((a,b)=>Math.hypot(a.x-m.pos[0],a.z-m.pos[2])-Math.hypot(b.x-m.pos[0],b.z-m.pos[2]))[0];
  const delta=[rope.x-m.pos[0],rope.z-m.pos[2]],length=Math.hypot(...delta),n=Math.hypot(...m.direction);
  assert.equal(m.aimed,false);assert.equal(m.direction[1],0);
  assert.ok(Math.abs(m.direction[0]/n-delta[0]/length)<1e-9);
  assert.ok(Math.abs(m.direction[2]/n-delta[1]/length)<1e-9);
 }
});
test('five authored sections, safe summit and exported physical settings',()=>{assert.equal(stage.sections.length,5);assert.equal(stage.ropes.length,5);assert.equal(S.crouch_height,S.height/2);assert.equal(S.hit_invulnerability,1.5);assert.ok(Math.abs(stage.boxes.at(-1).hi[0]-stage.boxes.at(-1).lo[0]-3.2)<1e-9);});
test('active stage two clears from bottom using movement inputs and six rising-jump boosts',()=>{const w=new World(stage),p=w.add('p'),pilot=new Pilot();for(let i=0;i<6000&&!p.finished;i++)w.step(new Map([['p',pilot.controls(w,p)]]));assert.ok(p.finished);assert.equal(p.respawn_count,0);assert.ok(p.hit_count>=6);});
test('running shortcut clears without middle rope; early takeoff misses',()=>{const land=run=>{const p=new Player({...stage,spawn:stage.boxes.find(b=>b.name==='Right upper').hi.map((v,a)=>a===1?v:(v+stage.boxes.find(b=>b.name==='Right upper').lo[a])/2)});for(let i=0;i<run;i++)p.step({move:[-1,0]});p.step({jump:true,move:[-1,0]});for(let i=0;i<150&&!p.grounded;i++)p.step({move:[-1,0]});return p;};assert.ok(land(22).supports().some(b=>b.name==='Left upper'));assert.ok(!land(10).supports().some(b=>b.name==='Left upper'));});
test('all five ropes hold against gravity, climb, descend and reject immediate regrab',()=>{for(const r of stage.ropes){const w=new World({...stage,monkeys:[],hazards:[],spawn:[r.x,r.bottom,r.z]}),p=w.add('p');w.step();assert.equal(p.rope,null);w.step(new Map([['p',{grab:true,climb:1}]]));assert.equal(p.rope,r);const y=p.pos[1];for(let i=0;i<10;i++)w.step(new Map([['p',{climb:1}]]));assert.ok(p.pos[1]>y);const high=p.pos[1];for(let i=0;i<10;i++)w.step(new Map([['p',{climb:-1}]]));assert.ok(p.pos[1]<high);w.step(new Map([['p',{jump:true,move:[1,0]}]]));assert.equal(p.rope,null);w.step(new Map([['p',{grab:true}]]));assert.equal(p.rope,null);}});
test('horizontal spear hits standing players and clears crouching feet',()=>{const h=stage.hazards[1],t=h.warning+h.extending-h.phase+.01+h.period;const p=new Player(fixture({spawn:[h.base[0]+h.size[0]/2,stage.boxes.find(b=>b.name==='Crouch corridor').hi[1],h.base[2]]}));assert.ok(spikeHits(h,p.pos,p,t,t+DT));p.body_height=S.crouch_height;assert.equal(spikeHits(h,p.pos,p,t,t+DT),false);const [lo,hi]=spikeBounds(h,t);assert.ok(hi[0]>lo[0]);assert.equal(spikeHits(h,p.pos,p,4,4+DT),false);});
test('crouch preserves feet and cannot stand until solid headroom clears',()=>{const roof={name:'roof',lo:[-1,.8,-1],hi:[1,1,1]};const p=new Player(fixture({boxes:[floor,roof],spawn:[0,0,0]}));for(let i=0;i<30;i++)p.step({crouch:true});assert.equal(p.body_height,.7);assert.equal(p.pos[1],0);for(let i=0;i<30;i++)p.step();assert.equal(p.body_height,.7);p.moveAxis(0,2);for(let i=0;i<30;i++)p.step();assert.equal(p.body_height,1.4);});
test('ordinary hit ejects rope, lifts away, rejects all additional hits for 1.5 seconds',()=>{const r={x:0,z:0,bottom:0,top:5},p=new Player(fixture({spawn:[0,0,0],ropes:[r]}));p.grab();p.velocity=[2,0,0];assert.ok(p.damage([0,0,0]));assert.ok(p.velocity[0]<0&&p.velocity[1]>0);assert.equal(p.rope,null);const v=[...p.velocity];for(let i=0;i<179;i++){assert.equal(p.damage([100,0,0]),false);p.invulnerability_left=Math.max(0,p.invulnerability_left-DT);}assert.deepEqual(p.velocity,v);p.invulnerability_left=0;assert.ok(p.damage([100,0,0]));});
test('monkeys throw only along their fixed facing direction regardless of player position',()=>{
 for(const m of stage.monkeys){
  assert.equal(m.aimed,false);
  const n=Math.hypot(...m.direction),direction=m.direction.map(v=>v/n);
  const shots=[];
  for(const offset of [[10,0,-8],[-10,8,8]]){
   const w=new World(fixture({precision:true,monkeys:[{...m,aimed:true,phase:m.interval-DT/2}]})),p=w.add('p');
   p.pos=m.pos.map((v,j)=>v+offset[j]);w.step();
   const b=w.projectiles[0];assert.ok(b);
   for(let j=0;j<3;j++)assert.ok(Math.abs(b.velocity[j]-direction[j]*m.speed)<1e-9);
   const source=hand(m,m.pos.map((v,j)=>v+direction[j]));
   for(let j=0;j<3;j++)assert.ok(Math.abs(b.pos[j]-source[j]-b.velocity[j]*DT)<1e-9);
   shots.push([...b.velocity]);assert.equal(w.monkey_targets[0],null);
   p.pos[2]+=3;for(let k=0;k<10;k++)w.step();assert.deepEqual(b.velocity,shots.at(-1));
  }
  assert.deepEqual(shots[0],shots[1]);
 }
});

test('server owns hits, immunity and E flower clear; receipt pays once',()=>{const rooms=new Rooms(),s=rooms.join({name:'숲검증'},{}),r=rooms.rooms.get(s.room);r.run='stage2-test';s.eligible=r.run;rooms.transition(r,1);const p=r.world.players.get(s.id);p.pos=stage.goal.lo.map((v,a)=>a===1?v:(v+stage.goal.hi[a])/2);p.grounded=true;rooms.tick();assert.equal(r.completed,false);rooms.input(s,{seq:1,input:{move:[0,0],portal:true}});rooms.tick();assert.equal(r.completed,false);rooms.input(s,{seq:2,input:{move:[0,0],interact:true}});rooms.tick();assert.equal(r.completed,true);const balance=s.account.meso;for(let i=3;i<50;i++){rooms.input(s,{seq:i,input:{move:[0,0],interact:true}});rooms.tick();}assert.equal(s.account.meso,balance);assert.equal(Object.keys(rooms.store.receipts).length,1);});

test('two authoritative room members climb the full stage and each receive one reward',()=>{
 const rooms=new Rooms(),a=rooms.join({name:'Alpha'},{}),r=rooms.rooms.get(a.room),b=rooms.join({room:a.room,name:'Beta'},{});
 r.run='full-stage2';a.eligible=b.eligible=r.run;rooms.transition(r,1);
 const pilots=new Map([[a.id,new Pilot()],[b.id,new Pilot()]]);
 for(let i=1;i<6500&&!r.completed;i++){
  for(const member of [a,b])rooms.input(member,{seq:i,input:pilots.get(member.id).controls(r.world,r.world.players.get(member.id))});
  rooms.tick();
 }
 assert.equal(r.completed,true);for(const member of [a,b]){const p=r.world.players.get(member.id);assert.equal(p.finished,true);assert.equal(p.respawn_count,0);assert.ok(member.account.meso>=100);}
 const balances=[a.account.meso,b.account.meso];for(let i=0;i<200;i++)rooms.tick();assert.deepEqual([a.account.meso,b.account.meso],balances);assert.equal(Object.keys(rooms.store.receipts).length,2);
});

test('authored roots restore jump-only travel-direction impulses',()=>{
 const root=stage.hazards[stage.boosts[0].spike_index];assert.equal(stage.boosts.length,6);assert.equal(root.contact_boost,false);
 for(const move of [[1,0],[-1,0]]){const w=new World(fixture({spawn:[0,0,0],hazards:[{...root,base:[0,0,0]}]})),p=w.add('p');p.velocity=[move[0]*2,0,0];p.grounded=true;w.step(new Map([['p',{jump:true,move}]]));assert.equal(p.velocity[1],S.spike_vertical_speed);assert.ok(p.velocity[0]*move[0]>0);}
 const w=new World(fixture({spawn:[0,0,0],hazards:[{...root,base:[0,0,0]}]})),p=w.add('p');w.step();assert.equal(p.hit_count,1);assert.equal(p.velocity[1],0);assert.equal(p.grounded,true);
});
