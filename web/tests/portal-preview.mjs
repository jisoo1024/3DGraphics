import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync} from 'node:fs';
const out='../docs/wardrobe-check';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:960,height:720}});
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 const bounds=await page.evaluate(async()=>{
  const T=await import('/node_modules/three/build/three.module.js'),g=window.__forest;cancelAnimationFrame(g.raf);
  document.querySelectorAll('body > :not(canvas):not(script)').forEach(e=>e.style.display='none');
  const s=new T.Scene();s.background=new T.Color('#0d1821');s.add(new T.HemisphereLight('#e8faff','#30442d',2.5));const light=new T.DirectionalLight('#fff0d1',3);light.position.set(-3,5,4);s.add(light);
  const model=g.render.portalLights[0].clone(true);model.position.set(0,0,0);s.add(model);const b=new T.Box3().setFromObject(model),c=new T.PerspectiveCamera(38,960/720,.1,30);c.position.set(2.8,2.1,5.2);c.lookAt(0,1.2,0);g.render.renderer.render(s,c);window.__portalView=(eye)=>{c.position.fromArray(eye);c.lookAt(0,1.3,0);g.render.renderer.render(s,c);};return b.getSize(new T.Vector3()).toArray();
 });
 assert.ok(bounds[2]>.95);assert.ok(bounds[1]>2.4);await page.screenshot({path:out+'/portal-volume.png'});
 await page.evaluate(()=>window.__portalView([0,1.7,6]));await page.screenshot({path:out+'/portal-front.png'});await page.evaluate(()=>window.__portalView([6,1.7,0]));await page.screenshot({path:out+'/portal-side.png'});console.log('Volumetric light portal: front, oblique and side views rendered; real depth verified.');
}finally{await browser.close();}
