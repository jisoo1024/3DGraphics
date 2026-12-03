import {defaults,validate,nickname,appearance} from './profile.js';
const record=p=>{const {options,version,...data}=validate(p);return data;};
export function roster(value){
 if(value?.version!==3){const p=validate(value);return {version:3,characters:p.character?[{id:'legacy',...record(p)}]:[],selected_id:p.character?'legacy':null,options:p.options,legacy:p.character?null:record(p)};}
 const options=validate({options:value.options}).options,ids=new Set(),characters=[];
 for(const item of Array.isArray(value.characters)?value.characters:[]){if(!item||typeof item.id!=='string'||!item.id||ids.has(item.id))continue;const p=validate(item);if(!p.character)continue;ids.add(item.id);characters.push({id:item.id,...record(p)});}
 return {version:3,characters,selected_id:ids.has(value.selected_id)?value.selected_id:characters[0]?.id??null,options,legacy:value.legacy?record(value.legacy):null};
}
export function selectedProfile(r){return validate({...r.characters.find(c=>c.id===r.selected_id)||r.legacy||{},options:r.options});}
export function updateProfile(r,p){const next=structuredClone(r);next.options=validate(p).options;const i=next.characters.findIndex(c=>c.id===next.selected_id);if(i>=0)next.characters[i]={id:next.selected_id,...record(p)};else next.legacy=record(p);return roster(next);}
export function addCharacter(r,name,look,id=crypto.randomUUID()){
 const next=structuredClone(r),p=validate({...next.legacy,character:{nickname:nickname(name),appearance:appearance(look)}});
 if(next.characters.some(c=>c.id===id))throw Error('캐릭터 식별자가 중복되었습니다.');
 next.characters.push({id,...record(p)});next.selected_id=id;next.legacy=null;return roster(next);
}
export function selectCharacter(r,id){if(!r.characters.some(c=>c.id===id))throw Error('캐릭터를 선택해 주세요.');return {...structuredClone(r),selected_id:id};}
export function deleteCharacter(r,id){if(!r.characters.some(c=>c.id===id))throw Error('삭제할 캐릭터가 없습니다.');const next=structuredClone(r);next.characters=next.characters.filter(c=>c.id!==id);if(next.selected_id===id)next.selected_id=next.characters[0]?.id??null;return roster(next);}
