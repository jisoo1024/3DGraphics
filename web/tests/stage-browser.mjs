import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/stage-validation';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1440,height:900}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1',{waitUntil:'domcontentloaded',timeout:90000});
 await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 await page.locator('[data-do=new-character]').last().click();await page.locator('[name=nickname]').fill('RopeHero');await page.locator('.creation-submit').click();await page.locator('[data-do=start-selected]').click();await page.getByRole('button',{name:'싱글플레이 시작'}).click();
 await page.waitForFunction(()=>window.__forest.ui.screen===null);
 await page.evaluate(()=>cancelAnimationFrame(window.__forest.raf));
 const report=[];
 for(const stage of [0,1]){
  report.push(await page.evaluate(async stage=>{
   const g=window.__forest,{Pilot}=await import('/tests/pilot.js');g.setWorld(stage);g.stagePilot=new Pilot();g.ui.screen=null;
   let tick=0;
   while(tick++<6000){g.world.step(new Map([['self',g.stagePilot.controls(g.world,g.player)]]));
    if(stage===0?g.player.rope===g.world.stage.ropes[1]:g.player.hit_count===1&&g.player.grounded)break;
   }
   g.elapsed=g.world.time;g.camera.reset(g.player.pos);g.camera.distance=(await import('/shared/physics.js')).G.camera_distance;g.camera.pitch=.35;g.camera.yaw=stage===0?-.25:.5;g.debug=false;g.draw(0);g.ui.update();
   return {stage:stage+1,position:[...g.player.pos],rope:g.world.stage.ropes.indexOf(g.player.rope),hits:g.player.hit_count,projectiles:g.world.projectiles.length};
  },stage));
  await page.screenshot({path:`${out}/stage${stage+1}.png`});
  await page.evaluate(()=>{const g=window.__forest;g.debug=true;g.draw(0);});
  await page.screenshot({path:`${out}/stage${stage+1}-collision.png`});
  if(stage===0){
   await page.evaluate(()=>{const g=window.__forest;g.debug=false;let n=0;while(!g.world.projectiles.length&&n++<600)g.world.step(new Map([['self',g.stagePilot.controls(g.world,g.player)]]));const b=g.world.projectiles[0];g.camera.target=[...b.pos];g.camera.distance=2.6;g.camera.yaw=.3;g.camera.pitch=.1;g.draw(0);});
   await page.screenshot({path:`${out}/banana.png`});
  }
  const result=await page.evaluate(()=>{const g=window.__forest;for(let i=0;i<12000&&!g.player.finished;i++)g.world.step(new Map([['self',g.stagePilot.controls(g.world,g.player)]]));return {finished:g.player.finished,hits:g.player.hit_count,respawns:g.player.respawn_count};});
  assert.ok(result.finished);assert.equal(result.hits,stage===0?0:3);assert.equal(result.respawns,0);report.at(-1).final=result;
 }
 assert.deepEqual(errors,[]);writeFileSync(`${out}/browser-report.json`,JSON.stringify(report,null,2));console.log(report);
}finally{await browser.close();}
