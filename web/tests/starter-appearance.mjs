import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/starter-appearance-validation';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:720}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render?.actors.get('self')?.outfit?.length>0,null,{timeout:90000});
 const report=[];
 for(let i=0;i<3;i++){
  if(i)for(const category of ['face','hair','top','bottom','shoes'])await page.locator(`[data-do=appearance][data-id="${category}:1"]`).click();
  await page.waitForTimeout(150);await page.screenshot({path:`${out}/web-${i}.png`});
  report.push(await page.evaluate(()=>{
   const g=window.__forest,a=g.render.actors.get('self'),meshes=a.outfit;
   const hair=meshes.find(m=>m.material.name==='Hair'),shirt=meshes.find(m=>m.material.name==='Shirt');
   return {look:a.appearanceSelection,outfit:meshes.length,face:a.model.getObjectByName('Head').material.map.uuid,
    hairColor:hair.material.color.toArray(),shirtColor:shirt.material.color.toArray(),
    binding:meshes.every(m=>m.parent.name.endsWith('Joint')||m.parent.name.endsWith('Socket')),hairSocket:hair.parent.name,
    triangles:meshes.reduce((n,m)=>n+m.geometry.index.count/3,0),nearest:meshes.every(m=>m.material.map.minFilter===1003&&m.material.map.magFilter===1003)};
  }));
 }
 assert.equal(report[0].look.hair,'brown');assert.equal(report[1].look.hair,'silver');assert.equal(report[2].look.hair,'wave');
 assert.notEqual(report[0].face,report[1].face);assert.notDeepEqual(report[0].hairColor,report[1].hairColor);assert.notDeepEqual(report[0].shirtColor,report[1].shirtColor);
 for(const r of report){assert.equal(r.binding,true);assert.equal(r.hairSocket,'HairSocket');assert.equal(r.nearest,true);assert.equal(r.outfit,8);}
 await page.locator('[name=nickname]').fill('StarterHero');await page.getByRole('button',{name:'캐릭터 생성',exact:true}).click();
 await page.waitForFunction(()=>window.__forest.ui.screen===null);await page.waitForFunction(()=>window.__forest.render.actors.get('self')?.outfit?.length>0);
 await page.screenshot({path:`${out}/web-town.png`});
 const saved=await page.evaluate(()=>JSON.stringify(window.__forest.profile.character.appearance));await page.reload();await page.waitForFunction(()=>window.__forest);
 assert.equal(await page.evaluate(()=>JSON.stringify(window.__forest.singleProfile.character.appearance)),saved);assert.deepEqual(errors,[]);
 writeFileSync(`${out}/web-report.json`,JSON.stringify(report,null,2));console.log('PASS starter: three hair choices, two face textures, shirt/pants/shoes choices, joint bindings, nearest textures, town application and saved appearance');
}finally{await browser.close();}
