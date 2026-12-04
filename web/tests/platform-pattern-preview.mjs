// Visual QA of the actual landing cap, original log body, and live course.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const out=fileURLToPath(new URL('../../docs/platform-patterns',import.meta.url));mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1100,height:800}}),errors=[],failed=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('response',r=>{if(r.status()>=400&&r.url().includes('wood-ivy'))failed.push(r.url());});
 await page.goto('http://127.0.0.1:5173/?test=1');
 await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 const report=await page.evaluate(async()=>{
  const T=await import('/node_modules/three/build/three.module.js');
  const g=window.__forest;cancelAnimationFrame(g.raf);
  document.querySelectorAll('body > :not(canvas):not(script)').forEach(e=>e.style.display='none');
  const scene=new T.Scene();scene.background=new T.Color('#263d36');
  scene.add(new T.HemisphereLight('#fff0d3','#526246',2.3));
  const sun=new T.DirectionalLight('#fff2d9',3);sun.position.set(-3,6,4);scene.add(sun);
  const log=g.assets.model('Platform'),bounds=new T.Box3().setFromObject(log),size=bounds.getSize(new T.Vector3());
  const fit=new T.Vector3(2.5/size.x,.38/size.y,2.5/size.z);
  log.scale.copy(fit);log.position.copy(bounds.min).multiply(fit).negate().add(new T.Vector3(-1.25,-.42,-1.25));scene.add(log);
  const cap=g.assets.platformPatterns.cap([2.5,.04,2.5],[0,-.02,0]);scene.add(cap);
  const camera=new T.PerspectiveCamera(40,1100/800,.01,50);camera.position.set(3.2,3.8,4.2);camera.lookAt(0,-.1,0);
  g.render.renderer.render(scene,camera);
  window.__platformPreview={scene,camera};
  return {topLoaded:g.assets.platformPatterns.top.image.width,barkLoaded:g.assets.platformPatterns.bark.image.width,
   barkMaterials:g.assets.cache.get('Platform').model.children.flatMap(o=>o.children||[]).length};
 });
 assert.equal(report.topLoaded,1024);assert.equal(report.barkLoaded,1024);
 await page.screenshot({path:out+'/platform-closeup.png'});
 await page.evaluate(()=>{
  const g=window.__forest;g.setWorld(1);g.inFront=false;g.ui.screen=null;
  const p=g.world.stage.route[2];g.player.pos=[...p];
  g.camera.target=[p[0],p[1],p[2]];g.camera.distance=5.2;g.camera.pitch=.72;g.camera.yaw=.4;g.draw(0);
 });
 await page.screenshot({path:out+'/in-game.png'});
 const ground=await page.evaluate(()=>{
  const p=window.__forest.assets.platformPatterns,mesh=p.ground([52,1,52],[0,-.5,0]);
  return {name:mesh.name,triangles:mesh.geometry.index.count/3,topTexture:mesh.material[2].map.image.src};
 });
 assert.equal(ground.name,'continuous-ground-block');assert.equal(ground.triangles,12);
 assert.ok(ground.topTexture.includes('wood-ivy-ground.png'));
 for(const [name,yaw,pitch] of [['bridge-high',.4,.85],['bridge-low',.4,.2],['bridge-reverse',2.4,.4]]){
  await page.evaluate(async({yaw,pitch})=>{
   const T=await import('/node_modules/three/build/three.module.js');
   const g=window.__forest;g.setWorld(0);
   const box=g.world.stage.boxes.find(b=>b.name.startsWith('Broken bridge'));
   const target=new T.Vector3((box.lo[0]+box.hi[0])/2,box.hi[1],(box.lo[2]+box.hi[2])/2);
   const camera=new T.PerspectiveCamera(40,1100/800,.05,200);
   camera.position.copy(target).add(new T.Vector3(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),Math.cos(yaw)*Math.cos(pitch)).multiplyScalar(3));camera.lookAt(target);
   g.render.renderer.render(g.render.scene,camera);
  },{yaw,pitch});
  await page.screenshot({path:out+`/${name}.png`});
 }
 // Exercise the real browser key handlers, including a held Shift at arrival.
 await page.evaluate(()=>{
  const g=window.__forest;g.setWorld(-1);g.inFront=false;g.ui.screen=null;
  g.input.clear();g.player.pos=[0,0,-3.5];
 });
 await page.keyboard.press('e');
 assert.equal(await page.evaluate(()=>window.__forest.index),-1);
 await page.keyboard.press('Shift');
 assert.equal(await page.evaluate(()=>window.__forest.index),0);
 await page.evaluate(()=>window.__forest.input.clear());
 await page.keyboard.down('Shift');
 await page.evaluate(()=>{
  const g=window.__forest;g.world.step(new Map([['self',g.input.sample()]]));
  const goal=g.world.stage.goal;g.player.pos=[(goal.lo[0]+goal.hi[0])/2,goal.lo[1],(goal.lo[2]+goal.hi[2])/2];
  g.player.velocity=[0,0,0];g.player.grounded=true;
  g.world.step(new Map([['self',g.input.sample()]]));
 });
 assert.equal(await page.evaluate(()=>window.__forest.player.finished),false);
 await page.keyboard.up('Shift');await page.keyboard.press('e');
 await page.evaluate(()=>{const g=window.__forest;g.world.step(new Map([['self',g.input.sample()]]));});
 assert.equal(await page.evaluate(()=>window.__forest.player.finished),false);
 await page.keyboard.press('Shift');
 await page.evaluate(()=>window.__forest.tick());
 assert.equal(await page.evaluate(()=>window.__forest.index),1);
 await page.evaluate(()=>{
  const g=window.__forest,goal=g.world.stage.goal;g.input.clear();
  g.player.pos=[(goal.lo[0]+goal.hi[0])/2,goal.lo[1],(goal.lo[2]+goal.hi[2])/2];g.player.velocity=[0,0,0];g.player.grounded=true;
 });
 await page.keyboard.press('Shift');
 await page.evaluate(()=>{const g=window.__forest;g.world.step(new Map([['self',g.input.sample()]]));});
 assert.equal(await page.evaluate(()=>window.__forest.player.finished),false);
 assert.equal(await page.evaluate(()=>window.__forest.interaction().key),'E');
 await page.keyboard.press('e');
 await page.evaluate(()=>{const g=window.__forest;g.world.step(new Map([['self',g.input.sample()]]));});
 assert.equal(await page.evaluate(()=>window.__forest.player.finished),true);
 assert.deepEqual(errors,[]);assert.deepEqual(failed,[]);
 console.log('Pixel wood/ivy rendered; real keyboard verified SHIFT portals, no activation from held SHIFT, and E-only final flowers.');
}finally{await browser.close();}
