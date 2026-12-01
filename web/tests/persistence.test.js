import test from 'node:test';
import assert from 'node:assert/strict';
import {serve} from '../server/index.js';
import {mkdtempSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
test('server restart retains authoritative wallet, appearance, purchases and receipt ledger',async()=>{const dataDir=mkdtempSync(join(tmpdir(),'forest-persist-')),a=serve({port:0,dataDir});await new Promise(r=>a.server.on('listening',r));const s=a.rooms.join({name:'영구저장',appearance:{hair:'silver'}},{});s.account.meso=321;s.account.owned=['hat_leaf'];s.account.equipped={hat:'hat_leaf'};a.rooms.store.receipts['old-run:'+s.token]={reward:321,time:200};a.rooms.persist();await a.close();const b=serve({port:0,dataDir});await new Promise(r=>b.server.on('listening',r));try{const restored=b.rooms.join({token:s.token},{});assert.equal(restored.account.meso,321);assert.equal(restored.account.character.appearance.hair,'silver');assert.equal(restored.account.equipped.hat,'hat_leaf');assert.equal(b.rooms.store.receipts['old-run:'+s.token].reward,321);assert.notEqual(restored.room,s.room);}finally{await b.close();}});
