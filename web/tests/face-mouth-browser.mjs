import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/face-mouth';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1440,height:900}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:120000});
 const report=await page.evaluate(async()=>{
  const g=window.__forest;cancelAnimationFrame(g.raf);
  const T=await import('/node_modules/three/build/three.module.js'),{Actor}=await import('/src/assets.js'),{items}=await import('/shared/profile.js');
  document.querySelectorAll('body > :not(canvas):not(script)').forEach(el=>el.style.display='none');
  const scene=new T.Scene();scene.background=new T.Color('#dfebdf');scene.add(new T.HemisphereLight('#ffffff','#7c856e',2));
  const sun=new T.DirectionalLight('#fff3df',2);sun.position.set(-2,4,6);scene.add(sun);
  const camera=new T.OrthographicCamera(-1.85,1.85,1.156,-1.156,.1,20);camera.position.set(0,.75,6);camera.lookAt(0,.75,0);
  const eyes=Object.values(items).filter(item=>item.slot==='eyes'&&item.model),report=[];
  for(const [i,item] of eyes.entries()){
   const actor=new Actor(g.assets,'PlayerBase'),profile={character:{appearance:{}},equipped:{eyes:item.id}};
   actor.appearance(profile);actor.pose('Idle',0,0);
   const mouth=actor.model.getObjectByName('Mouth');
   if(!mouth||mouth.parent.name!=='FaceSocket')throw Error('Missing mouth: '+item.id);
   if(actor.outfit.filter(mesh=>mesh.name==='Mouth').length!==1)throw Error('Duplicate mouth');
   for(const state of ['Idle','Walk','Jump','Fall','Land']){actor.pose(state,0,.13);if(mouth.parent.name!=='FaceSocket')throw Error('Detached mouth');}
   actor.pose('Idle',0,0);
   actor.model.traverse(o=>{if(o.isMesh){let n=o,head=false;while(n){if(n.name==='HeadJoint')head=true;n=n.parent;}o.visible=head;}});
   actor.group.position.set((i%3-1)*1.2,-Math.floor(i/3)*.9,0);scene.add(actor.group);
   report.push({id:item.id,mouth:mouth.name,parent:mouth.parent.name,triangles:mouth.geometry.index.count/3});
  }
  const test=new Actor(g.assets,'PlayerBase');
  test.appearance({character:{appearance:{}},equipped:{eyes:eyes[0].id}});test.appearance({character:{appearance:{}},equipped:{eyes:eyes[1].id}});
  if(test.outfit.filter(m=>m.name==='Mouth').length!==1)throw Error('Switching duplicated mouth');
  test.appearance({character:{appearance:{face:'gentle'}},equipped:{}});if(test.model.getObjectByName('Mouth'))throw Error('Default face has duplicate mouth');
  g.render.renderer.render(scene,camera);return report;
 });
 assert.equal(report.length,6);assert.deepEqual(errors,[]);
 await page.screenshot({path:out+'/all-six-styles.png'});
 writeFileSync(out+'/report.json',JSON.stringify(report,null,2));console.log('All six eye styles have one mouth; pose binding, style switching and default-face restoration passed.');
}finally{await browser.close();}
