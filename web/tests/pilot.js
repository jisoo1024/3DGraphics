import {PatiencePilot} from './patience-pilot.js';
import {atGoal} from '../shared/world.js';
import {specialControls} from './traversal-pilot.js';
// Input-only counterpart of Python CoursePilot. Never changes simulation state.
import {S,Player,DT} from '../shared/physics.js';
import {spikeState} from '../shared/physics.js';
const norm=v=>Math.hypot(...v),xz=v=>[v[0],v[2]],sub=(a,b)=>a.map((v,i)=>v-b[i]);
export class Pilot{
 constructor(){this.world=null;this.index=0;this.jumping=false;this.release=false;this.visited=[];}
 support(world,p){return p.supports().sort((a,b)=>norm(sub(xz(a.lo.map((v,i)=>(v+a.hi[i])/2)),xz(p.pos)))-norm(sub(xz(b.lo.map((v,i)=>(v+b.hi[i])/2)),xz(p.pos))))[0];}
 air(p,target){const disc=Math.max(0,p.velocity[1]**2+2*S.gravity*(p.pos[1]-target[1])),remaining=Math.max(.04,(p.velocity[1]+Math.sqrt(disc))/S.gravity),delta=sub(xz(target),xz(p.pos));return delta.map(v=>v*(norm(delta)<.07?6:1/Math.max(.07,remaining-.035))/S.move_speed);}
 controls(world,p){if(world.stage.sections?.length){if(this.patienceWorld!==world){this.patienceWorld=world;this.patience=new PatiencePilot(this);}return this.patience.controls(world,p);}if(atGoal(p,world.stage))return {move:[0,0],portal:world.stage.goal.name==='Portal',interact:world.stage.goal.name!=='Portal'};if(this.world!==world){this.world=world;this.index=0;this.jumping=false;this.visited=[];this.plan=[];this.respawns=undefined;}const special=specialControls(this,world,p);if(special)return special;const route=world.stage.route,out={move:[0,0],jump:false};if(this.plan?.length){const input=this.plan.shift();if(input.jump)this.jumping=true;return input;}if(this.jumping){if(p.grounded){this.jumping=false;const support=this.support(world,p),target=route[this.index],onTarget=support&&Math.abs(support.hi[1]-target[1])<.05&&[0,2].every(a=>target[a]>=support.lo[a]-.01&&target[a]<=support.hi[a]+.01);if(onTarget){this.visited.push(this.index);this.index++;}else this.index=Math.max(1,route.findIndex(t=>t[1]>p.pos[1]+.15));}else return {...out,move:this.air(p,route[this.index])};}
  if(p.grounded){const support=this.support(world,p);const i=world.stage.recoveries.findIndex(r=>r.name===support?.name);if(i>=0)this.index=world.stage.rejoin_indices[i];}
  if(this.index>=route.length)return {...out,move:sub(xz(world.stage.goal.lo.map((v,i)=>(v+world.stage.goal.hi[i])/2)),xz(p.pos)).map(v=>v*5/S.move_speed)};
  if(this.index===0){let approach=xz(route[0]);if(p.grounded&&route[0][1]===0&&p.pos[2]<.8)approach=p.pos[0]>.85?[1.1,1.2]:[1.1,p.pos[2]];const delta=sub(approach,xz(p.pos));if(norm(delta)<.035&&p.grounded)this.index=1;else return {...out,move:delta.map(v=>v*5/S.move_speed)};}
  let target=route[this.index];
  const gate=world.stage.boosts?.find(g=>g.takeoff_index===this.index&&world.stage.hazards[g.spike_index].permanent);
  if(gate){const h=world.stage.hazards[gate.spike_index],landing=route[gate.landing_index],d=[landing[0]-h.base[0],landing[2]-h.base[2]],n=Math.hypot(...d);target=target.map((v,a)=>a===1?v:h.base[a]-(a===0?d[0]:d[1])/n*.72);}
  if(!p.grounded){this.jumping=true;return {...out,move:[0,0]};}
  if(p.knockback_left>1e-9)return out;
  const box=this.support(world,p);if(!box)return out;
  if(box.name==='Forest floor'&&this.index>1){this.index=0;return out;}
  const plan=this.planJump(world,p,target);
  if(!plan)return out;
  this.plan=plan;const input=this.plan.shift();if(input.jump)this.jumping=true;return input;
 }
 planJump(world,p,target){
  const direction=sub(xz(target),xz(p.pos)),length=norm(direction),unit=direction.map(v=>v/Math.max(.001,length));
  const q=new Player(p.stage),snapshot=p.snapshot();let best=null,bestScore=Infinity;
  // Search actual ground run-up and airborne input, never assign live state.
  for(const speed of [.25,.4,.55,.7,.85,1])for(let run=0;run<=44;run+=2){
   q.restore(snapshot);const desired=unit.map(v=>v*speed),error=[0,0],commands=[];
   const next=(jump=false)=>{for(let a=0;a<2;a++)error[a]+=desired[a];let move=[0,0],score=Infinity;for(let x=-1;x<=1;x++)for(let z=-1;z<=1;z++){const n=Math.max(1,Math.hypot(x,z)),d=Math.hypot(error[0]-x/n,error[1]-z/n);if(d<score){score=d;move=[x,z];}}const n=Math.max(1,norm(move));for(let a=0;a<2;a++)error[a]-=move[a]/n;const input={move,jump};commands.push(input);q.step(input);};let valid=true;
   for(let j=0;j<run;j++){next();if(!q.grounded){valid=false;break;}}
   if(!valid)continue;
   next(true);let ticks=1;
   while(!q.grounded&&ticks<150&&q.pos[1]>target[1]-1.5){next();ticks++;}
   if(!q.grounded||Math.abs(q.pos[1]-target[1])>.01||!q.supports().some(b=>[0,2].every(a=>target[a]>=b.lo[a]&&target[a]<=b.hi[a])))continue;
   const landingError=norm(sub(xz(q.pos),xz(target)));if(landingError>.48)continue;
   const flight=(run+ticks)*DT;
   if(world.stage.hazards.some(h=>!h.permanent&&norm(sub(xz(h.base),xz(target)))<.8&&[-.08,0,.25].some(dt=>spikeState(h,world.time+flight+dt)[0]!=='safe')))continue;
   const score=landingError+run*.001;if(score>=bestScore)continue;
   bestScore=score;best=commands;
  }
  return best;
 }
}
