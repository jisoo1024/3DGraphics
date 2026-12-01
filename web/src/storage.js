import {defaults,validate} from '../shared/profile.js';
export class Storage{
 constructor(key='forest.web.single.v2'){this.key=key;this.notice='';}
 load(){try{const raw=localStorage.getItem(this.key);if(!raw)return defaults();try{return validate(JSON.parse(raw));}catch{localStorage.setItem(this.key+'.corrupt.'+Date.now(),raw);this.notice='손상된 저장을 백업하고 새로 시작합니다.';return defaults();}}catch{this.notice='브라우저 저장 공간에 접근할 수 없습니다.';return defaults();}}
 write(p){const next=validate(p);try{localStorage.setItem(this.key,JSON.stringify(next));return next;}catch{throw Error('저장 실패: 브라우저 저장 공간을 확인해 주세요. 변경은 적용하지 않았습니다.');}}
}
