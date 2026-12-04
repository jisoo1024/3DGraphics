export class Chat{
 constructor(game){
  this.game=game;this.opened=false;this.abort=new AbortController();
  this.root=document.createElement('section');this.root.id='chat';this.root.hidden=true;this.root.setAttribute('aria-label','채팅');
  this.root.innerHTML='<div class="chat-log" role="log" aria-live="polite" aria-relevant="additions"></div><button class="chat-hint" type="button">Enter · 채팅</button><form class="chat-form" hidden><span>채팅</span><input aria-label="채팅 메시지" maxlength="200" autocomplete="off" spellcheck="false" placeholder="메시지 입력 · Enter 전송 · Esc 취소"><button type="submit">전송</button></form>';
  document.body.append(this.root);this.log=this.root.querySelector('.chat-log');this.form=this.root.querySelector('form');this.input=this.root.querySelector('input');
  const signal=this.abort.signal;
  this.root.querySelector('.chat-hint').addEventListener('click',()=>this.open(),{signal});
  this.form.addEventListener('submit',e=>{e.preventDefault();this.submit();},{signal});
  this.input.addEventListener('compositionstart',()=>this.composing=true,{signal});
  this.input.addEventListener('compositionend',()=>{this.composing=false;this.compositionEndAt=performance.now();},{signal});
  this.input.addEventListener('keydown',e=>{
   e.stopPropagation();if(e.isComposing||this.composing||e.keyCode===229)return;
   if(e.code==='Escape'){e.preventDefault();this.close();}
   else if(e.code==='Enter'||e.code==='NumpadEnter'){e.preventDefault();if(!e.repeat)this.submit();}
  },{signal});
  window.addEventListener('blur',()=>this.close(false),{signal});
 }
 open(){
  if(this.game.inFront||this.game.ui.screen)return;
  this.opened=true;this.root.hidden=false;this.game.input.clear();document.exitPointerLock?.();
  this.form.hidden=false;this.root.classList.add('chat-open');this.input.focus();
 }
 close(capture=true){
  const wasOpen=this.opened;this.opened=false;this.composing=false;this.form.hidden=true;this.input.value='';this.input.blur();this.root.classList.remove('chat-open');this.game.input?.clear();
  if(wasOpen&&capture&&!this.game.ui.screen&&!this.game.inFront)this.game.input?.canvas.requestPointerLock?.()?.catch(()=>{});
 }
 submit(){
  if(this.composing||performance.now()-(this.compositionEndAt??-Infinity)<40)return;
  const text=this.input.value.normalize('NFC').trim();
  if(text){
   if(this.game.online){if(!this.game.network.sendChat(text)){this.game.ui.toast('서버 연결 후 채팅할 수 있어요.');return;}}
   else this.receive({senderId:'self',nickname:this.game.profile.character?.nickname||'모험가',text});
  }
  this.close();
 }
 receive(message){
  if(typeof message.text!=='string')return;
  this.append(message.text,message.nickname||'모험가','chat');
  const id=message.senderId??(!this.game.online?'self':null);
  if(id)this.game.render?.say(id,message.text);
 }
 system(message,kind='info'){this.append(String(message),null,kind);}
 append(message,nickname,kind){
  const atBottom=this.log.scrollHeight-this.log.scrollTop-this.log.clientHeight<24;
  const row=document.createElement('p'),name=document.createElement('strong'),text=document.createElement('span');
  row.className=kind==='chat'?'chat-message':`chat-system chat-${kind}`;
  name.textContent=nickname?nickname+': ':'[시스템] ';text.textContent=message;row.append(name,text);this.log.append(row);
  while(this.log.children.length>50)this.log.firstElementChild.remove();
  if(atBottom)this.log.scrollTop=this.log.scrollHeight;
  this.update();
 }
 reset(){this.close(false);this.log.replaceChildren();this.game.render?.clearSpeech();}
 update(){this.root.hidden=this.game.inFront&&!this.log.children.length;this.root.querySelector('.chat-hint').hidden=this.game.inFront||!!this.game.ui.screen;}
 dispose(){this.abort.abort();this.root.remove();}
}
