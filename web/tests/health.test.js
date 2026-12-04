import test from 'node:test';
import assert from 'node:assert/strict';
import {Player,DT} from '../shared/physics.js';
import {World,DATA} from '../shared/world.js';
import {updateHealth} from '../shared/health.js';
const stage={boxes:[{name:'floor',lo:[-100,-1,-100],hi:[100,0,100]}],spawn:[0,0,0],ropes:[],hazards:[],spikes:[],monkeys:[],kind:'town'};
test('accepted hits subtract random integers 1 to 5, with immunity rejecting rerolls',()=>{
 const p=new Player(stage),amounts=[];
 for(let i=0;i<12;i++){
  p.invulnerability_left=0;const before=p.hp;assert.equal(p.damage([0,0,-1]),true);
  assert.ok(Number.isInteger(p.last_damage)&&p.last_damage>=1&&p.last_damage<=5);
  assert.equal(p.hp,before-p.last_damage);amounts.push(p.last_damage);
  const state=p.damage_rng,hp=p.hp;assert.equal(p.damage([0,0,-1]),false);assert.equal(p.damage_rng,state);assert.equal(p.hp,hp);
 }
 assert.deepEqual(amounts,[1,3,5,3,3,4,4,2,5,1,5,5]);
});
test('HP recovers exactly one every five seconds and caps at maximum',()=>{
 const p=new Player(stage);p.hp=90;
 for(let i=0;i<599;i++)p.step();assert.equal(p.hp,90);
 p.step();assert.equal(p.hp,91);
 for(let i=0;i<600;i++)p.step();assert.equal(p.hp,92);
 updateHealth(p,1000);assert.equal(p.hp,100);
 p.hp=1;p.invulnerability_left=0;p.damage([0,0,-1]);assert.equal(p.hp,0);
 updateHealth(p,4.999);assert.equal(p.hp,0);updateHealth(p,.001);assert.equal(p.hp,1);
});
test('banana and spike collisions both reduce HP and expose floating-number state',()=>{
 const w=new World(stage),p=w.add('p');
 w.projectiles.push({id:0,pos:[0,.7,-1],velocity:[0,0,180],age:0,distance:0,radius:.1});w.step();
 assert.equal(p.hp,100-p.last_damage);assert.equal(p.damage_age,0);assert.ok(p.damage_pos[1]>p.pos[1]+p.body_height);
 const root={base:[0,0,0],size:[.4,.4,.4],permanent:true,phase:0,period:4,warning:.8,extending:.2,holding:.5,retracting:.2};
 const v=new World({...stage,hazards:[root]}),q=v.add('p');v.step();assert.equal(q.hp,100-q.last_damage);assert.equal(q.hit_count,1);
});
test('snapshots preserve HP, regeneration, damage number and future damage rolls',()=>{
 const w=new World(stage),p=w.add('p');p.damage([0,0,-1]);for(let i=0;i<50;i++)w.step();
 const copy=new World(stage);copy.restore(w.snapshot());
 for(let i=0;i<700;i++){w.step();copy.step();}
 p.damage([0,0,-1]);copy.players.get('p').damage([0,0,-1]);assert.deepEqual(copy.snapshot(),w.snapshot());
 p.respawn();assert.equal(p.hp,100);assert.equal(p.damage_age,1);
});
test('stage two support and grove trees start at ground and leave platform corridors open',()=>{
 const s=DATA.stages[1];assert.equal(s.interior_trees.length,18);
 assert.ok(s.interior_trees.every(t=>t.pos[1]===s.boxes[0].hi[1]));
 for(const t of s.interior_trees.filter(t=>t.zone==='grove'))for(const b of s.boxes.slice(1)){
  assert.ok(t.pos[0]<b.lo[0]-1.5||t.pos[0]>b.hi[0]+1.5||t.pos[2]<b.lo[2]-1.5||t.pos[2]>b.hi[2]+1.5);
 }
});
