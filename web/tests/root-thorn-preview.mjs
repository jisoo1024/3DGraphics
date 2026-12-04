import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/root-thorn';
mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:800}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');
 await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 const report=await page.evaluate(async()=>{
  const g=window.__forest;cancelAnimationFrame(g.raf);
  const box=g.assets.box.bind(g.assets),routeDots=[];
  g.assets.box=(size,color,pos)=>{if(color==='#ffe08a')routeDots.push(pos);return box(size,color,pos);};
  g.setWorld(1);g.assets.box=box;g.inFront=false;g.ui.screen=null;
  document.querySelectorAll('body > :not(canvas):not(script)').forEach(e=>e.style.display='none');
  const root=g.world.stage.hazards[0];
  g.player.pos=[...g.world.stage.route[2]];
  g.camera.target=[root.base[0],root.base[1]+.35,root.base[2]];
  g.camera.distance=4.2;g.camera.pitch=.5;g.camera.yaw=.45;
  const samples=[];
  for(const time of [0,.8,1.1,2.8,9,37]){
   g.world.time=time;g.draw(0);
   samples.push({time,roots:g.render.spikes.map(o=>({visible:o.visible,scale:o.scale.toArray()})),warnings:g.render.spikeWarnings.map(o=>o.visible)});
  }
  return {role:root.model_role,samples,dimensions:g.assets.meta('Root_Thorn').dimensions,routeDots};
 });
 assert.equal(report.role,'Root_Thorn');
 assert.deepEqual(report.routeDots,[]);
 for(const sample of report.samples){
  assert.ok(sample.roots.every(o=>o.visible));
  assert.deepEqual(sample.roots,report.samples[0].roots);
  assert.ok(sample.warnings.every(v=>v===false));
 }
 assert.deepEqual(errors,[]);
 await page.screenshot({path:out+'/in-game.png'});
 writeFileSync(out+'/browser-report.json',JSON.stringify(report,null,2));
 console.log('Root model loads; all roots retain full height and visibility at six cycle times.');
}finally{await browser.close();}
