import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync,mkdtempSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {serve} from '../server/index.js';
const out='../docs/character-selection-validation';mkdirSync(out,{recursive:true});
const app=serve({port:0,dataDir:mkdtempSync(join(tmpdir(),'forest-selection-'))});await new Promise(r=>app.server.on('listening',r));
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1440,height:900}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
const screen=async name=>page.waitForFunction(name=>window.__forest?.ui.screen===name,name,{timeout:90000});
const button=name=>name==='게임 시작'?page.locator('[data-do=start-selected]'):name==='캐릭터 만들기'?page.locator('[data-do=new-character]').last():page.getByRole('button',{name,exact:true});
async function create(name,scarf=false){
 await button('캐릭터 만들기').click();await screen('create');
 await page.locator('[name=nickname]').fill(name);
 if(scarf){for(let i=0;i<3;i++)await button('상의 다음').click();await button('하의 다음').click();for(let i=0;i<2;i++)await button('신발 다음').click();}
 await button('캐릭터 생성').click();await screen('select');
}
try{
 await page.goto('http://127.0.0.1:5173/?test=1');await screen('select');
 assert.equal(await button('게임 시작').isDisabled(),true);
 assert.equal(await page.locator('.character-slot.empty').count(),3);
 await page.screenshot({path:out+'/web-empty.png'});
 await create('나무별01');
 await page.waitForTimeout(300);
 const t1=await page.evaluate(()=>window.__forest.audio.bgm.currentTime);
 await button('캐릭터 만들기').click();await screen('create');
 assert.ok(await page.evaluate(t=>window.__forest.audio.bgm.currentTime>=t,t1));
 await button('돌아가기').click();await screen('select');
 await create('보라여행자',true);await create('초록가지');
 await button('나무별01 선택').click();
 const id=await page.evaluate(()=>window.__forest.roster.selected_id);
 await page.evaluate(()=>{const g=window.__forest,p=structuredClone(g.singleProfile);p.meso=870;p.owned=['hat_leaf'];p.equipped={hat:'hat_leaf'};p.best_time=81.25;g.save(p);g.ui.open('select');});
 await page.waitForTimeout(300);await page.screenshot({path:out+'/web-three-characters.png'});
 await button('보라여행자 선택').click();assert.equal(await page.evaluate(()=>window.__forest.singleProfile.meso),0);
 await button('캐릭터 삭제').click();await screen('delete-confirm');assert.ok((await page.locator('#overlay').innerText()).includes('보라여행자'));
 await page.screenshot({path:out+'/web-delete-confirm.png'});await button('취소').click();await screen('select');
 assert.equal(await page.locator('.character-slot:not(.empty)').count(),3);
 await button('나무별01 선택').click();await button('환경 설정').click();await screen('settings');
 await page.locator('[name=bgm]').fill('0.6');await button('저장').click();await screen('select');
 const before=await page.evaluate(()=>window.__forest.audio.bgm.currentTime);await button('게임 시작').click();await screen('mode');
 assert.ok(await page.evaluate(t=>window.__forest.audio.scene==='login'&&window.__forest.audio.bgm.currentTime>=t,before));
 await button('싱글플레이 시작').click();await screen(null);
 assert.ok(await page.evaluate(()=>window.__forest.audio.bgm.src.endsWith('/map.wav')));
 await page.keyboard.press('Escape');await button('캐릭터 선택').click();await screen('select');
 assert.ok(await page.evaluate(()=>window.__forest.audio.bgm.src.endsWith('/login.wav')));
 await page.reload();await screen('select');assert.equal(await page.evaluate(()=>window.__forest.roster.selected_id),id);
 assert.equal(await page.evaluate(()=>window.__forest.singleProfile.meso),870);assert.equal(await page.evaluate(()=>window.__forest.singleProfile.options.bgm),.6);
 await button('초록가지 선택').click();await button('캐릭터 삭제').click();await button('삭제 확정').click();await screen('select');
 assert.equal(await page.evaluate(()=>window.__forest.roster.characters.length),2);
 // Each local slot has an independent server account. The local wallet is never imported.
 const ws=`ws://127.0.0.1:${app.server.address().port}/ws`;
 await page.evaluate(url=>window.__forest.connect('',url),ws);await page.waitForFunction(()=>window.__forest.network.connected&&!window.__forest.network.frozen);
 assert.equal(await page.evaluate(()=>window.__forest.profile.meso),0);
 const first=[...app.rooms.sessions.values()][0];first.account.meso=201;app.rooms.persist();
 await page.waitForFunction(()=>window.__forest.profile.meso===201);await page.evaluate(()=>window.__forest.returnSelection());await screen('select');
 await button('보라여행자 선택').click();await page.evaluate(url=>window.__forest.connect('',url),ws);await page.waitForFunction(()=>window.__forest.network.connected&&!window.__forest.network.frozen);
 assert.equal(await page.evaluate(()=>window.__forest.profile.meso),0);assert.equal(await page.evaluate(()=>window.__forest.profile.character.nickname),'보라여행자');
 const second=[...app.rooms.sessions.values()][0];assert.notEqual(first.token,second.token);second.account.meso=402;app.rooms.persist();
 await page.evaluate(()=>window.__forest.returnSelection());await screen('select');await button('나무별01 선택').click();
 await page.evaluate(url=>window.__forest.connect('',url),ws);await page.waitForFunction(()=>window.__forest.profile.meso===201&&!window.__forest.network.frozen);
 await page.evaluate(()=>window.__forest.returnSelection());await screen('select');assert.equal(await page.evaluate(()=>window.__forest.singleProfile.meso),870);
 // Reopen with the fourth slot selected, then delete it: the surviving selection is visible.
 await create('네번째별');await create('다섯번째별');assert.equal(await page.evaluate(()=>window.__forest.ui.selectionPage),1);
 await page.reload();await screen('select');assert.equal(await page.evaluate(()=>window.__forest.ui.selectionPage),1);
 await button('캐릭터 삭제').click();await button('삭제 확정').click();await screen('select');assert.equal(await page.evaluate(()=>window.__forest.ui.selectionPage),0);
 for(const [width,height]of [[960,640],[640,480],[390,844]]){await page.setViewportSize({width,height});await page.waitForTimeout(250);await page.screenshot({path:`${out}/web-${width}x${height}.png`});assert.ok(await button('게임 시작').isVisible());}
 const result=await page.evaluate(()=>({characters:window.__forest.roster.characters.map(c=>({id:c.id,name:c.character.nickname,meso:c.meso})),selected:window.__forest.roster.selected_id,track:window.__forest.audio.bgm.src}));result.onlineWallets=[first.account.meso,second.account.meso];
 assert.deepEqual(errors,[]);writeFileSync(out+'/web-report.json',JSON.stringify({...result,errors},null,2));console.log('PASS',result);
}catch(e){await page.screenshot({path:out+'/failure.png'});console.error(errors);throw e;}finally{await browser.close();await app.close();}
