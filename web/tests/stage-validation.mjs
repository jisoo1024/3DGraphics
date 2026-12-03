// Generate reproducible input tapes; Python replays the same inputs independently.
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
import {DATA,World} from '../shared/world.js';
import {DT,S,G,Player} from '../shared/physics.js';
import {Pilot} from './pilot.js';

const cases=[],reports=[];
function impulse(vertical,horizontal,hold=false){
 const floor={name:'floor',lo:[-100,-1,-100],hi:[100,0,100]},p=new Player({boxes:[floor],spawn:[0,0,0],ropes:[]});
 p.velocity=[horizontal,vertical,0];p.grounded=false;p.knockback_left=S.knockback_duration;
 let ticks=0,apex=0;
 do{p.step(hold?{move:[1,0]}:{});ticks++;apex=Math.max(apex,p.pos[1]);}while(!p.grounded&&ticks<240);
 return {height:apex,airtime:ticks*DT,range:p.pos[0],ticks};
}
function run(stageIndex,lane=0,wait=0,ropeOnly=false){
 const base=DATA.stages[stageIndex],entry=base.route[base.rope_route_start-1];
 const stage=ropeOnly?{...base,spawn:entry,route:[entry,...base.route.slice(base.rope_route_start)],rope_route_start:1,recoveries:[],rejoin_indices:[]}:{...base,route:base.routes[lane]};
 const w=new World(stage),p=w.add('p'),pilot=new Pilot(),inputs=[],frames=[],grabs=new Set();let throws=0,peak=0;
 function tick(input){
  inputs.push([...(input.move||[0,0]),Number(!!input.jump),input.climb||0,Number(!!input.grab)]);
  w.step(new Map([['p',input]]));throws+=w.events.filter(e=>e==='throw').length;peak=Math.max(peak,w.projectiles.length);
  if(p.rope)grabs.add(stage.ropes.indexOf(p.rope));
  if(inputs.length%30===0||p.finished)frames.push({tick:inputs.length,pos:[...p.pos],velocity:[...p.velocity],rope:stage.ropes.indexOf(p.rope),hits:p.hit_count,respawns:p.respawn_count,checkpoint:p.checkpoint_index,projectiles:w.projectiles.map(b=>({pos:[...b.pos],velocity:[...b.velocity]}))});
 }
 for(let i=0;i<Math.round(wait/DT);i++)tick({move:[0,0]});
 for(let i=0;i<12000&&!p.finished;i++)tick(pilot.controls(w,p));
 assert.ok(p.finished,`${stageIndex}/${lane}/${wait}: ${pilot.index}, ${p.pos}`);
 assert.equal(p.respawn_count,0);assert.equal(p.hit_count,stage.boosts.length);assert.equal(grabs.size,stage.ropes.length);
 if(!ropeOnly)assert.deepEqual(pilot.visited,Array.from({length:stage.route.length-2},(_,i)=>i+1));
 cases.push({stageIndex,lane,wait,ropeOnly,inputs,frames});
 const report={stage:stage.name,lane:stage.route_names[lane],wait,ropeOnly,ticks:inputs.length,seconds:w.time,hits:p.hit_count,respawns:p.respawn_count,ropes:[...grabs],throws,peak_projectiles:peak,visited:pilot.visited,finished:p.finished};
 reports.push(report);console.log(report);
}
for(let lane=0;lane<DATA.stages[0].routes.length;lane++)run(0,lane);
run(1);
for(const wait of [0,.6,1.3,2.1,3.4])run(0,0,wait,true);
mkdirSync('../docs/stage-validation',{recursive:true});
writeFileSync('../docs/stage-validation/inputs.json',JSON.stringify(cases));
writeFileSync('../docs/stage-validation/web-report.json',JSON.stringify({movement:DATA.movement,settings:G,course:DATA.course_tuning,
 observed_impulses:{legacy_impulse_under_current_gravity:impulse(12,7),after:impulse(S.spike_vertical_speed,S.spike_horizontal_speed)},
 normal_jump:{height:S.jump_height,apex:S.time_to_apex,airtime:S.time_to_apex*(1+1/Math.sqrt(S.fall_gravity_multiplier)),range:S.move_speed*S.time_to_apex*(1+1/Math.sqrt(S.fall_gravity_multiplier)),observed:impulse(S.jump_speed,S.move_speed,true)},
 spike_metrics:{height:S.spike_vertical_speed**2/(2*S.gravity),apex:S.spike_vertical_speed/S.gravity,
 airtime:S.spike_vertical_speed/S.gravity*(1+1/Math.sqrt(S.fall_gravity_multiplier)),
 released_range:S.spike_horizontal_speed*S.spike_vertical_speed/S.gravity*(1+1/Math.sqrt(S.fall_gravity_multiplier))},reports},null,2));
