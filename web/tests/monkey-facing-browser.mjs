import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync} from 'node:fs';
const out='../docs/monkey-facing';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:850}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:120000});
 const result=await page.evaluate(()=>{
  const g=window.__forest;cancelAnimationFrame(g.raf);g.create({nickname:'RopeFacing'});g.single();g.setWorld(1);g.ui.close();
  g.player.pos=[0,3,-.8];g.camera.reset(g.player.pos);g.camera.target=[-1.1,3.8,-.8];g.camera.yaw=.3;g.camera.pitch=.3;g.camera.distance=6.5;g.draw(0);g.ui.update();
  const before=g.render.monkeys.map(m=>m.group.rotation.y),expected=g.world.stage.monkeys.map(m=>Math.atan2(m.direction[0],m.direction[2]));
  g.player.pos=[20,0,15];g.draw(0);const after=g.render.monkeys.map(m=>m.group.rotation.y);
  g.player.pos=[0,3,-.8];g.draw(0);
  return {before,after,expected};
 });
 assert.deepEqual(result.before,result.expected);assert.deepEqual(result.after,result.before);
 await page.screenshot({path:out+'/stage2.png'});assert.deepEqual(errors,[]);console.log('All four monkeys face their ropes and keep facing when the player moves.');
}finally{await browser.close();}
