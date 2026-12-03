// Functional and 30-second lifetime checks on the same native WebGL path as the benchmark.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=d3d11']});
const page=await browser.newPage({viewport:{width:1280,height:720}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');
 await page.waitForFunction(()=>window.__forest?.render?.actors.get('self'),null,{timeout:120000});
 await page.locator('[name=nickname]').fill('PerfCheck');
 await page.locator('form').evaluate(form=>form.requestSubmit());
 await page.waitForFunction(()=>window.__forest.ui.screen===null);
 await page.keyboard.down('KeyD');await page.waitForTimeout(250);await page.keyboard.up('KeyD');
 assert.ok(await page.evaluate(()=>window.__forest.player.pos[0]>.2));
 const clock=await page.evaluate(()=>{
  const g=window.__forest;g.previous-=60000;g.acc=60;
  document.dispatchEvent(new Event('visibilitychange'));
  return {acc:g.acc,age:performance.now()-g.previous};
 });
 assert.equal(clock.acc,0);assert.ok(clock.age<5);
 await page.evaluate(()=>{const g=window.__forest;g.setWorld(1);g.resetClock();});
 await page.keyboard.press('Space');await page.waitForTimeout(150);
 assert.ok(await page.evaluate(()=>window.__forest.player.pos[1]>window.__forest.world.stage.spawn[1]));
 await page.waitForTimeout(30000);
 const cdp=await page.context().newCDPSession(page);await cdp.send('Performance.enable');
 const cycles=[];
 for(let i=0;i<8;i++){
  await page.evaluate(i=>{const g=window.__forest;g.setWorld(i%2?1:-1);g.resetClock();},i);
  await page.waitForTimeout(100);await cdp.send('HeapProfiler.collectGarbage');
  const {metrics}=await cdp.send('Performance.getMetrics');
  cycles.push({metrics:Object.fromEntries(metrics.filter(m=>['JSHeapUsedSize','Nodes','JSEventListeners'].includes(m.name)).map(m=>[m.name,m.value])),gpu:await page.evaluate(()=>structuredClone(window.__forest.render.renderer.info.memory))});
 }
 assert.deepEqual(cycles[3].gpu,cycles[7].gpu);
 assert.equal(cycles[3].metrics.JSEventListeners,cycles[7].metrics.JSEventListeners);
 assert.equal(cycles[3].metrics.Nodes,cycles[7].metrics.Nodes);
 assert.ok(cycles[7].metrics.JSHeapUsedSize-cycles[3].metrics.JSHeapUsedSize<2*1024*1024);
 assert.deepEqual(errors,[]);
 writeFileSync('../docs/performance/web-lifetime.json',JSON.stringify({clock,soak_seconds:30,cycles,errors},null,2));
 console.log('PASS creation, town input, visibility reset, stage jump, 30s hazards, eight town/stage restarts, stable GPU/DOM/listeners/heap');
}finally{await browser.close();}
