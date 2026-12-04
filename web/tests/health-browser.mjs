import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/health-forest';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:850}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:120000});
 const report=await page.evaluate(()=>{
  const g=window.__forest;cancelAnimationFrame(g.raf);g.create({nickname:'DamageDemo'});g.single();g.setWorld(1);g.ui.close();
  const p=g.player,position=g.world.stage.route.find(v=>v[1]>10);p.pos=[...position];p.velocity=[0,0,0];p.grounded=true;
  for(let i=0;i<3;i++){p.invulnerability_left=0;p.damage(p.pos.map((v,a)=>v+(a===2?-1:0)));}
  p.damage_age=.12;p.invulnerability_left=1.35;
  g.camera.reset(p.pos);g.camera.yaw=.6;g.camera.pitch=.35;g.camera.distance=5.8;g.draw(0);g.ui.update();
  const numbers=[...document.querySelectorAll('.damage-number')];
  return {hp:p.hp,damage:p.last_damage,number:numbers.find(e=>e.style.display!=='none')?.textContent,trees:g.world.stage.interior_trees.length,grounded:g.world.stage.interior_trees.every(t=>t.pos[1]===0),health:document.querySelector('#health').textContent,drawCalls:g.render.renderer.info.render.calls};
 });
 assert.equal(report.hp,91);assert.equal(report.damage,5);assert.equal(report.number,'5');assert.ok(report.health.includes('91 / 100'));assert.equal(report.trees,18);assert.ok(report.grounded);
 await page.screenshot({path:out+'/damage.png'});
 await page.evaluate(()=>{const g=window.__forest,p=g.player;p.damage_age=1;g.draw(0);if(document.querySelector('.damage-number').style.display!=='none')throw Error('damage number did not expire');const floor=g.world.stage.boxes[0];p.pos=[-2,0,4];p.knockback_left=p.invulnerability_left=0;p.velocity=[0,0,0];p.grounded=true;g.camera.reset(p.pos);g.camera.distance=14;g.camera.pitch=.35;g.camera.yaw=2.7;g.draw(0);});
 await page.screenshot({path:out+'/grounded-forest.png'});
 await page.evaluate(()=>{const g=window.__forest;g.setWorld(0);g.setWorld(-1);if(document.querySelectorAll('.damage-number').length)throw Error('damage label leaked between stages');});
 assert.deepEqual(errors,[]);writeFileSync(out+'/report.json',JSON.stringify(report,null,2));console.log(report);
}finally{await browser.close();}
