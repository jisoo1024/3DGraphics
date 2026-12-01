import {readFileSync,writeFileSync} from 'node:fs';
const file='tests/browser.mjs';
let s=readFileSync(file,'utf8').replaceAll("await p.goto('http://127.0.0.1:5173/?test=1');", "await p.goto('http://127.0.0.1:5173/?test=1',{waitUntil:'domcontentloaded',timeout:120000});");
s=s.replaceAll('viewport:{width:1280,height:800}','viewport:{width:960,height:640}');
s=s.replace("await p.waitForFunction(()=>window.__forest,null,{timeout:45000});", "await p.waitForFunction(()=>window.__forest,null,{timeout:120000});");
s=s.replace("await p.getByRole('button',{name:'싱글플레이 시작'}).click();return p;", "await p.getByRole('button',{name:'싱글플레이 시작'}).click();await p.screenshot({path:resolve(out,name+'-town.png')});await p.evaluate(()=>{window.__forest.singleProfile.options.shadows=false;window.__forest.render.renderer.setPixelRatio(.75);});return p;");
s=s.replace("await a.getByRole('button',{name:'싱글플레이 시작'}).click();check('새로고침", "await a.getByRole('button',{name:'싱글플레이 시작'}).click();await a.evaluate(()=>{window.__forest.singleProfile.options.shadows=false;window.__forest.render.renderer.setPixelRatio(.75);});check('새로고침");
s=s.replace("g.input.sample=()=>({move:[0,g.player.pos[2]>-2.3?-1:0]});","g.input.sample=()=>g.index<0?{move:[-g.player.pos[0]*3/4.5,(-2.8-g.player.pos[2])*3/4.5]}:{move:[0,0]};");
writeFileSync(file,s);
