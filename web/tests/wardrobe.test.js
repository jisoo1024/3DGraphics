import test from 'node:test';
import assert from 'node:assert/strict';
import {defaults,transact,inventoryItems,equipmentItems,validate,items} from '../shared/profile.js';
import {Rooms} from '../server/rooms.js';
import {DATA} from '../shared/world.js';
const hair='style_golden_spikes',eyes='style_violet_soft',a='style_rabbit_hood',b='style_mint_beanie',outfit='style_sailor_mint';
test('service selection is free after purchase and excluded from both bag and equipment',()=>{
 let p=defaults();p.meso=10000;for(const id of [hair,eyes,a,b,outfit])p=transact(p,'buy',id);
 const balance=p.meso;p=transact(p,'style',hair);p=transact(p,'style',eyes);
 assert.equal(p.meso,balance);assert.deepEqual(inventoryItems(p).map(i=>i.id),[a,b,outfit]);assert.deepEqual(equipmentItems(p),[]);
 assert.throws(()=>transact(p,'wear',hair));assert.throws(()=>transact(p,'style',a));
 p=transact(p,'reset-style','hair');assert.ok(p.owned.includes(hair));assert.equal(p.equipped.hair,undefined);
});
test('same-slot equipment swaps, idempotent wear, unequip and save restore preserve ownership',()=>{
 let p=defaults();p.meso=10000;for(const id of [a,b,outfit])p=transact(p,'buy',id);
 p=transact(p,'wear',a);p=transact(p,'wear',outfit);assert.ok(!inventoryItems(p).some(i=>i.id===a));
 p=transact(p,'wear',b);p=transact(p,'wear',b);assert.ok(inventoryItems(p).some(i=>i.id===a));assert.ok(!inventoryItems(p).some(i=>i.id===b));
 p=transact(p,'unequip',b);assert.equal(inventoryItems(p).filter(i=>i.id===b).length,1);
 assert.deepEqual(validate(p).equipped,p.equipped);assert.deepEqual(validate(p).owned,p.owned);
});
test('server enforces the correct building for services and allows gear changes on a course',()=>{
 const rooms=new Rooms(),s=rooms.join({name:'꾸미기검증'},{}),r=rooms.rooms.get(s.room);s.account.meso=10000;
 const moveTo=id=>r.world.players.get(s.id).pos=[...DATA.facilities.find(f=>f.id===id).pos];
 moveTo('shop');assert.throws(()=>rooms.trade(s,'buy',hair));rooms.trade(s,'buy',a);
 moveTo('salon');rooms.trade(s,'buy',hair);rooms.trade(s,'style',hair);assert.throws(()=>rooms.trade(s,'buy',eyes));
 const balance=s.account.meso;rooms.trade(s,'style',hair);assert.equal(s.account.meso,balance);
 rooms.transition(r,0);rooms.trade(s,'wear',a);rooms.trade(s,'unequip',a);assert.throws(()=>rooms.trade(s,'style',hair));
 assert.ok(s.account.owned.includes(a));assert.equal(s.account.equipped.hat,undefined);
});
