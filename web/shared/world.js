import DATA from './course.json' with {type:'json'};
import {Player,DT,S,sweep,spikeHits} from './physics.js';
// Hand transform uses the same JSON XYZ quaternion convention as Python.
import LUPIN from '../../assets/models/characters/lupin.json' with {type:'json'};
import BANANA from '../../assets/models/obstacles/banana.json' with {type:'json'};
export {DATA,DT};
export function hand(monkey,target){const att=LUPIN.attachment_points.banana_hand,a=LUPIN.animation_states.Attack_Throw.keys[1].rotation[att.node],v=att.local_position;const [x,y,z]=a.map(v=>v/2),cx=Math.cos(x),cy=Math.cos(y),cz=Math.cos(z),sx=Math.sin(x),sy=Math.sin(y),sz=Math.sin(z),q=[sx*cy*cz-cx*sy*sz,cx*sy*cz+sx*cy*sz,cx*cy*sz-sx*sy*cz,cx*cy*cz+sx*sy*sz];const [qx,qy,qz,w]=q,tx=2*(qy*v[2]-qz*v[1]),ty=2*(qz*v[0]-qx*v[2]),tz=2*(qx*v[1]-qy*v[0]);const o=[v[0]+w*tx+qy*tz-qz*ty,v[1]+w*ty+qz*tx-qx*tz,v[2]+w*tz+qx*ty-qy*tx].map((v,i)=>v+LUPIN.joint_positions[att.node][i]);const heading=Math.atan2(target[0]-monkey.pos[0],target[2]-monkey.pos[2]),c=Math.cos(heading),s=Math.sin(heading);return [monkey.pos[0]+c*o[0]+s*o[2],monkey.pos[1]-.2+o[1],monkey.pos[2]-s*o[0]+c*o[2]];}
export const atGoal=(p,stage)=>stage.kind==='challenge'&&p.grounded&&p.bounds()[0].every((v,i)=>v<=stage.goal.hi[i])&&p.bounds()[1].every((v,i)=>v>=stage.goal.lo[i]);
export const rewardFor=seconds=>Math.min(600,100+Math.floor(Math.max(0,240-Math.max(0,seconds))*2));
export class World{
 constructor(stage){this.stage=stage;this.players=new Map();this.time=0;this.projectiles=[];this.monkey_clocks=stage.monkeys.map(m=>m.phase);this.monkey_targets=stage.monkeys.map(()=>null);this.warnings=stage.monkeys.map(()=>false);this.events=[];this.nextProjectile=0;}
 add(id){const p=new Player(this.stage);p.finished=false;this.players.set(id,p);return p;}
 step(inputs=new Map()){
  const old=new Map();this.events=[];
  for(const [id,p]of this.players){old.set(id,[...p.pos]);if(!p.finished){const resets=p.respawn_count;p.step(inputs.get(id)||{});if(p.respawn_count!==resets)old.set(id,[...p.pos]);}}
  const before=this.time;this.time+=DT;
  for(let i=0;i<this.stage.monkeys.length;i++){const m=this.stage.monkeys[i];this.monkey_clocks[i]+=DT;const candidates=[...this.players].filter(([,p])=>!p.finished&&Math.hypot(...p.pos.map((v,j)=>v+(j===1?p.body_height/2:0)-m.pos[j]))<=m.range).sort((a,b)=>Math.hypot(...a[1].pos.map((v,j)=>v-m.pos[j]))-Math.hypot(...b[1].pos.map((v,j)=>v-m.pos[j])));this.monkey_targets[i]=candidates[0]?.[0]||null;this.warnings[i]=candidates.length>0&&this.monkey_clocks[i]>=m.interval-.65;
   if(this.monkey_clocks[i]>=m.interval){this.monkey_clocks[i]%=m.interval;if(candidates.length&&this.projectiles.length<24){const p=candidates[0][1],source=hand(m,p.pos),delta=p.pos.map((v,j)=>v+(j===1?p.body_height/2:0)-source[j]),flight=Math.max(.3,Math.hypot(delta[0],delta[2])/m.speed),velocity=delta.map((v,j)=>v/flight+(j===1?.5*7*flight:0));this.projectiles.push({id:this.nextProjectile++,pos:source,velocity,age:0,radius:BANANA.collider_radius});this.events.push('throw');}}}
  this.projectiles=this.projectiles.filter(b=>{const start=[...b.pos];b.age+=DT;for(let j=0;j<3;j++)b.pos[j]+=b.velocity[j]*DT+(j===1?-.5*7*DT*DT:0);b.velocity[1]-=7*DT;let terrain=2;const lo=start.map((v,i)=>Math.min(v,b.pos[i])-b.radius),hi=start.map((v,i)=>Math.max(v,b.pos[i])+b.radius);const grid=this.players.values().next().value?.grid;for(const box of grid?grid.query(lo,hi):this.stage.boxes){const t=sweep(start,b.pos,box.lo.map(v=>v-b.radius),box.hi.map(v=>v+b.radius));if(t!==null)terrain=Math.min(terrain,t);}let first=null,hit=terrain;
   for(const [id,p]of this.players){if(p.finished)continue;const half=[S.half_width,p.body_height/2,S.half_width],a=start.map((v,j)=>v-old.get(id)[j]-(j===1?half[1]:0)),end=b.pos.map((v,j)=>v-p.pos[j]-(j===1?half[1]:0)),t=sweep(a,end,half.map(v=>-v-b.radius),half.map(v=>v+b.radius));if(t!==null&&t<=hit){first=p;hit=t;}}
   if(first){first.damage(start.map((v,j)=>v+(b.pos[j]-v)*hit));return false;}return terrain>1&&b.age<5;
  });
  for(const [id,p]of this.players){if(!p.finished){for(const h of this.stage.hazards)if(spikeHits(h,old.get(id),p,before,this.time)){p.damage(h.base,true);break;}if(atGoal(p,this.stage))p.finished=true;}for(const e of p.events)this.events.push({id,event:e});p.events=[];}
 }
 snapshot(){return {time:this.time,projectiles:this.projectiles.map(b=>({...b,pos:[...b.pos],velocity:[...b.velocity]})),monkey_clocks:[...this.monkey_clocks],monkey_targets:[...this.monkey_targets],warnings:[...this.warnings],players:Object.fromEntries([...this.players].map(([id,p])=>[id,{...p.snapshot(),finished:p.finished}]))};}
 restore(s){this.time=s.time;this.projectiles=structuredClone(s.projectiles);this.monkey_clocks=[...s.monkey_clocks];this.monkey_targets=[...(s.monkey_targets||[])];this.warnings=[...s.warnings];for(const [id,p]of Object.entries(s.players)){if(!this.players.has(id))this.add(id);this.players.get(id).restore(p);}for(const id of this.players.keys())if(!s.players[id])this.players.delete(id);}
}
