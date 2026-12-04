import test from 'node:test';
import assert from 'node:assert/strict';
import {Rooms} from '../server/rooms.js';
import {serve} from '../server/index.js';
import {WebSocket} from 'ws';
import {mkdtempSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
const socket=()=>({readyState:1,messages:[],send(text){this.messages.push(JSON.parse(text));}});
test('chat uses server identity, reaches only the current room and echoes once',()=>{
 const rooms=new Rooms(),a=rooms.join({name:'Alice'},socket()),b=rooms.join({name:'Bob',room:a.room},socket()),c=rooms.join({name:'Carol'},socket());
 const message=rooms.chat(a,'  안녕하세요!  ',1000);
 assert.equal(message.nickname,'Alice');assert.equal(message.senderId,a.id);assert.equal(message.text,'안녕하세요!');
 assert.deepEqual(a.socket.messages,[message]);assert.deepEqual(b.socket.messages,[message]);assert.deepEqual(c.socket.messages,[]);
});
test('empty input, length limits and bounded chat rate are checked on the server',()=>{
 const rooms=new Rooms(),a=rooms.join({name:'Alice'},socket());
 rooms.chat(a,' \n ',1000);assert.equal(a.socket.messages.length,0);
 assert.throws(()=>rooms.chat(a,{text:'bad'},1000));assert.throws(()=>rooms.chat(a,'a'.repeat(201),1000));
 for(let i=0;i<5;i++)rooms.chat(a,'hello',1000+i);
 assert.throws(()=>rooms.chat(a,'too fast',1100));rooms.chat(a,'ready',6005);
 rooms.leave(a,true);assert.throws(()=>rooms.chat(a,'outside',7000));
});
test('real WebSocket chat is broadcast once and cannot spoof nickname or destination',async()=>{
 const app=serve({port:0,dataDir:mkdtempSync(join(tmpdir(),'forest-chat-'))});await new Promise(resolve=>app.server.on('listening',resolve));
 const clients=[],wait=async fn=>{for(let i=0;i<200;i++){const value=fn();if(value)return value;await new Promise(r=>setTimeout(r,10));}throw Error('Chat timed out');};
 const connect=async payload=>{const ws=new WebSocket(`ws://127.0.0.1:${app.server.address().port}/ws`),messages=[];clients.push(ws);ws.on('message',raw=>messages.push(JSON.parse(raw)));await new Promise(r=>ws.on('open',r));ws.send(JSON.stringify({type:'join',...payload}));const welcome=await wait(()=>messages.find(m=>m.type==='welcome'));return {ws,messages,welcome};};
 try{
  const a=await connect({name:'Alice'}),b=await connect({name:'Bob',room:a.welcome.room}),c=await connect({name:'Carol'});
  a.ws.send(JSON.stringify({type:'chat',text:'함께 올라가요',nickname:'Forged',room:c.welcome.room}));
  const message=await wait(()=>b.messages.find(m=>m.type==='chat'));await wait(()=>a.messages.find(m=>m.type==='chat'));
  assert.equal(message.nickname,'Alice');assert.equal(message.text,'함께 올라가요');
  assert.equal(a.messages.filter(m=>m.type==='chat').length,1);assert.equal(b.messages.filter(m=>m.type==='chat').length,1);assert.equal(c.messages.filter(m=>m.type==='chat').length,0);
 }finally{for(const ws of clients)ws.terminate();await app.close();}
});
