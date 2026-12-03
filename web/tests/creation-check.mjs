import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync} from 'node:fs';
const out='../.tmp/creation-check';mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const ctx=await browser.newContext({viewport:{width:1280,height:720}}),page=await ctx.newPage(),errors=[];
page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');await page.waitForFunction(()=>window.__forest,null,{timeout:90000});await page.locator('[data-do=new-character]').last().click();await page.evaluate(()=>document.fonts.ready);
 const name=page.locator('[name=nickname]'),submit=page.getByRole('button',{name:'캐릭터 생성',exact:true});
 assert.equal(await name.evaluate(e=>document.activeElement===e),true);assert.equal(await submit.isDisabled(),true);
 for(const [value,message]of [['A','닉네임은 2~12자로 입력해 주세요.'],['가 나','완성된 한글·영문·숫자만 사용할 수 있습니다.'],['abcdefghijklmn','닉네임은 2~12자로 입력해 주세요.'],['ㄱㄴ','완성된 한글·영문·숫자만 사용할 수 있습니다.']]){await name.fill(value);assert.equal(await page.locator('#creation-message').innerText(),message);assert.equal(await submit.isDisabled(),true);}
 await name.fill('  나무별01  ');assert.equal(await submit.isEnabled(),true);
 await name.dispatchEvent('compositionstart');assert.equal(await submit.isDisabled(),true);await name.press('Enter');assert.equal(await page.evaluate(()=>window.__forest.profile.character),null);await name.dispatchEvent('compositionend');assert.equal(await submit.isEnabled(),true);
 for(const category of ['face','hair','top','bottom','shoes']){const labels={face:'얼굴',hair:'헤어스타일',top:'상의',bottom:'하의',shoes:'신발'};await page.getByRole('button',{name:`${labels[category]} 이전`,exact:true}).click();await page.getByRole('button',{name:`${labels[category]} 다음`,exact:true}).click();assert.equal(await page.locator(`[name=${category}]`).inputValue(),({face:'clear',hair:'brown',top:'forest',bottom:'navy',shoes:'brown'})[category]);}
 await page.getByRole('button',{name:'헤어스타일 다음',exact:true}).click();await page.getByRole('button',{name:'상의 다음',exact:true}).click();
 await page.waitForFunction(()=>window.__forest.render.actors.get('self').role==='PlayerBase'&&window.__forest.render.actors.get('self').appearanceSelection.top==='sky'&&window.__forest.render.actors.get('self').appearanceSelection.hair==='silver');
 await page.getByRole('button',{name:'설정',exact:true}).click();await page.getByRole('button',{name:'닫기',exact:true}).click();assert.equal(await name.inputValue(),'  나무별01  ');assert.equal(await page.locator('[name=hair]').inputValue(),'silver');
 await page.screenshot({path:`${out}/web-1280.png`});
 for(const [width,height]of [[960,640],[640,480],[480,360],[390,844],[320,568],[844,390]]){await page.setViewportSize({width,height});await page.screenshot({path:`${out}/web-${width}x${height}.png`});assert.equal(await page.evaluate(()=>{const input=document.querySelector('#creation-name'),button=document.querySelector('.creation-submit'),panel=input.closest('section');const a=input.getBoundingClientRect(),b=button.getBoundingClientRect(),p=panel.getBoundingClientRect();return a.bottom<=b.top&&a.left>=p.left&&a.right<=p.right&&b.left>=p.left&&b.right<=p.right;}),true,`${width}x${height} controls overlap`);}
 await page.setViewportSize({width:1280,height:720});
 // Storage failure must leave the draft and saved profile untouched.
 await page.evaluate(()=>{window.__write=window.__forest.storage.writeRoster;window.__forest.storage.writeRoster=()=>{throw Error('저장 실패 테스트');};});await submit.click();assert.equal(await page.locator('#creation-message').innerText(),'저장 실패 테스트');assert.equal(await page.evaluate(()=>window.__forest.profile.character),null);await page.evaluate(()=>window.__forest.storage.writeRoster=window.__write);
 await name.focus();await name.press('ControlOrMeta+A');await name.press('ArrowRight');await name.press('Enter');await page.waitForFunction(()=>window.__forest.ui.screen==='select');await page.locator('[data-do=start-selected]').click();await page.getByRole('button',{name:'싱글플레이 시작'}).click();await page.waitForFunction(()=>window.__forest.ui.screen===null);assert.equal(await page.evaluate(()=>window.__forest.profile.character.nickname),'나무별01');assert.equal(await page.evaluate(()=>window.__forest.world.stage.name),'별빛나무 마을');
 const saved=await page.evaluate(()=>JSON.stringify(window.__forest.singleProfile));await page.reload();await page.waitForFunction(()=>window.__forest);assert.equal(await page.evaluate(()=>window.__forest.ui.screen),'select');assert.equal(await page.evaluate(()=>JSON.stringify(window.__forest.singleProfile)),saved);await page.locator('[data-do=start-selected]').click();await page.getByRole('button',{name:'싱글플레이 시작'}).click();await page.keyboard.down('KeyD');await page.waitForTimeout(300);await page.keyboard.up('KeyD');assert.ok(await page.evaluate(()=>window.__forest.player.pos[0]>.2));assert.deepEqual(errors,[]);
 console.log('PASS creation: validation, IME guard, cycling, base model with saved appearance choices, settings return, six viewport sizes, failed save rollback, Enter submit, town movement, reload persistence; no browser errors');
}finally{await browser.close();}
