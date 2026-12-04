import {chromium} from 'playwright';
import {serve} from '../server/index.js';
import {mkdtempSync,mkdirSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import assert from 'node:assert/strict';
const out='../docs/chat';mkdirSync(out,{recursive:true});
const app=serve({port:0,dataDir:mkdtempSync(join(tmpdir(),'forest-chat-browser-'))});await new Promise(r=>app.server.on('listening',r));
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const errors=[];
async function open(name){const context=await browser.newContext({viewport:{width:1280,height:850}}),page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest?.render,null,{timeout:120000});await page.evaluate(name=>{const g=window.__forest;g.create({nickname:name});g.single();g.draw(0);},name);return page;}
try{
 const a=await open('ChatHero');
 await a.evaluate(()=>{const g=window.__forest;cancelAnimationFrame(g.raf);g.player.velocity=[0,0,0];g.draw(0);});
 await a.keyboard.down('KeyW');await a.keyboard.press('Enter');
 await a.waitForFunction(()=>document.activeElement===document.querySelector('#chat input'));
 await a.locator('#chat input').fill('wasd I U e 스페이스 테스트');
 assert.equal(await a.evaluate(()=>{const g=window.__forest,start=[...g.player.pos];for(let i=0;i<30;i++)g.tick();return JSON.stringify(start)===JSON.stringify(g.player.pos)&&g.ui.screen===null&&g.input.keys.size===0;}),true);
 await a.keyboard.up('KeyW');await a.keyboard.press('Enter');
 assert.equal(await a.locator('.chat-log .chat-message').count(),1);
 assert.equal(await a.evaluate(()=>window.__forest.chat.opened),false);
 await a.keyboard.press('Enter');await a.locator('#chat input').fill('취소할 메시지');await a.keyboard.press('Escape');
 assert.equal(await a.locator('.chat-log .chat-message').count(),1);assert.equal(await a.evaluate(()=>window.__forest.ui.screen),null);
 await a.keyboard.press('Enter');
 await a.locator('#chat input').evaluate(input=>{input.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));input.value='한글 조합';input.dispatchEvent(new KeyboardEvent('keydown',{code:'Enter',key:'Enter',isComposing:true,bubbles:true}));});
 assert.equal(await a.locator('.chat-log .chat-message').count(),1);
 await a.locator('#chat input').evaluate(input=>input.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true,data:'합'})));
 await a.waitForTimeout(60);await a.keyboard.press('Enter');assert.equal(await a.locator('.chat-log .chat-message').count(),2);
 await a.keyboard.press('Enter');await a.locator('#chat input').fill('<img src=x onerror=alert(1)>');await a.keyboard.press('Enter');
 assert.equal(await a.locator('.chat-log img').count(),0);assert.equal(await a.locator('.chat-log .chat-message').count(),3);
 const url=`ws://127.0.0.1:${app.server.address().port}/ws`;
 await a.evaluate(url=>window.__forest.connect('',url),url);
 await a.waitForFunction(()=>window.__forest.network.state);
 const room=await a.evaluate(()=>window.__forest.network.room),b=await open('ChatBuddy');
 await b.evaluate(({room,url})=>window.__forest.connect(room,url),{room,url});await b.waitForFunction(()=>window.__forest.network.state);
 await a.keyboard.press('Enter');await a.locator('#chat input').fill('안녕하세요! 같이 올라가요.');await a.keyboard.press('Enter');
 await b.waitForFunction(()=>document.querySelector('.chat-log')?.textContent.includes('같이 올라가요.'));
 await a.waitForFunction(()=>document.querySelector('.chat-log')?.textContent.includes('같이 올라가요.'));
 assert.equal(await a.locator('.chat-log .chat-message').count(),1);assert.equal(await b.locator('.chat-log .chat-message').count(),1);
 await b.keyboard.press('Enter');await b.locator('#chat input').fill('네! Enter로 채팅이 돼요.');await b.keyboard.press('Enter');
 await a.waitForFunction(()=>document.querySelector('.chat-log')?.textContent.includes('Enter로 채팅'));
 const members=[...app.rooms.rooms.get(room).world.players.values()];members[0].pos[0]=-.8;members[1].pos[0]=.8;
 await a.waitForTimeout(100);
 const senderId=await a.evaluate(()=>window.__forest.network.id);
 for(const [page,yaw] of [[a,-.7],[b,2.3]]){
  const bubble=await page.evaluate(({senderId,yaw})=>{
   const g=window.__forest;g.camera.yaw=yaw;g.camera.pitch=.3;g.camera.distance=6;g.draw(0);
   const el=g.render.actors.get(senderId).speechLabel,rect=el.getBoundingClientRect();
   return {text:el.textContent,display:el.style.display,background:getComputedStyle(el).backgroundColor,transform:el.style.transform,width:rect.width,height:rect.height};
  },{senderId,yaw});
  assert.ok(bubble.text.includes('같이 올라가요.'));assert.equal(bubble.display,'block');assert.equal(bubble.background,'rgb(255, 255, 255)');assert.ok(!bubble.transform.includes('rotate'));assert.ok(bubble.width>40&&bubble.height>20);
 }
 await a.evaluate(()=>{const g=window.__forest;g.ui.toast('로프를 타고 다음 발판으로 이동하세요.');g.ui.toast('아이템 구매가 완료되었습니다.','complete');g.ui.toast('다시 시도해 주세요.','error');g.draw(0);});
 assert.equal(await a.locator('.chat-log .chat-system').count(),4);
 assert.equal(await a.locator('#toast').isVisible(),false);
 assert.ok((await a.locator('.chat-log .chat-system').last().textContent()).includes('다시 시도'));
 await a.keyboard.press('Enter');await a.locator('#chat input').fill('메시지를 입력하는 중…');await a.evaluate(()=>window.__forest.draw(0));
 await a.screenshot({path:out+'/room-chat.png'});
 await a.evaluate(()=>{const g=window.__forest;for(const message of g.render.speech.values())message.expires=0;g.draw(0);});
 assert.equal(await a.locator('.speech-bubble:visible').count(),0);
 assert.deepEqual(errors,[]);console.log('Enter send, Escape cancel, Hangul composition, input isolation and two-client room chat passed.');
}finally{await browser.close();await app.close();}
