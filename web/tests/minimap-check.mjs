import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/minimap';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:800}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:90000});
 const report=await page.evaluate(async()=>{
  const g=window.__forest;cancelAnimationFrame(g.raf);if(!g.singleProfile.character)g.create({nickname:'MapTester'});g.single();
  const results=[];
  for(const index of [-1,0,1]){
   g.setWorld(index);g.draw(0);await new Promise(r=>requestAnimationFrame(r));const m=g.render.minimap,cache=m.cache.toDataURL(),scale=m.transform.scale;
   const before=m.transform.project(g.world.stage.spawn);g.camera.yaw+=1;g.camera.pitch=.8;g.player.pos=[...g.world.stage.spawn];g.player.pos[0]+=.2;g.draw(0);
   if(scale!==m.transform.scale||JSON.stringify(before)!==JSON.stringify(m.transform.project(g.world.stage.spawn))||cache!==m.cache.toDataURL())throw Error('Map camera/cache drift');
   const p=g.world.add('peer');p.pos=[...g.player.pos];p.pos[0]+=2;g.draw(0);
   if(!m.markers.some(d=>d.type==='other'))throw Error('Missing peer');p.pos[1]+=3;g.draw(0);
   if(m.markers.find(d=>d.type==='other').pos[1]!==p.pos[1])throw Error('Stale peer');g.world.players.delete('peer');g.draw(0);
   if(m.markers.some(d=>d.type==='other'))throw Error('Stale departed peer');
   const palette={self:'#b6f56a',npc:'#cfadff',other:'#ff6464',portal:'#589bff',monkey:'#ffe16a'};
   for(const type of Object.keys(palette)){
    const marker=m.markers.find(d=>d.type===type);if(!marker)continue;
    const [x,y]=marker.screen,rgba=m.ctx.getImageData(x,y,1,1).data;
    // Pixel circles may overlap; check at least one exact color pixel across the map.
    const pixels=m.ctx.getImageData(0,0,m.canvas.width,m.canvas.height).data;
    const hex=palette[type].slice(1),rgb=[0,2,4].map(i=>parseInt(hex.slice(i,i+2),16));
    if(!Array.from({length:pixels.length/4},(_,i)=>i*4).some(i=>rgb.every((v,j)=>pixels[i+j]===v)))throw Error('Missing color '+type);
   }
   window.__minimapShots??={};window.__minimapShots[index]=m.canvas.toDataURL();
   const start=performance.now();for(let i=0;i<1000;i++)m.draw(g.world,'self');const ms=(performance.now()-start)/1000;
   results.push({index,blocks:m.geometry.boxes.length,ropes:g.world.stage.ropes.length,scale,msPerUpdate:ms,markers:m.markers});
  }
  return results;
 });
 assert.equal(errors.length,0,errors.join('\n'));
 for(const index of [-1,0,1]){const data=await page.evaluate(i=>window.__minimapShots[i],index);writeFileSync(out+`/web-map-${index}.png`,Buffer.from(data.split(',')[1],'base64'));}await page.screenshot({path:out+'/web-stage2.png'});
 await page.locator('#minimap').screenshot({path:out+'/web-minimap.png'});
 await page.locator('#minimap button').click();assert.equal(await page.locator('#minimap canvas').isVisible(),false);await page.locator('#minimap button').click();
 await page.setViewportSize({width:640,height:720});await page.evaluate(()=>window.__forest.draw(0));assert.equal(await page.locator('#minimap canvas').evaluate(e=>e.width),180);
 await page.screenshot({path:out+'/web-compact.png'});
 writeFileSync(out+'/web-report.json',JSON.stringify({errors,stages:report},null,2));console.log(JSON.stringify(report.map(({markers,...r})=>r)));
}finally{await browser.close();}
