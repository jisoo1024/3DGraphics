import test from 'node:test';
import assert from 'node:assert/strict';
import {Storage} from '../src/storage.js';
import {defaults,transact} from '../shared/profile.js';
test('local storage migration/restore, corruption backup, save failure prevents commit',()=>{const data=new Map();globalThis.localStorage={getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)};const s=new Storage('test'),p=defaults();p.character={nickname:'저장확인',appearance:{hair:'silver'}};p.meso=700;const bought=transact(p,'buy','hat_leaf');s.write(bought);const loaded=s.load();assert.equal(loaded.meso,600);assert.equal(loaded.character.appearance.hair,'silver');assert.ok(loaded.owned.includes('hat_leaf'));data.set('test','{broken');assert.equal(s.load().meso,0);assert.ok([...data.keys()].some(k=>k.startsWith('test.corrupt.')));globalThis.localStorage.setItem=()=>{throw Error('quota');};assert.throws(()=>s.write(transact(p,'buy','hat_crown')));assert.equal(p.meso,700);assert.equal(p.owned.length,0);});
