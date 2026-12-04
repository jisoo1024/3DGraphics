import {chromium} from '../../../../../web/node_modules/playwright/index.mjs';
import {mkdirSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const out=fileURLToPath(new URL('../previews/',import.meta.url));mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1200,height:1000}}),errors=[],failed=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)failed.push({url:r.url(),status:r.status()});});
 await page.goto('http://127.0.0.1:8007/assets/models/character_items/reference_voxel_01/gallery.html');
 await page.waitForFunction(()=>window.__wardrobe?.ready,null,{timeout:90000});
 await page.screenshot({path:out+'catalog.png',fullPage:true});
 for(const category of ['hats','hair','outfits','eyes'])await page.locator('#'+category).screenshot({path:out+category+'.png'});
 for(const id of ['rabbit_hood','golden_curls','forest_ranger','blue_clear'])await page.locator(`[data-id="${id}"]`).screenshot({path:out+id+'.png'});
 mkdirSync(out+'icons/',{recursive:true});
 for(const id of await page.evaluate(()=>window.__wardrobe.manifest.items.map(i=>i.id)))await page.locator(`[data-id="${id}"] .face`).screenshot({path:out+'icons/'+id+'.png'});
 await page.evaluate(()=>{const w=window.__wardrobe;for(const card of w.cards)if(card.item.category!=='eyes')card.yaw=Math.PI+.35;w.renderAll();});
 for(const category of ['hats','hair','outfits'])await page.locator('#'+category).screenshot({path:out+category+'_back.png'});
 const report=await page.evaluate(()=>({count:window.__wardrobe.cards.length,counts:window.__wardrobe.manifest.counts,
  triangles:window.__wardrobe.manifest.items.map(i=>({id:i.id,triangles:i.triangles}))}));
 report.errors=errors;report.failedRequests=failed;writeFileSync(out+'render-report.json',JSON.stringify(report,null,2));
 if(errors.length||failed.length)throw Error(JSON.stringify({errors,failed}));
 console.log(`Rendered ${report.count} items, four category sheets and a complete catalog.`);
}finally{await browser.close();}
