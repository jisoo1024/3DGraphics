import {Player,S,DT} from '../shared/physics.js';
import {atGoal} from '../shared/world.js';
// Deterministic input-only pilot. Live position, velocity and immunity are never assigned.
export class PatiencePilot{
 constructor(planner){this.planner=planner;this.index=1;this.plan=[];this.wasAir=false;this.grabDown=false;this.wait=0;}
 controls(w,p){
  const out={move:[0,0],jump:false},stage=w.stage,target=stage.route[this.index];
  if(atGoal(p,stage))return {...out,interact:true};
  if(this.plan.length)return this.plan.shift();
  if(this.wasAir){if(!p.grounded)return out;this.wasAir=false;}
  if(!target)return out;
  const onTarget=p.grounded&&Math.abs(p.pos[1]-target[1])<.01&&p.supports().some(b=>[0,2].every(a=>target[a]>=b.lo[a]-1e-6&&target[a]<=b.hi[a]+1e-6));
  if(onTarget){this.index++;this.wait=0;return out;}
  // One rope in section 1; right and middle ropes in section 4.
  const r=stage.ropes[(stage.rope_landings||[]).find(([index])=>index===this.index)?.[1]];
  if(r){
   if(p.rope){if(p.pos[1]<r.top-.01)return {...out,climb:1};this.wasAir=true;return {...out,jump:true,move:[Math.sign(target[0]-p.pos[0]),0]};}
   if(Math.hypot(p.pos[0]-r.x,p.pos[2]-r.z)<=.85&&p.pos[1]>=r.bottom-.2&&p.pos[1]<=r.top+.2){if(!this.grabDown){this.grabDown=true;return {...out,grab:true};}this.grabDown=false;return out;}
   return {...out,move:[Math.sign(r.x-p.pos[0]),Math.sign(r.z-p.pos[2])],jump:p.grounded};
  }
  const gate=stage.boosts.find(g=>g.landing_index===this.index);
  if(gate){
   const h=stage.hazards[gate.spike_index],dx=target[0]-h.base[0],dz=target[2]-h.base[2],n=Math.hypot(dx,dz),unit=[dx/n,dz/n];
   if(p.grounded){
    const start=[h.base[0]-unit[0]*.72,h.base[2]-unit[1]*.72],delta=[start[0]-p.pos[0],start[1]-p.pos[2]];
    if(this.boostReady!==this.index){if(Math.hypot(...delta)>.06)return {...out,move:delta.map(v=>v*4/S.move_speed)};if(p.invulnerability_left>0)return out;this.boostReady=this.index;}
    const approach=Math.max(0,p.velocity[0]*unit[0]+p.velocity[2]*unit[1]),threshold=Math.max(h.size[0],h.size[2])/2+S.half_width+approach*DT+.5*S.ground_acceleration*DT**2+.015;
    return {...out,move:unit,jump:Math.hypot(p.pos[0]-h.base[0],p.pos[2]-h.base[2])<threshold};
   }
   return {...out,move:[(target[0]-p.pos[0])*2/S.move_speed,(target[2]-p.pos[2])*2/S.move_speed]};
  }
  if(!p.grounded)return out;
  // Wait for a safe trap window before takeoff. Crouching is tested on the corridor separately.
  const danger=stage.hazards.find(h=>!h.permanent&&Math.hypot(target[0]-h.base[0],target[2]-h.base[2])<.8);
  if(danger){const phase=(w.time+danger.phase)%danger.period;if(phase<danger.warning+danger.extending+danger.holding+danger.retracting+.1)return out;}
  const nextGate=stage.boosts.find(g=>g.takeoff_index===this.index);
  let landing=target;
  if(nextGate){const h=stage.hazards[nextGate.spike_index],d=h.launch_direction,n=Math.hypot(d[0],d[2]);landing=[h.base[0]-d[0]/n*.72,target[1],h.base[2]-d[2]/n*.72];}
  const plan=this.planner.planJump(w,p,landing);
  if(!plan)return out;
  this.plan=plan;this.wasAir=true;return this.plan.shift();
 }
}
