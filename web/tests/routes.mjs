import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/course-routes-validation';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:800}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1',{waitUntil:'domcontentloaded',timeout:90000});
 await page.waitForFunction(()=>window.__forest?.render?.actors.get('self'),null,{timeout:90000});
 await page.locator('[name=nickname]').fill('RouteHero');
 await page.getByRole('button',{name:'캐릭터 생성',exact:true}).click();
 await page.waitForFunction(()=>window.__forest.ui.screen===null);
 await page.evaluate(()=>cancelAnimationFrame(window.__forest.raf));
 const report=[];
 for(let index=0;index<2;index++)for(let lane=0;lane<4;lane++){
  const direction=await page.evaluate(async({index,lane})=>{
   const {Pilot}=await import('/tests/pilot.js'),g=window.__forest;
   g.setWorld(index);g.routePilot=new Pilot();g.ui.screen=null;
   const stage=g.world.stage;
   g.world.stage={...stage,route:stage.routes[lane],recoveries:[],rejoin_indices:[]};
   g.player.stage=g.world.stage;return stage.route_names[lane];
  },{index,lane});
  for(const waypoint of [2,6,7]){
   const state=await page.evaluate(waypoint=>{
    const g=window.__forest,w=g.world,p=g.player,target=w.stage.route[waypoint];let reached=false;
    for(let i=0;i<120*60;i++){
     w.step(new Map([['self',g.routePilot.controls(w,p)]]));
     if(p.grounded&&Math.abs(p.pos[1]-target[1])<1e-5&&Math.hypot(p.pos[0]-target[0],p.pos[2]-target[2])<1.3){reached=true;break;}
    }
    const next=w.stage.route[waypoint===2?3:waypoint+1],dx=next[0]-target[0],dz=next[2]-target[2];
    g.elapsed=w.time;g.camera.reset(p.pos);g.camera.yaw=Math.atan2(-dx,-dz);g.camera.update(p.pos,1);g.draw(0);g.ui.update();
    return {waypoint,reached,position:[...p.pos],time:w.time,respawns:p.respawn_count};
   },waypoint);
   assert.equal(state.reached,true,JSON.stringify(state));assert.equal(state.respawns,0);
   const shot=waypoint===2?'fork':waypoint===6?'gap':'gap-crossed';
   const buffer=await page.screenshot({path:`${out}/web-stage${index+1}-${direction}-${shot}.png`});
   if(lane===0)writeFileSync(`${out}/web-stage${index+1}-${shot}.png`,buffer);
  }
  report.push(await page.evaluate(()=>{
   const g=window.__forest,w=g.world,p=g.player;
   for(let i=0;i<120*90&&!p.finished;i++)w.step(new Map([['self',g.routePilot.controls(w,p)]]));
   g.elapsed=w.time;g.camera.reset(p.pos);g.camera.update(p.pos,1);g.draw(0);g.ui.update();
   return {stage:w.stage.name,finished:p.finished,time:w.time,hits:p.hit_count,respawns:p.respawn_count,
           routes:w.stage.routes.length,gaps:w.stage.gaps.map(g=>g.clear_span)};
  }));
  report.at(-1).direction=direction;
  assert.equal(report.at(-1).finished,true);assert.equal(report.at(-1).respawns,0);
  const buffer=await page.screenshot({path:`${out}/web-stage${index+1}-${direction}-goal.png`});
  if(lane===0)writeFileSync(`${out}/web-stage${index+1}-goal.png`,buffer);
 }
 assert.deepEqual(errors,[]);writeFileSync(`${out}/web-report.json`,JSON.stringify(report,null,2));
 console.log('PASS four directions: both stages, four forks/bridges/goals, input-only steps, zero resets and no page errors',report);
}finally{await browser.close();}
