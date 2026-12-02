from pathlib import Path
p=Path('web/src/ui.js')
s=p.read_text(encoding='utf-8').replace("import {DATA} from '../shared/world.js';", "import {DATA} from '../shared/world.js';\nimport {appearance,nickname} from '../shared/profile.js';")
a=s.index("  if(screen==='create')")
b=s.index("\n  else if(screen==='mode')",a)
s=s[:a]+"  if(screen==='create')this.showCreation();"+s[b:]
s=s.replace("close(){if(","close(){if(this.creation&&['settings','help'].includes(this.screen)&&!this.game.profile.character){this.open('create');return;}if(")
s=s.replace("this.overlay.hidden=true;this.game.input", "this.overlay.hidden=true;document.body.classList.remove('creating');this.game.input")
s=s.replace("open(screen){if(this.screen==='create'&&screen!=='create'&&!this.game.profile.character)return;this.screen=screen;", "open(screen){if(this.screen==='create'&&!['create','settings','help'].includes(screen)&&!this.game.profile.character)return;this.screen=screen;document.body.classList.toggle('creating',!!this.creation&&!this.game.profile.character||screen==='create');this.overlay.classList.toggle('creation-overlay',screen==='create');")
s=s.replace("async action(action,id){try{const g=this.game;", "async action(action,id){try{const g=this.game;if(action==='appearance'){const [category,step]=id.split(':');const opts=DATA.appearance[category];this.creation.appearance[category]=opts[(opts.findIndex(o=>o.id===this.creation.appearance[category])+Number(step)+opts.length)%opts.length].id;this.refreshCreation();return;}if(action==='quit'){this.show('종료','<p>게임을 종료하려면 브라우저 탭을 닫아 주세요.</p>',this.button('돌아가기','create'));return;}")
s=s.replace("if(form.id==='create-form'){await g.create(values);return;}","if(form.id==='create-form'){if(this.composing||!this.refreshCreation())return;await g.create({...this.creation.appearance,nickname:this.creation.nickname});return;}")
insert=''' showCreation(){
  this.creation??={nickname:'',appearance:appearance()};
  const fields=Object.entries(DATA.appearance).map(([category])=>`<div class="appearance-row"><label id="label-${category}">${DATA.categories[category]}</label><div class="appearance-choice" role="group" aria-labelledby="label-${category}"><button type="button" data-do="appearance" data-id="${category}:-1" aria-label="${DATA.categories[category]} 이전">&lt;</button><output data-choice="${category}" aria-live="polite"></output><button type="button" data-do="appearance" data-id="${category}:1" aria-label="${DATA.categories[category]} 다음">&gt;</button></div><input type="hidden" name="${category}" value="${this.creation.appearance[category]}"></div>`).join('');
  document.exitPointerLock?.();this.game.input?.clear();this.overlay.hidden=false;
  this.overlay.innerHTML=`<section class="creation-book" role="dialog" aria-modal="true" aria-labelledby="creation-title"><header class="creation-header"><h1 id="creation-title">숲에 쓰는 첫 번째 이야기</h1><nav>${this.button('설정','settings')}${this.button('종료','quit')}</nav></header><form id="create-form" novalidate><section class="creation-panel appearance-panel"><h2 class="creation-caption"><span>외형 고르기</span></h2><div class="appearance-rows">${fields}</div></section><section class="creation-preview" aria-label="캐릭터 3D 미리보기"><h2 class="creation-caption"><span>나의 모험가</span><small>NEW</small></h2><div class="preview-note"><div>외형 미리보기</div><p>색상만 적용 · 준비중 옵션은 저장</p></div></section><section class="creation-panel name-panel"><h2 class="creation-caption"><label for="creation-name">닉네임</label></h2><input id="creation-name" name="nickname" maxlength="48" autocomplete="off" spellcheck="false" placeholder="닉네임 입력" aria-describedby="creation-message creation-rules" value="${esc(this.creation.nickname)}"><p id="creation-message" class="error" role="status" aria-live="polite"></p><p id="creation-rules">한글·영문·숫자 2~12자 / 공백 불가</p><p class="creation-storage">로컬 저장 · 중복 검사 없음</p><button class="creation-submit" type="submit">캐릭터 생성</button></section></form></section>`;
  this.composing=false;const input=this.overlay.querySelector('[name=nickname]');
  input.addEventListener('input',()=>{this.creation.nickname=input.value;this.refreshCreation();});
  input.addEventListener('compositionstart',()=>{this.composing=true;this.refreshCreation();});
  input.addEventListener('compositionend',()=>{this.composing=false;this.creation.nickname=input.value;this.refreshCreation();});
  input.addEventListener('keydown',e=>{if(e.key==='Enter'&&(e.isComposing||this.composing||e.keyCode===229))e.preventDefault();});
  this.refreshCreation();input.focus();
 }
 refreshCreation(){
  const form=this.overlay.querySelector('#create-form');if(!form)return false;
  let error='';try{nickname(this.creation.nickname);}catch(e){error=e.message;}
  const message=form.querySelector('#creation-message');message.textContent=this.composing?'한글 입력을 완료해 주세요.':error||'사용 가능한 입력 형식입니다.';message.classList.toggle('valid',!error);form.elements.nickname.setAttribute('aria-invalid',String(!!error));
  form.querySelector('[type=submit]').disabled=!!error||this.composing;
  for(const [category,options]of Object.entries(DATA.appearance)){form.elements[category].value=this.creation.appearance[category];form.querySelector(`[data-choice="${category}"]`).textContent=options.find(o=>o.id===this.creation.appearance[category]).name;}
  return !error&&!this.composing;
 }
'''
s=s.replace(' toast(message)',insert+' toast(message)')
p.write_text(s,encoding='utf-8')
p=Path('web/src/main.js');s=p.read_text(encoding='utf-8');s=s.replace("create(values){const p=defaults();", "create(values){if(this.profile.character)throw Error('이미 캐릭터가 있습니다.');const p=structuredClone(this.singleProfile);")
s=s.replace("this.save(p);this.ui.open('mode');", "this.save(p);this.single();")
s=s.replace("this.ui.overlay.hidden=true;this.setWorld(-1)","this.ui.overlay.hidden=true;document.body.classList.remove('creating');this.setWorld(-1)")
s=s.replace("this.render.draw(this.world,profiles,dt,", "if(this.ui.creation&&!this.profile.character){this.render.drawCreation(this.ui.creation,dt);return;}this.render.draw(this.world,profiles,dt,")
p.write_text(s,encoding='utf-8')
