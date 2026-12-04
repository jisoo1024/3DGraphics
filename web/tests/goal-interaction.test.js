import test from 'node:test';
import assert from 'node:assert/strict';
import {World,DATA} from '../shared/world.js';
import {Rooms} from '../server/rooms.js';

function arrive(world,id){
 const p=world.players.get(id),g=world.stage.goal;
 p.pos=[(g.lo[0]+g.hi[0])/2,g.lo[1],(g.lo[2]+g.hi[2])/2];p.velocity=[0,0,0];p.grounded=true;
 return p;
}
test('arrival waits for SHIFT at portal and E at flowers, with no remote activation',()=>{
 for(const stage of DATA.stages){
  const w=new World(stage),p=w.add('p'),right=stage.goal.name==='Portal'?'portal':'interact',wrong=right==='portal'?'interact':'portal';
  w.step(new Map([['p',{move:[0,0],[right]:true}]]));assert.equal(p.finished,false);
  arrive(w,'p');for(let i=0;i<30;i++)w.step();assert.equal(p.finished,false);
  w.step(new Map([['p',{move:[0,0],[wrong]:true}]]));assert.equal(p.finished,false);
  w.step(new Map([['p',{move:[0,0],[right]:true}]]));assert.equal(p.finished,true);
 }
});
test('server consumes interaction pulses instead of replaying stale input at a later goal',()=>{
 const rooms=new Rooms(),s=rooms.join({name:'모험가'},{}),r=rooms.rooms.get(s.room);
 rooms.transition(r,1);
 rooms.input(s,{seq:1,input:{move:[0,0],interact:true}});rooms.tick();
 const p=arrive(r.world,s.id);rooms.tick();assert.equal(p.finished,false);assert.equal(r.completed,false);
 rooms.input(s,{seq:2,input:{move:[0,0],portal:true}});rooms.tick();assert.equal(p.finished,false);
 rooms.input(s,{seq:3,input:{move:[0,0],interact:true}});rooms.tick();assert.equal(p.finished,true);
});
