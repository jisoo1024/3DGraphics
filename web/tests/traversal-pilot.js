// Input-only controls for the authored rope and spike mechanics.
import {S,G,DT,verticalStep} from '../shared/physics.js';
const distance=(p,t)=>Math.hypot(p.pos[0]-t[0],p.pos[2]-t[2]);
const moveTo=(p,t,rate=5)=>[0,2].map(a=>(t[a]-p.pos[a])*rate/S.move_speed);
function air(p,target){
 let y=p.pos[1],v=p.velocity[1],time=0;
 do{const [dy,next]=verticalStep(v,DT);y+=dy;v=next;time+=DT;}while((v>0||y>target[1])&&time<2);
 return [0,2].map(a=>(target[a]-p.pos[a])/Math.max(.05,time)/S.move_speed);
}
export function specialControls(pilot,world,p){
 const stage=world.stage,out={move:[0,0],jump:false,climb:0,grab:false};
 if(pilot.respawns!==p.respawn_count){
  if(pilot.respawns!==undefined){pilot.plan=[];pilot.jumping=false;
   pilot.index=0;
  }
  pilot.respawns=p.respawn_count;
 }
 for(const gate of stage.boosts||[]){
  if(gate.landing_index>=stage.route.length||gate.spike_index>=stage.hazards.length)continue;
  const h=stage.hazards[gate.spike_index];
  if(Math.abs(p.velocity[1]-S.spike_vertical_speed)<1e-6&&distance(p,h.base)<1.1){pilot.index=gate.landing_index;pilot.plan=[];pilot.jumping=false;}
  if(pilot.index!==gate.landing_index)continue;
  const target=stage.route[gate.landing_index];
  if(p.grounded&&Math.abs(p.pos[1]-target[1])<.01){pilot.visited.push(pilot.index++);pilot.jumping=false;return null;}
  if(p.grounded){
   if(h.permanent){
    const direction=[0,2].map(a=>target[a]-h.base[a]),n=Math.hypot(...direction),unit=direction.map(v=>v/n);
    const start=h.base.map((v,a)=>v-(a===0?unit[0]:a===2?unit[1]:0)*.72);
    if(pilot.rootRun!==gate.spike_index){
     if(distance(p,start)>.025)return {...out,move:moveTo(p,start)};
     if(p.invulnerability_left>0)return out;
     pilot.rootRun=gate.spike_index;
    }
    return {...out,move:unit,jump:distance(p,h.base)<.59};
   }
   const phase=(world.time+h.phase)%h.period;
   const ready=distance(p,h.base)<.08&&phase>=h.warning-.04&&phase<h.warning&&p.invulnerability_left<=0;
   if(ready){pilot.boostTakeoff=gate.spike_index;return {...out,jump:true,move:moveTo(p,target)};}
   return {...out,move:moveTo(p,h.base)};
  }
  if(pilot.boostTakeoff===gate.spike_index&&p.jump_active)return {...out,move:moveTo(p,target)};
  return {...out,move:air(p,target)};
 }
 if(stage.rope_route_start<0||pilot.index<stage.rope_route_start)return null;
 pilot.plan=[];pilot.jumping=false;
 let index=pilot.index-stage.rope_route_start;
 const ropes=stage.ropes;
 if(index<ropes.length&&p.rope===ropes[index]&&p.pos[1]>=p.rope.top-.015){pilot.visited.push(pilot.index++);index++;}
 const target=index<ropes.length?[ropes[index].x,ropes[index].top,ropes[index].z]:stage.route.at(-1);
 if(p.rope){
  const current=ropes.indexOf(p.rope);
  const safe=[current,Math.min(current+1,ropes.length-1)].every(i=>{
   if(!stage.monkeys[i])return true;
   const clock=world.monkey_clocks[i];return clock>=1.25&&clock<stage.monkeys[i].interval-1.0;
  });
  if(!safe){const y=p.rope.top-1.1;return {...out,climb:p.pos[1]>y+.025?-1:p.pos[1]<y-.025?1:0};}
  if(p.pos[1]<p.rope.top-.015)return {...out,climb:1};
  const delta=[target[0]-p.pos[0],target[2]-p.pos[2]],length=Math.hypot(...delta);return {...out,move:delta.map(v=>v/Math.max(length,1e-9)),jump:true};
 }
 if(p.grounded&&index>0&&p.pos[1]<ropes[index-1].top-.1){pilot.index=stage.rope_route_start;index=0;}
 if(index>=ropes.length)return {...out,move:moveTo(p,stage.route.at(-1))};
 const r=ropes[index],grab=distance(p,[r.x,0,r.z])<=G.rope_reach&&p.pos[1]>=r.bottom-.2&&p.pos[1]<=r.top+.2;
 if(index===0&&p.grounded&&grab&&stage.monkeys.length&&!(world.monkey_clocks[0]>=1.25&&world.monkey_clocks[0]<stage.monkeys[0].interval-1))return out;
 return {...out,move:grab?[0,0]:moveTo(p,[r.x,0,r.z]),grab};
}
