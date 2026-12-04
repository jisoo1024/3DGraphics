import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const out=fileURLToPath(new URL('../../docs/course-trees',import.meta.url));mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 const report=await page.evaluate(async()=>{
  const T=await import('/node_modules/three/build/three.module.js');
  const g=window.__forest;cancelAnimationFrame(g.raf);g.setWorld(0);g.inFront=false;g.ui.screen=null;g.render.debugGroup.visible=false;
  document.querySelectorAll('body > :not(canvas):not(script)').forEach(e=>e.style.display='none');
  window.__treeShot=(eye,target)=>{const c=new T.PerspectiveCamera(48,1280/900,.05,200);c.position.fromArray(eye);c.lookAt(...target);g.render.renderer.render(g.render.scene,c);};
  const stage=g.world.stage;
  return {trees:stage.interior_trees.length,logs:stage.fallen_logs.length,ropes:stage.ropes.length,
   anchors:stage.ropes.map((r,i)=>({rope:[r.x,r.anchor_height,r.z],log:stage.fallen_logs[i].pos})),
   fallenLoaded:g.assets.cache.has('Fallen_Log')};
 });
 assert.equal(report.trees,26);assert.equal(report.ropes,6);assert.equal(report.logs,6);assert.equal(report.fallenLoaded,true);
 for(const a of report.anchors)assert.ok(Math.abs(a.log[1]-.4-a.rope[1])<1e-6);
 for(const [name,eye,target] of [
  ['jump-around-tree',[-15,9,7],[-5.8,3.5,-4.4]],
  ['rope-forest',[17,19,1],[2,13,-15.1]],
  ['rope-attachment',[9,18,-9],[3,17,-15.1]],
  ['course-overview',[30,35,29],[0,7,-5]],
  ['forward-jumps',[12,15,-2],[0,8,-9]]]){
  await page.evaluate(({eye,target})=>window.__treeShot(eye,target),{eye,target});
  await page.screenshot({path:out+`/${name}.png`});
 }
 for(const [name,ropeMode] of [['playing-jumps',false],['playing-ropes',true]]){
  await page.evaluate(ropeMode=>{
   const g=window.__forest,stage=g.world.stage;
   if(ropeMode){const r=stage.ropes[2];g.player.pos=[r.x,r.top-.6,r.z];g.player.rope=r;}
   else {g.player.pos=[...stage.route[9]];g.player.rope=null;}
   g.camera.reset(g.player.pos);g.camera.distance=6;g.camera.pitch=.45;g.camera.yaw=ropeMode?.8:-.7;g.draw(0);
  },ropeMode);
  await page.screenshot({path:out+`/${name}.png`});
 }
 await page.evaluate(()=>{const g=window.__forest;g.camera.rotate(0,-180);g.draw(0);});
 await page.screenshot({path:out+'/look-up.png'});
 assert.ok(await page.evaluate(()=>window.__forest.camera.pitch<0));
 assert.deepEqual(errors,[]);writeFileSync(out+'/report.json',JSON.stringify(report,null,2));
 console.log('Rendered interior trees, six rope transfers, fallen log anchors and the entire course.');
}finally{await browser.close();}
