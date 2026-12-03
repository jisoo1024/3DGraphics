import {defaults,validate} from '../shared/profile.js';
import {roster,selectedProfile} from '../shared/roster.js';
export class Storage{
 loadRoster(){
  let raw;try{raw=localStorage.getItem(this.key);}catch{this.notice='브라우저 저장 공간에 접근할 수 없습니다.';return roster(null);}
  if(!raw)return roster(null);
  let parsed;try{parsed=JSON.parse(raw);if(!parsed||typeof parsed!=='object'||![1,2,3].includes(parsed.version))throw Error('version');}
  catch{try{localStorage.setItem(this.key+'.corrupt.'+Date.now(),raw);}catch{}this.notice='손상된 저장을 백업하고 새로 시작합니다.';return roster(null);}
  const next=roster(parsed);if(parsed.version!==3){try{localStorage.setItem(this.key+'.before-roster',raw);this.writeRoster(next);}catch{this.notice='저장 형식 이전을 저장하지 못했습니다. 원본은 유지되며 변경 시 다시 저장합니다.';}}
  return next;
 }
 writeRoster(value){const next=roster(value);try{localStorage.setItem(this.key,JSON.stringify(next));return next;}catch{throw Error('저장 실패: 변경은 적용하지 않았습니다.');}}
 constructor(key='forest.web.single.v2'){this.key=key;this.notice='';}
 load(){try{const raw=localStorage.getItem(this.key);if(!raw)return defaults();try{const value=JSON.parse(raw);return value.version===3?selectedProfile(roster(value)):validate(value);}catch{localStorage.setItem(this.key+'.corrupt.'+Date.now(),raw);this.notice='손상된 저장을 백업하고 새로 시작합니다.';return defaults();}}catch{this.notice='브라우저 저장 공간에 접근할 수 없습니다.';return defaults();}}
 write(p){const next=validate(p);try{localStorage.setItem(this.key,JSON.stringify(next));return next;}catch{throw Error('저장 실패: 브라우저 저장 공간을 확인해 주세요. 변경은 적용하지 않았습니다.');}}
}
