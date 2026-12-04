import {initHealth,resetHealth,takeDamage,updateHealth} from './health.js';
// Direct port of platformer/controller.py. Feet origin, Y up, metres, 120 Hz.
import DATA from './course.json' with {type:'json'};
const movement=DATA.movement;
export const G=DATA.settings;
export const S={...movement,gravity:2*movement.jump_height/movement.time_to_apex**2,jump_speed:2*movement.jump_height/movement.time_to_apex}, DT=S.fixed_dt, EPS=1e-9;
export function verticalStep(velocity,dt){
 const rise=Math.min(dt,Math.max(0,velocity/S.gravity));
 let dy=velocity*rise-.5*S.gravity*rise**2;
 velocity-=S.gravity*rise;
 const remaining=dt-rise;
 if(remaining>0){velocity=Math.max(-S.max_fall_speed,velocity);const gravity=S.gravity*S.fall_gravity_multiplier,accelerating=Math.min(remaining,Math.max(0,(velocity+S.max_fall_speed)/gravity));dy+=velocity*accelerating-.5*gravity*accelerating**2;velocity-=gravity*accelerating;dy+=velocity*(remaining-accelerating);}
 return [dy,velocity];
}
export const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export function sweep(a,b,lo,hi){let enter=0,leave=1;for(let i=0;i<3;i++){const d=b[i]-a[i];if(Math.abs(d)<1e-12){if(a[i]<lo[i]||a[i]>hi[i])return null;}else{const x=(lo[i]-a[i])/d,y=(hi[i]-a[i])/d;enter=Math.max(enter,Math.min(x,y));leave=Math.min(leave,Math.max(x,y));if(enter>leave)return null;}}return enter;}
export const overlaps=(lo,hi,b,axes=[0,1,2])=>axes.every(a=>hi[a]>b.lo[a]+EPS&&lo[a]<b.hi[a]-EPS);
// Fixed XZ grid; swept bounds select candidates, including very large displacements.
export class Grid{
 constructor(boxes){this.cells=new Map();for(const b of boxes)for(let x=Math.floor(b.lo[0]/4);x<=Math.floor(b.hi[0]/4);x++)for(let z=Math.floor(b.lo[2]/4);z<=Math.floor(b.hi[2]/4);z++){const k=x+','+z;if(!this.cells.has(k))this.cells.set(k,[]);this.cells.get(k).push(b);}}
 query(lo,hi){const out=new Set();for(let x=Math.floor(lo[0]/4);x<=Math.floor(hi[0]/4);x++)for(let z=Math.floor(lo[2]/4);z<=Math.floor(hi[2]/4);z++)for(const b of this.cells.get(x+','+z)||[])out.add(b);return out;}
}
export class Player{
 constructor(stage){this.stage=stage;this.boxes=stage.boxes;this.grid=new Grid(this.boxes);this.spawn=[...stage.spawn];this.pos=[...this.spawn];this.velocity=[0,0,0];this.body_height=S.height;this.grounded=false;this.jump_active=false;this.jumpDown=false;this.jumpPending=false;this.dropPending=false;this.crouch_held=false;this.drop_platform=null;this.rope=null;this.released_rope=null;this.climb_input=0;this.knockback_left=0;this.invulnerability_left=0;this.hit_count=0;this.respawn_count=0;this.events=[];this.heading=0;this.move_direction=[0,0];this.spike_contacts=[];this.rope_regrab_left=0;this.checkpoint_index=-1;this.grounded=this.supports().length>0;initHealth(this);}
 bounds(){return [this.pos.map((v,i)=>v+(i===1?0:-S.half_width)),this.pos.map((v,i)=>v+(i===1?this.body_height:S.half_width))];}
 get crouching(){return this.body_height<S.height-EPS;}
 get state(){return this.rope?'rope':this.knockback_left>EPS?'stunned':this.crouching?'crouching':this.grounded?'grounded':'airborne';}
 supports(){const [lo,hi]=this.bounds();return [...this.grid.query(lo,hi)].filter(b=>b!==this.drop_platform&&Math.abs(lo[1]-b.hi[1])<=EPS&&overlaps(lo,hi,b,[0,2]));}
 canStand(){const [lo,hi]=this.bounds();hi[1]=this.pos[1]+S.height;return ![...this.grid.query(lo,hi)].some(b=>!b.drop_through&&overlaps(lo,hi,b));}
 jump(held){if(held&&!this.jumpDown&&this.knockback_left<=EPS&&(this.grounded||this.rope)){this.jumpPending=true;this.dropPending=this.crouch_held&&!this.rope;}this.jumpDown=!!held;}
 respawn(){resetHealth(this);this.jump_active=false;this.pos=[...this.spawn];this.velocity=[0,0,0];this.grounded=false;this.jumpPending=this.dropPending=false;this.rope=this.drop_platform=this.released_rope=null;this.knockback_left=this.invulnerability_left=0;this.body_height=S.height;this.crouch_held=false;this.spike_contacts=[];this.rope_regrab_left=0;this.respawn_count++;this.events.push('respawn');}
 damage(origin,spike=false){if(this.invulnerability_left>EPS)return false;takeDamage(this);this.jump_active=false;let x=this.pos[0]-origin[0],z=this.pos[2]-origin[2];if(Math.hypot(x,z)<=EPS){x=-this.velocity[0];z=-this.velocity[2];}if(Math.hypot(x,z)<=EPS){x=-this.move_direction[0];z=-this.move_direction[1];}if(Math.hypot(x,z)<=EPS)z=1;const n=Math.hypot(x,z),speed=spike?S.spike_horizontal_speed:S.knockback_speed;this.velocity[0]=x/n*speed;this.velocity[2]=z/n*speed;this.velocity[1]=spike?S.spike_vertical_speed:S.knockback_vertical_speed;this.grounded=false;this.hit_count++;this.invulnerability_left=S.hit_invulnerability;this.knockback_left=S.knockback_duration;if(this.rope){this.released_rope=this.rope;this.rope_regrab_left=G.rope_regrab_delay;}this.rope=null;this.jumpPending=this.dropPending=false;this.events.push('hit');return true;}
 hitSpike(h,before,t0,t1){
  const boost=(h.axis??1)===1&&this.jump_active&&!this.grounded&&this.velocity[1]>EPS&&spikeHits(h,before,this,t0,t1,true);
  const travel=[this.velocity[0],this.velocity[2]],length=Math.hypot(...travel);
  const vertical=this.velocity[1],grounded=this.grounded;
  if(!this.damage(h.base,boost||h.contact_boost))return false;
  if(!boost&&!h.contact_boost&&(h.axis??1)===1){this.velocity[1]=vertical;this.grounded=grounded;}
  if(h.contact_boost){const n=Math.hypot(h.launch_direction[0],h.launch_direction[2]);this.velocity[0]=h.launch_direction[0]/n*h.boost_horizontal;this.velocity[2]=h.launch_direction[2]/n*h.boost_horizontal;this.velocity[1]=h.boost_vertical;return true;}
  if(boost){this.velocity[0]=length>EPS?travel[0]/length*S.spike_horizontal_speed:0;this.velocity[2]=length>EPS?travel[1]/length*S.spike_horizontal_speed:0;}
  return true;
 }
 moveAxis(axis,distance){if(!distance)return false;const [lo,hi]=this.bounds(),other=[0,1,2].filter(a=>a!==axis);let allowed=distance,hit=false;const qlo=[...lo],qhi=[...hi];qlo[axis]+=Math.min(0,distance);qhi[axis]+=Math.max(0,distance);
  for(const b of this.grid.query(qlo,qhi)){if(b===this.drop_platform)continue;if(b.drop_through&&(axis!==1||distance>=0||lo[1]<b.hi[1]-EPS))continue;if(!overlaps(lo,hi,b,other))continue;
   if(distance>0&&hi[axis]<=b.lo[axis]+EPS){const gap=Math.max(0,b.lo[axis]-hi[axis]);if(gap<=allowed){allowed=gap;hit=true;}}
   else if(distance<0&&lo[axis]>=b.hi[axis]-EPS){const gap=Math.min(0,b.hi[axis]-lo[axis]);if(gap>=allowed){allowed=gap;hit=true;}}
  }this.pos[axis]+=allowed;if(hit)this.velocity[axis]=0;return hit;
 }
 grab(){if(this.rope_regrab_left>EPS||this.rope||this.knockback_left>EPS||this.drop_platform||!this.canStand())return false;for(const r of this.stage.ropes){if(r===this.released_rope)continue;if(Math.hypot(this.pos[0]-r.x,this.pos[2]-r.z)>G.rope_reach||this.pos[1]<r.bottom-.2||this.pos[1]>r.top+.2)continue;const old=[...this.pos];this.moveAxis(0,r.x-this.pos[0]);this.moveAxis(2,r.z-this.pos[2]);if(Math.hypot(this.pos[0]-r.x,this.pos[2]-r.z)>.01||!this.canStand()){this.pos=old;return false;}this.rope=r;this.released_rope=null;this.velocity=[0,0,0];this.body_height=S.height;this.grounded=false;this.jumpPending=this.dropPending=false;return true;}return false;}
 step(input={},dt=DT){updateHealth(this,dt);this.move_direction=[...(input.move||[0,0])];this.rope_regrab_left=Math.max(0,this.rope_regrab_left-dt);this.crouch_held=!!input.crouch;this.climb_input=clamp(input.climb||0,-1,1);if(input.grab)this.grab();this.jump(!!input.jump);this._step(input.move||[0,0],dt);this.invulnerability_left=Math.max(0,this.invulnerability_left-dt);if(this.pos[1]<S.fall_reset_y||[0,2].some(a=>this.pos[a]<this.boxes[0].lo[a]-4||this.pos[a]>this.boxes[0].hi[a]+4))this.respawn();if(Math.hypot(this.velocity[0],this.velocity[2])>.1)this.heading=Math.atan2(this.velocity[0],this.velocity[2]);}
 _step(move,dt){let ropeJump=false;if(this.rope){if(this.jumpPending){this.rope_regrab_left=G.rope_regrab_delay;this.released_rope=this.rope;this.rope=null;this.velocity[1]=S.jump_speed;this.jumpPending=this.dropPending=false;ropeJump=true;this.jump_active=true;this.events.push('jump');}else{this.moveAxis(1,clamp(this.pos[1]+this.climb_input*G.rope_speed*dt,this.rope.bottom,this.rope.top)-this.pos[1]);this.velocity=[0,0,0];this.grounded=false;return;}}
  const was=this.grounded;this.grounded=this.velocity[1]<=0&&this.supports().length>0;
  let crouch=this.drop_platform||(this.dropPending&&this.jumpPending&&this.grounded)||(this.crouch_held&&(this.grounded||this.crouching));if(this.crouching&&!this.canStand())crouch=true;let height=crouch?S.crouch_height:S.height;if(height>this.body_height&&!this.canStand())height=this.body_height;this.body_height+=clamp(height-this.body_height,-(S.height-S.crouch_height)*dt/S.stance_duration,(S.height-S.crouch_height)*dt/S.stance_duration);
  const knocked=this.knockback_left>EPS;if(knocked)this.knockback_left=Math.max(0,this.knockback_left-dt);else{const length=Math.hypot(...move),n=Math.max(1,length),active=length>EPS;const rate=this.grounded?(active?S.ground_acceleration:S.ground_deceleration):(active?S.air_acceleration:S.air_deceleration);const dx=move[0]/n*S.move_speed-this.velocity[0],dz=move[1]/n*S.move_speed-this.velocity[2],d=Math.hypot(dx,dz),f=d?Math.min(1,rate*dt/d):0;this.velocity[0]+=dx*f;this.velocity[2]+=dz*f;}
  if(this.jumpPending&&this.grounded&&!knocked){if(this.dropPending){const sup=this.supports();if(sup.length===1&&sup[0].drop_through&&!this.drop_platform){this.drop_platform=sup[0];this.velocity[1]=0;this.grounded=false;this.events.push('drop');}}else if(this.canStand()){this.body_height=S.height;this.velocity[1]=S.jump_speed;this.grounded=false;this.jump_active=true;this.events.push('jump');}}
  this.jumpPending=this.dropPending=false;this.moveAxis(0,this.velocity[0]*dt);this.moveAxis(2,this.velocity[2]*dt);const [dy,vy]=verticalStep(this.velocity[1],dt);this.velocity[1]=vy;this.grounded=this.moveAxis(1,dy)&&dy<0;if(this.grounded){this.released_rope=null;this.jump_active=false;}
  if(this.drop_platform){const [lo,hi]=this.bounds();if(hi[1]<this.drop_platform.lo[1]-EPS||this.grounded||!overlaps(lo,hi,this.drop_platform,[0,2]))this.drop_platform=null;}
  if(this.grounded&&!was&&!ropeJump)this.events.push('land');
 }
 snapshot(){return Object.fromEntries(['max_hp','hp','regen_elapsed','damage_rng','last_damage','damage_age','damage_pos','pos','spawn','move_direction','spike_contacts','rope_regrab_left','checkpoint_index','velocity','body_height','grounded','jump_active','jumpDown','jumpPending','dropPending','crouch_held','climb_input','knockback_left','invulnerability_left','hit_count','respawn_count','heading'].map(k=>[k,Array.isArray(this[k])?[...this[k]]:this[k]]).concat([['released_rope',this.stage.ropes.indexOf(this.released_rope)],['rope',this.stage.ropes.indexOf(this.rope)],['drop_platform',this.boxes.indexOf(this.drop_platform)]]));}
 restore(s){for(const [k,v]of Object.entries(s))if(k!=='rope'&&k!=='released_rope'&&k!=='drop_platform')this[k]=Array.isArray(v)?[...v]:v;this.rope=this.stage.ropes[s.rope]||null;this.released_rope=this.stage.ropes[s.released_rope]||null;this.drop_platform=this.boxes[s.drop_platform]||null;this.events=[];}
}
export function spikeState(h,time){if(h.permanent)return ['extended',1];let t=(time+h.phase)%h.period;if(t<h.warning)return ['warning',0];t-=h.warning;if(t<h.extending)return ['extending',t/h.extending];t-=h.extending;if(t<h.holding)return ['extended',1];t-=h.holding;if(t<h.retracting)return ['retracting',1-t/h.retracting];return ['safe',0];}
// Rising timing checks use the full spike reach so a well-timed jump can clear its visible tip.
export function spikeBounds(h,time){const axis=h.axis??1,ex=spikeState(h,time)[1];return [h.base.map((v,j)=>j===axis?v:v-h.size[j]/2),h.base.map((v,j)=>j===axis?v+h.size[j]*ex:v+h.size[j]/2)];}
export function spikeHits(h,before,p,t0,t1,risingOnly=false){
 const cuts=[t0,t1],offsets=[0,h.warning,h.warning+h.extending,h.warning+h.extending+h.holding,h.warning+h.extending+h.holding+h.retracting];
 for(let c=Math.floor((t0+h.phase)/h.period);c<=Math.floor((t1+h.phase)/h.period);c++)for(const off of offsets){const t=c*h.period+off-h.phase;if(t>t0&&t<t1)cuts.push(t);}cuts.sort((a,b)=>a-b);
 const half=[S.half_width,p.body_height/2,S.half_width];
 for(let i=1;i<cuts.length;i++){
  const a=cuts[i-1],b=cuts[i];if(risingOnly&&!h.permanent&&spikeState(h,(a+b)/2)[0]!=='extending')continue;
  if(Math.max(spikeState(h,a)[1],spikeState(h,b)[1],spikeState(h,(a+b)/2)[1])<=EPS)continue;
  const [lo0,hi0]=spikeBounds(h,a),[lo1,hi1]=spikeBounds(h,b),axis=h.axis??1;
  if(risingOnly)hi0[axis]=hi1[axis]=h.base[axis]+h.size[axis];
  const point=t=>before.map((v,j)=>v+(p.pos[j]-v)*(t-t0)/Math.max(t1-t0,1e-12)+(j===1?half[1]:0));
  const p0=point(a),p1=point(b);let enter=0,leave=1;
  for(let j=0;j<3;j++)for(const [v0,v1]of [[p0[j]-lo0[j]+half[j],p1[j]-lo1[j]+half[j]],[hi0[j]+half[j]-p0[j],hi1[j]+half[j]-p1[j]]]){const d=v1-v0;if(Math.abs(d)<1e-12){if(v0<0)leave=-1;}else if(d>0)enter=Math.max(enter,-v0/d);else leave=Math.min(leave,-v0/d);}
  if(enter<=leave)return true;
 }return false;
}
