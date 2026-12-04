import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const out=fileURLToPath(new URL('../../docs/wardrobe-check/',import.meta.url));mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1280,height:850}}),errors=[],failed=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400&&!r.url().includes('/assets/audio/'))failed.push({url:r.url(),status:r.status()});});
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 await page.evaluate(()=>{const g=window.__forest;g.create({nickname:'옷장검증'});g.single();g.save({...g.profile,meso:10000});});
 async function visit(id,screen){
  await page.evaluate(id=>{const g=window.__forest;g.ui.close();g.input.clear();const f=g.world.stage.kind==='town'?({salon:[-10.5,0,7.2],clinic:[10.5,0,7.2],shop:[-5,0,4]})[id]:null;g.player.pos=f;g.player.velocity=[0,0,0];g.player.grounded=true;},id);
  await page.keyboard.press('KeyE');await page.waitForFunction(screen=>window.__forest.ui.screen===screen,screen);
 }
 const card=id=>page.locator(`[data-item-id="${id}"]`);
 async function buy(id){await card(id).locator('[data-do=buy]').click();await page.waitForFunction(id=>window.__forest.profile.owned.includes(id),id);}
 async function select(id){await card(id).locator('[data-do=style]').click();await page.waitForFunction(id=>Object.values(window.__forest.profile.equipped).includes(id),id);}
 await visit('salon','salon');assert.equal(await page.locator('[data-slot=eyes]').count(),0);
 await buy('style_golden_spikes');await buy('style_raven_bob');
 const hairBalance=await page.evaluate(()=>window.__forest.profile.meso);await select('style_golden_spikes');await select('style_raven_bob');assert.equal(await page.evaluate(()=>window.__forest.profile.meso),hairBalance);
 await page.screenshot({path:out+'salon.png'});
 await visit('clinic','clinic');assert.equal(await page.locator('[data-slot=hair]').count(),0);
 await buy('style_violet_soft');await select('style_violet_soft');await page.screenshot({path:out+'clinic.png'});
 await visit('shop','shop');assert.equal(await page.locator('[data-slot=hair],[data-slot=eyes]').count(),0);
 for(const id of ['style_rabbit_hood','style_mint_beanie','style_sailor_mint'])await buy(id);
 await page.screenshot({path:out+'shop.png'});await page.getByRole('button',{name:'닫기',exact:true}).click();
 await page.keyboard.press('KeyI');await page.waitForFunction(()=>window.__forest.ui.screen==='inventory');
 const bag=id=>page.locator(`.bag-popup [data-item="${id}"]`),gear=id=>page.locator(`.gear-popup [data-item="${id}"]`);
 assert.equal(await page.locator('[data-slot=hair],[data-slot=eyes]').count(),0);
 await bag('style_rabbit_hood').hover();await page.waitForFunction(()=>!document.querySelector('.item-tooltip').hidden);
 assert.match(await page.locator('.item-tooltip').innerText(),/모자/);
 await bag('style_rabbit_hood').dblclick();await page.waitForFunction(()=>window.__forest.profile.equipped.hat==='style_rabbit_hood');
 assert.equal(await bag('style_rabbit_hood').count(),0);assert.equal(await gear('style_rabbit_hood').count(),1);
 await bag('style_sailor_mint').dragTo(page.locator('.gear-popup .item-cell[data-slot=hat]'));
 assert.equal(await page.evaluate(()=>window.__forest.profile.equipped.outfit),undefined);
 await bag('style_sailor_mint').dragTo(page.locator('.gear-popup .item-cell[data-slot=outfit]'));
 await page.waitForFunction(()=>window.__forest.profile.equipped.outfit==='style_sailor_mint');
 await bag('style_mint_beanie').dragTo(page.locator('.gear-popup .item-cell[data-slot=hat]'));
 await page.waitForFunction(()=>window.__forest.profile.equipped.hat==='style_mint_beanie');assert.equal(await bag('style_rabbit_hood').count(),1);
 await gear('style_mint_beanie').dragTo(page.locator('.bag-popup .item-cell:not([data-item])').last());
 await page.waitForFunction(()=>!window.__forest.profile.equipped.hat);
 await bag('style_rabbit_hood').dblclick();await gear('style_rabbit_hood').dblclick();
 await page.waitForFunction(()=>!window.__forest.profile.equipped.hat);await bag('style_rabbit_hood').dblclick();
 await page.screenshot({path:out+'equipment-popups.png'});
 for(const [width,height] of [[640,480],[390,844]]){
  await page.setViewportSize({width,height});
  assert.equal(await page.evaluate(()=>[...document.querySelectorAll('.item-popup')].every(el=>{const r=el.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight;})),true);
  await page.screenshot({path:out+`popups-${width}.png`});
 }
 await page.setViewportSize({width:1280,height:850});await page.keyboard.press('KeyI');await page.waitForFunction(()=>window.__forest.ui.screen===null);
 await page.evaluate(()=>{const g=window.__forest,r=g.world.stage.ropes[0];g.player.pos=[r.x,r.bottom,r.z];g.player.velocity=[0,0,0];});
 await page.keyboard.press('KeyE');assert.equal(await page.evaluate(()=>window.__forest.player.rope),null);
 await page.keyboard.press('ShiftLeft');await page.waitForFunction(()=>!!window.__forest.player.rope);
 await page.evaluate(()=>{const g=window.__forest;g.setWorld(1);const goal=g.world.stage.goal;g.player.pos=[(goal.lo[0]+goal.hi[0])/2,goal.lo[1],(goal.lo[2]+goal.hi[2])/2];g.player.velocity=[0,0,0];g.player.grounded=true;});
 await page.keyboard.press('ShiftLeft');assert.equal(await page.evaluate(()=>window.__forest.player.finished),false);
 await page.keyboard.press('KeyE');await page.waitForFunction(()=>window.__forest.ui.screen==='results');await page.evaluate(()=>window.__forest.single());
 const appearance=await page.evaluate(()=>{
  const g=window.__forest;g.draw(0);const actor=g.render.actors.get('self');
  return {equipped:g.profile.equipped,owned:g.profile.owned,meso:g.profile.meso,
   referenceRoots:actor.referenceRoots.map(o=>o.name),clothingMeshes:actor.outfit.length};
 });
 assert.ok(appearance.referenceRoots.includes('Hair'));assert.ok(appearance.referenceRoots.includes('Eyes'));assert.ok(appearance.referenceRoots.includes('OutfitTorso'));assert.ok(appearance.referenceRoots.includes('RabbitHood'));
 await page.evaluate(()=>{const g=window.__forest;g.player.pos=[0,0,6.5];g.camera.reset(g.player.pos);g.camera.distance=3;g.camera.pitch=.2;g.camera.yaw=0;g.draw(0);});
 await page.screenshot({path:out+'equipped-character.png'});
 const remote=await page.evaluate(async()=>{
  const {Actor}=await import('/src/assets.js'),g=window.__forest,actor=new Actor(g.assets);
  actor.appearance({character:g.profile.character,equipped:g.profile.equipped});
  const roots=actor.referenceRoots.map(o=>o.name);actor.dispose();return roots;
 });
 assert.ok(remote.includes('Eyes')&&remote.includes('OutfitTorso')&&remote.includes('RabbitHood'));
 await page.reload();await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 assert.deepEqual(await page.evaluate(()=>window.__forest.profile.equipped),appearance.equipped);
 assert.deepEqual(await page.evaluate(()=>window.__forest.profile.owned),appearance.owned);
 await page.evaluate(()=>{const g=window.__forest;g.single();g.player.pos=[0,0,12];g.camera.reset(g.player.pos);g.camera.distance=22;g.camera.pitch=.4;g.camera.yaw=0;g.draw(0);});
 await page.screenshot({path:out+'village-services.png'});
 assert.deepEqual(errors,[]);assert.deepEqual(failed,[]);
 writeFileSync(out+'report.json',JSON.stringify({appearance,errors,failed,verified:['service buildings','separate shop stock','free owned style selection','I/U shortcuts','bag/equipment exclusivity','slot replacement','unequip return','actual model bindings','reload persistence']},null,2));
 console.log('Wardrobe browser checks passed: service purchases, I/U, swapping, removal, appearance and reload persistence.');
}finally{await browser.close();}
