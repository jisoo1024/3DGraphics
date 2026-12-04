import DATA from './course.json' with {type:'json'};
export const items=Object.fromEntries(DATA.items.map(i=>[i.id,i]));
export const serviceSlots=new Set(['hair','eyes']);
export const slotNames={hat:'모자',outfit:'의상',back:'등 장식',cape:'망토',color:'색상',hair:'헤어',eyes:'눈'};
export const itemShop=item=>item.shop||(item.slot==='hair'?'salon':item.slot==='eyes'?'clinic':'shop');
export const inventoryItems=p=>p.owned.map(id=>items[id]).filter(i=>i&&!serviceSlots.has(i.slot)&&p.equipped[i.slot]!==i.id);
export const equipmentItems=p=>Object.values(p.equipped).map(id=>items[id]).filter(i=>i&&!serviceSlots.has(i.slot));
export function nickname(v){const n=typeof v==='string'?v.normalize('NFC').trim():'';if(!n)throw Error('닉네임을 입력해 주세요.');if([...n].length<2||[...n].length>12)throw Error('닉네임은 2~12자로 입력해 주세요.');if(!/^[가-힣A-Za-z0-9]+$/.test(n))throw Error('완성된 한글·영문·숫자만 사용할 수 있습니다.');return n;}
export function appearance(value={}){return Object.fromEntries(Object.entries(DATA.appearance).map(([k,opts])=>[k,opts.some(o=>o.id===value[k])?value[k]:opts[0].id]));}
export function defaults(){return {version:2,character:null,meso:0,owned:[],equipped:{},best_time:null,options:{bgm:.35,sfx:.65,sensitivity:1,shadows:true},receipts:[]};}
export function validate(v){const p=defaults();if(!v||typeof v!=='object')return p;if(v.character){try{p.character={nickname:nickname(v.character.nickname),appearance:appearance(v.character.appearance)};}catch{}}p.meso=Number.isSafeInteger(v.meso)&&v.meso>=0?v.meso:0;p.owned=[...new Set((Array.isArray(v.owned)?v.owned:[]).filter(id=>items[id]))];for(const [slot,id]of Object.entries(v.equipped||{}))if(p.owned.includes(id)&&items[id].slot===slot)p.equipped[slot]=id;if(Number.isFinite(v.best_time)&&v.best_time>0)p.best_time=v.best_time;for(const k of ['bgm','sfx','sensitivity'])if(Number.isFinite(v.options?.[k]))p.options[k]=Math.max(k==='sensitivity'?.2:0,Math.min(k==='sensitivity'?3:1,v.options[k]));if(typeof v.options?.shadows==='boolean')p.options.shadows=v.options.shadows;p.receipts=Array.isArray(v.receipts)?v.receipts.filter(v=>typeof v==='string').slice(-500):[];return p;}
export function transact(profile,action,id){const p=structuredClone(profile);
 if(['wear','style','unequip'].includes(action)){
  const item=items[id];if(!item||!p.owned.includes(id))throw Error('먼저 구매해 주세요.');
  if(action==='style'&&!serviceSlots.has(item.slot)||action!=='style'&&serviceSlots.has(item.slot))throw Error('헤어와 눈은 해당 건물에서 선택해 주세요.');
  if(action==='unequip'){if(p.equipped[item.slot]!==id)throw Error('장착 중인 아이템이 아닙니다.');delete p.equipped[item.slot];}
  else p.equipped[item.slot]=id;
  return p;
 }
 if(action==='reset-style'){if(!serviceSlots.has(id))throw Error('잘못된 부위입니다.');delete p.equipped[id];return p;}
if(action==='buy'){const item=items[id];if(!item)throw Error('없는 아이템입니다.');if(p.owned.includes(id))throw Error('이미 보유하고 있습니다.');if(p.meso<item.price)throw Error('메소가 부족합니다.');p.meso-=item.price;p.owned.push(id);}else if(action==='equip'){const item=items[id];if(!item||!p.owned.includes(id))throw Error('먼저 구매해 주세요.');if(p.equipped[item.slot]===id)delete p.equipped[item.slot];else p.equipped[item.slot]=id;}else if(action==='rename'){const n=nickname(id);if(n===p.character.nickname)throw Error('같은 이름입니다.');if(p.meso<1500)throw Error('1,500 메소가 필요합니다.');p.meso-=1500;p.character.nickname=n;}else throw Error('잘못된 거래입니다.');return p;}
