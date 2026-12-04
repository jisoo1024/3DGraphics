import DATA from './course.json' with {type:'json'};
import {Player,DT,S,G,sweep,spikeHits} from './physics.js';
// Hand transform uses the same JSON XYZ quaternion convention as Python.
import LUPIN from '../../assets/models/characters/lupin.json' with {type:'json'};
export {DATA,DT};
export function hand(monkey,target){const att=LUPIN.attachment_points.banana_hand,a=LUPIN.animation_states.Attack_Throw.keys[1].rotation[att.node],v=att.local_position;const [x,y,z]=a.map(v=>v/2),cx=Math.cos(x),cy=Math.cos(y),cz=Math.cos(z),sx=Math.sin(x),sy=Math.sin(y),sz=Math.sin(z),q=[sx*cy*cz-cx*sy*sz,cx*sy*cz+sx*cy*sz,cx*cy*sz-sx*sy*cz,cx*cy*cz+sx*sy*sz];const [qx,qy,qz,w]=q,tx=2*(qy*v[2]-qz*v[1]),ty=2*(qz*v[0]-qx*v[2]),tz=2*(qx*v[1]-qy*v[0]);const o=[v[0]+w*tx+qy*tz-qz*ty,v[1]+w*ty+qz*tx-qx*tz,v[2]+w*tz+qx*ty-qy*tx].map((v,i)=>v+LUPIN.joint_positions[att.node][i]);const heading=Math.atan2(target[0]-monkey.pos[0],target[2]-monkey.pos[2]),c=Math.cos(heading),s=Math.sin(heading);return [monkey.pos[0]+G.monkey_scale*(c*o[0]+s*o[2]),monkey.pos[1]+G.monkey_scale*(-.2+o[1]),monkey.pos[2]+G.monkey_scale*(-s*o[0]+c*o[2])];}
export const atGoal=(p,stage)=>stage.kind==='challenge'&&p.grounded&&!p.rope&&p.knockback_left<=1e-9&&(!stage.precision||Math.abs(p.pos[1]-stage.goal.lo[1])<1e-6)&&p.bounds()[0].every((v,i)=>v<=stage.goal.hi[i])&&p.bounds()[1].every((v,i)=>v>=stage.goal.lo[i]);
export const rewardFor=seconds=>Math.min(600,100+Math.floor(Math.max(0,240-Math.max(0,seconds))*2));
export class World{
 constructor(stage){stage={...stage,boxes:[...stage.boxes,...(stage.scenery_colliders||[])],scenery_colliders:[]};this.stage=stage;this.players=new Map();this.time=0;this.projectiles=[];this.monkey_clocks=stage.monkeys.map(m=>m.phase);this.monkey_targets=stage.monkeys.map(()=>null);this.warnings=stage.monkeys.map(()=>false);this.events=[];this.nextProjectile=0;}
 add(id){const p=new Player(this.stage);p.finished=false;this.players.set(id,p);return p;}
 step(inputs=new Map()){
  const old=new Map();this.events=[];
  for(const [id,p]of this.players){old.set(id,[...p.pos]);if(!p.finished){const resets=p.respawn_count;p.step(inputs.get(id)||{});   if(p.respawn_count!==resets)old.set(id,[...p.pos]);}}
  const before=this.time;this.time+=DT;
  for(let i=0;i<this.stage.monkeys.length;i++){
   const m=this.stage.monkeys[i];this.monkey_clocks[i]+=DT;this.monkey_targets[i]=null;
   this.warnings[i]=this.monkey_clocks[i]>=m.interval-G.warning_seconds;
   if(this.monkey_clocks[i]>=m.interval){
    this.monkey_clocks[i]%=m.interval;
    if(this.projectiles.length<G.projectile_limit){
     const n=Math.hypot(...m.direction),direction=m.direction.map(v=>v/n);
     const source=this.stage.precision?hand(m,m.pos.map((v,j)=>v+direction[j])):[...m.pos];
     this.projectiles.push({id:this.nextProjectile++,pos:source,velocity:direction.map(v=>v*m.speed),age:0,distance:0,radius:G.banana_radius});this.events.push('throw');
    }
   }
  }
  this.projectiles=this.projectiles.filter(b=>{const start=[...b.pos];b.age+=DT;for(let j=0;j<3;j++)b.pos[j]+=b.velocity[j]*DT;b.distance=(b.distance||0)+Math.hypot(...b.velocity)*DT;let terrain=2;const lo=start.map((v,i)=>Math.min(v,b.pos[i])-b.radius),hi=start.map((v,i)=>Math.max(v,b.pos[i])+b.radius);const grid=this.players.values().next().value?.grid;for(const box of grid?grid.query(lo,hi):this.stage.boxes){const t=sweep(start,b.pos,box.lo.map(v=>v-b.radius),box.hi.map(v=>v+b.radius));if(t!==null)terrain=Math.min(terrain,t);}let first=null,hit=terrain;
   for(const [id,p]of this.players){if(p.finished)continue;const half=[S.half_width,p.body_height/2,S.half_width],a=start.map((v,j)=>v-old.get(id)[j]-(j===1?half[1]:0)),end=b.pos.map((v,j)=>v-p.pos[j]-(j===1?half[1]:0)),t=sweep(a,end,half.map(v=>-v-b.radius*G.banana_hitbox_scale),half.map(v=>v+b.radius*G.banana_hitbox_scale));if(t!==null&&t<=hit){first=p;hit=t;}}
   if(first){first.damage(start.map((v,j)=>v+(b.pos[j]-v)*hit));return false;}return terrain>1&&b.age<G.projectile_lifetime&&b.distance<G.projectile_max_distance;
  });
  for(const [id,p]of this.players){
   if(!p.finished){
    const contacts=[];
    for(let i=0;i<this.stage.hazards.length;i++){
     const h=this.stage.hazards[i];const jumpingRise=p.jump_active&&!p.grounded&&p.velocity[1]>0&&spikeHits(h,old.get(id),p,before,this.time,true);if(!jumpingRise&&!spikeHits(h,old.get(id),p,before,this.time))continue;
     contacts.push(i);
     if(!p.spike_contacts.includes(i)){
      p.hitSpike(h,old.get(id),before,this.time);
     }
    }
    for(let i=0;i<(this.stage.spikes||[]).length;i++){
     const h=this.stage.spikes[i],index=i+this.stage.hazards.length,half=[S.half_width,p.body_height/2,S.half_width];
     const a=old.get(id).map((v,j)=>v+(j===1?half[1]:0)),b=p.pos.map((v,j)=>v+(j===1?half[1]:0));
     if(sweep(a,b,h.lo.map((v,j)=>v-half[j]),h.hi.map((v,j)=>v+half[j]))!==null){contacts.push(index);if(!p.spike_contacts.includes(index))p.damage(h.lo.map((v,j)=>(v+h.hi[j])/2),true);}
    }
    p.spike_contacts=contacts;
    const command=inputs.get(id)||{};if(atGoal(p,this.stage)&&(this.stage.goal.name==='Portal'?command.portal:command.interact))p.finished=true;
   }
   for(const e of p.events)this.events.push({id,event:e});p.events=[];
  }

 }
 snapshot(){return {time:this.time,nextProjectile:this.nextProjectile,projectiles:this.projectiles.map(b=>({...b,pos:[...b.pos],velocity:[...b.velocity]})),monkey_clocks:[...this.monkey_clocks],monkey_targets:[...this.monkey_targets],warnings:[...this.warnings],players:Object.fromEntries([...this.players].map(([id,p])=>[id,{...p.snapshot(),finished:p.finished}]))};}
 restore(s){this.time=s.time;this.nextProjectile=s.nextProjectile??0;this.projectiles=structuredClone(s.projectiles);this.monkey_clocks=[...s.monkey_clocks];this.monkey_targets=[...(s.monkey_targets||[])];this.warnings=[...s.warnings];for(const [id,p]of Object.entries(s.players)){if(!this.players.has(id))this.add(id);this.players.get(id).restore(p);}for(const id of this.players.keys())if(!s.players[id])this.players.delete(id);}
}
