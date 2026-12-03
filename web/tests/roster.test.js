import test from 'node:test';
import assert from 'node:assert/strict';
import {defaults,validate} from '../shared/profile.js';
import {roster,selectedProfile,addCharacter,selectCharacter,updateProfile,deleteCharacter} from '../shared/roster.js';
import {Storage} from '../src/storage.js';
import {Network} from '../src/network.js';
test('legacy migration preserves every field, independent wallets, shared settings, selection and deletion',()=>{
 const data=new Map();globalThis.localStorage={getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)};
 const old=defaults();old.character={nickname:'Legacy01',appearance:{hair:'silver'}};old.meso=947;old.owned=['hat_leaf'];old.equipped={hat:'hat_leaf'};old.best_time=77.5;old.receipts=['reward-a'];old.options.bgm=.7;
 data.set('test',JSON.stringify(old));const store=new Storage('test');let r=store.loadRoster();assert.deepEqual(selectedProfile(r),validate(old));assert.deepEqual(JSON.parse(data.get('test.before-roster')),old);
 r=addCharacter(r,'NewHero',{top:'scarf'},'hero-b');assert.equal(selectedProfile(r).meso,0);assert.equal(selectedProfile(r).options.bgm,.7);
 const b=selectedProfile(r);b.meso=100;b.options.sfx=.2;r=updateProfile(r,b);r=selectCharacter(r,'legacy');assert.equal(selectedProfile(r).meso,947);assert.equal(selectedProfile(r).options.sfx,.2);assert.deepEqual(selectedProfile(r).receipts,['reward-a']);
 store.writeRoster(r);assert.equal(store.loadRoster().selected_id,'legacy');r=deleteCharacter(r,'hero-b');assert.equal(r.characters.length,1);r=deleteCharacter(r,'legacy');assert.equal(r.selected_id,null);assert.equal(selectedProfile(r).character,null);
 globalThis.localStorage.setItem=()=>{throw Error('quota');};assert.throws(()=>store.writeRoster(r));assert.equal(JSON.parse(data.get('test')).characters.length,2);
});
test('legacy orphan funds migrate into only the first newly created character',()=>{
 const p=defaults();p.meso=94;let r=roster(p);r=addCharacter(r,'First01',{},'a');assert.equal(selectedProfile(r).meso,94);r=addCharacter(r,'Second02',{},'b');assert.equal(selectedProfile(r).meso,0);
});
test('server bearer tokens are scoped by URL and stable character ID, legacy token adopted only by legacy slot',()=>{
 const values=new Map([['forest.web.server-token:ws://test','legacy-token']]);globalThis.localStorage={getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,v)};
 class Socket{static OPEN=1;constructor(){this.readyState=1;this.events={};this.sent=[];}addEventListener(k,f){this.events[k]=f;}send(m){this.sent.push(JSON.parse(m));}close(){} }
 globalThis.WebSocket=Socket;const n=new Network({state(){},status(){},error(){},welcome(){}}),c={nickname:'User01',appearance:{}};
 try{
  n.connect('',c,'ws://test','legacy');n.ws.events.open();assert.equal(n.ws.sent[0].token,'legacy-token');n.ws.events.message({data:JSON.stringify({type:'welcome',id:'old',room:'ABC',token:'legacy-token'})});
  n.connect('',c,'ws://test','new-id');n.ws.events.open();assert.equal(n.ws.sent[0].token,null);n.ws.events.message({data:JSON.stringify({type:'welcome',id:'new',room:'DEF',token:'new-token'})});
  n.connect('',c,'ws://test','legacy');n.ws.events.open();assert.equal(n.ws.sent[0].token,'legacy-token');
  n.connect('',c,'ws://test','new-id');n.ws.events.open();assert.equal(n.ws.sent[0].token,'new-token');
 }finally{n.disconnect();}
});
