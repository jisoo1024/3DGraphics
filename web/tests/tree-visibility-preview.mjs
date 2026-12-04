import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync} from 'node:fs';
const out='../docs/course-trees';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1280,height:800}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 const result=await page.evaluate(async()=>{
  const {updateTreeVisibility}=await import('/src/tree-visibility.js'),g=window.__forest;
  cancelAnimationFrame(g.raf);g.create({nickname:'TreeView'});g.single();g.setWorld(0);g.ui.close();
  const r=g.world.stage.ropes[4];g.player.pos=[r.x,r.top-1,r.z];g.player.rope=r;g.camera.target=[r.x,r.top,r.z];g.camera.yaw=1;g.camera.pitch=.1;g.camera.distance=8;
  let best=null;
  for(const pitch of [-.3,.1,.5,.9])for(let i=0;i<24;i++){
   g.camera.yaw=i*Math.PI/12;g.camera.pitch=pitch;g.draw(0);
   const n=g.render.viewTrees.filter(t=>t.meshes[0].material.opacity===.2).length;
   if(!best||n>best.n)best={n,yaw:g.camera.yaw,pitch};
  }
  g.camera.yaw=best.yaw;g.camera.pitch=best.pitch;g.draw(0);
  const groups=g.render.viewTrees,eye=g.camera.camera.position.toArray(),target=[r.x,r.top,r.z];
  const faded=groups.filter(t=>t.meshes[0].material.opacity===.2).length;
  const solid=groups.filter(t=>t.meshes[0].material.opacity===1).length;
  window.__restoreTrees=()=>updateTreeVisibility(groups,eye,target);
  window.__opaqueTrees=()=>{for(const t of groups)for(const m of t.meshes){m.material.opacity=1;m.material.transparent=false;m.material.depthWrite=true;}};
  window.__renderTrees=()=>g.render.renderer.render(g.render.scene,g.camera.camera);
  return {groups:groups.length,faded,solid};
 });
 assert.equal(result.groups,48);assert.ok(result.faded>0);assert.ok(result.solid>0);
 await page.screenshot({path:out+'/camera-tree-transparent.png'});
 await page.evaluate(()=>{window.__opaqueTrees();window.__renderTrees();});await page.screenshot({path:out+'/camera-tree-opaque.png'});
 await page.evaluate(()=>{const g=window.__forest;g.setWorld(1);if(g.render.viewTrees.length)throw Error('stage two should remain unchanged');g.setWorld(0);g.setWorld(-1);});
 assert.deepEqual(errors,[]);console.log('Camera tree fade rendered and restored:',result);
}finally{await browser.close();}
