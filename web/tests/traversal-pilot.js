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
  if(p.grounded)return {...out,move:moveTo(p,h.base)};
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
  return {...out,move:[1,0],jump:true};
 }
 if(p.grounded&&index>0&&p.pos[1]<ropes[index-1].top-.1){pilot.index=stage.rope_route_start;index=0;}
 if(index>=ropes.length)return {...out,move:[1,0]};
 const r=ropes[index],grab=distance(p,[r.x,0,r.z])<=G.rope_reach&&p.pos[1]>=r.bottom-.2&&p.pos[1]<=r.top+.2;
 return {...out,move:grab?[0,0]:moveTo(p,[r.x,0,r.z]),grab};
}
