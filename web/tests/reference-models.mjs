import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/reference-model-validation';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1440,height:800}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');
 await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 await page.evaluate(async()=>{
  const g=window.__forest;cancelAnimationFrame(g.raf);
  const T=await import('/node_modules/three/build/three.module.js'),{Actor}=await import('/src/assets.js'),{DATA}=await import('/shared/world.js');
  document.querySelectorAll('body > :not(canvas):not(script)').forEach(e=>e.style.display='none');
  const scene=new T.Scene();scene.background=new T.Color('#d9e3e7');
  scene.add(new T.HemisphereLight('#ffffff','#9caab9',2.4));
  const sun=new T.DirectionalLight('#fff3dc',3);sun.position.set(-3,5,7);scene.add(sun);
  const camera=new T.OrthographicCamera(-2.95,2.95,1.64,-1.64,.1,30);camera.position.set(0,.8,8);camera.lookAt(0,.8,0);
  const actors=[];
  for(const [x,look]of [[-1.9,{}],[0,{face:'gentle',hair:'brown',top:'scarf',bottom:'sand',shoes:'boots'}]]){
   const actor=new Actor(g.assets);actor.appearance({character:{appearance:look}});actor.pose('Idle',0,0);actor.group.position.x=x;scene.add(actor.group);actors.push(actor);
  }
  const monkey=new Actor(g.assets,'Lupin');monkey.holdBanana(DATA.settings.banana_scale*.75/DATA.settings.monkey_scale);monkey.pose('Idle',0,0);monkey.group.scale.setScalar(DATA.settings.monkey_scale);monkey.group.position.x=1.9;scene.add(monkey.group);actors.push(monkey);
  const ground=new T.Mesh(new T.PlaneGeometry(20,20),new T.MeshStandardMaterial({color:'#c4d0d5',roughness:1}));ground.rotation.x=-Math.PI/2;ground.position.y=-.005;scene.add(ground);
  const banner=document.createElement('div');banner.style='position:fixed;left:0;right:0;bottom:55px;display:flex;justify-content:space-around;font:600 21px sans-serif;color:#263f4a;pointer-events:none';banner.innerHTML='<span>Casual - Reference 2</span><span>Scarf & spear - Reference 3</span><span>Monkey - Reference 1</span>';document.body.append(banner);
  g.render.renderer.toneMappingExposure=1;
  window.modelQA={scene,camera,actors,render:()=>g.render.renderer.render(scene,camera)};modelQA.render();
 });
 await page.screenshot({path:out+'/front.png'});
 await page.evaluate(()=>{for(const a of modelQA.actors)a.group.rotation.y=-.45;modelQA.render();});
 await page.screenshot({path:out+'/three-quarter.png'});
 const report=await page.evaluate(()=>{
  const [casual,scarf,monkey]=modelQA.actors;
  for(const state of ['Idle','Walk','Jump','Fall','Land']){casual.pose(state,0,.12);scarf.pose(state,0,.12);}
  for(const state of ['Idle','Attack_Prepare','Attack_Throw','Attack_Recover'])monkey.pose(state,0,.1);
  return {casual:casual.appearanceSelection,scarf:scarf.appearanceSelection,scarfParts:scarf.outfit.map(o=>o.name),heldBananaParent:monkey.heldBanana.parent.name,monkeyParts:monkey.nodes.filter(n=>n.o.isMesh).map(n=>n.o.name)};
 });
 assert.equal(report.scarf.top,'scarf');assert.ok(report.scarfParts.some(n=>n.startsWith('SpearBlade')));assert.equal(report.heldBananaParent,'Lupin_Arm_L');assert.deepEqual(errors,[]);
 writeFileSync(out+'/report.json',JSON.stringify({...report,errors},null,2));console.log(report);
}finally{await browser.close();}

