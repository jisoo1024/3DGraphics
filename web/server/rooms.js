import {randomBytes,randomUUID} from 'node:crypto';
import {World,DATA,DT,rewardFor} from '../shared/world.js';
import {defaults,nickname,appearance,transact,items,itemShop} from '../shared/profile.js';
export const neutral=()=>({move:[0,0],jump:false,crouch:false,climb:0,grab:false});
export function cleanInput(v){if(!v||!Array.isArray(v.move)||v.move.length!==2||v.move.some(x=>!Number.isFinite(x))||!Number.isFinite(v.climb??0))throw Error('잘못된 입력');const len=Math.max(1,Math.hypot(...v.move));return {move:v.move.map(x=>x/len),jump:!!v.jump,crouch:!!v.crouch,climb:Math.max(-1,Math.min(1,v.climb||0)),grab:!!v.grab,portal:!!v.portal,interact:!!v.interact};}
export class Rooms{
 constructor(store={accounts:{},receipts:{}},persist=()=>{}){this.store=store;this.persist=persist;this.rooms=new Map();this.sessions=new Map();}
 account(token,name,look){if(token&&this.store.accounts[token])return [token,this.store.accounts[token]];const p=defaults();p.character={nickname:nickname(name),appearance:appearance(look)};token=randomBytes(32).toString('hex');this.store.accounts[token]=p;this.persist();return [token,p];}
 join({room,token,name,appearance:look},socket){let account;[token,account]=this.account(token,name,look);let session=this.sessions.get(token);if(session?.socket&&session.socket!==socket)session.socket.close(4001,'다른 창에서 접속했습니다.');if(session&&session.room===room&&this.rooms.has(room)){session.socket=socket;session.disconnectedAt=null;session.queue=[];session.input=neutral();return session;}
  if(session)this.leave(session,true);if(!room){do{room=randomBytes(3).toString('hex').toUpperCase();}while(this.rooms.has(room));this.rooms.set(room,{code:room,index:-1,world:new World(DATA.village),members:new Map(),run:null,elapsed:0,completed:false});}const r=this.rooms.get(room);if(!r)throw Error('방을 찾을 수 없습니다.');if(r.members.size>=8)throw Error('방이 가득 찼습니다.');if(r.index!==-1)throw Error('진행 중인 방에는 새로 참가할 수 없습니다.');session={id:randomUUID(),token,account,room,socket,queue:[],input:neutral(),lastSeen:0,ack:0,received:0,disconnectedAt:null,eligible:null};r.members.set(session.id,session);r.world.add(session.id);this.sessions.set(token,session);return session;
 }
 leave(s,immediate=false){s.socket=null;s.queue=[];s.input=neutral();if(!immediate){s.disconnectedAt=Date.now();return;}const r=this.rooms.get(s.room);if(r){r.members.delete(s.id);r.world.players.delete(s.id);if(!r.members.size)this.rooms.delete(s.room);}this.sessions.delete(s.token);}
 input(s,msg){if(!Number.isSafeInteger(msg.seq)||msg.seq<=s.received)return;if(s.queue.length>=120)throw Error('입력 대기열 초과');const input=cleanInput(msg.input);s.received=msg.seq;s.queue.push({seq:msg.seq,input});}
 chat(s,value,now=Date.now()){
  const room=this.rooms.get(s.room);
  if(!room||room.members.get(s.id)!==s||!s.socket)throw Error('방에 접속한 뒤 채팅해 주세요.');
  if(typeof value!=='string')throw Error('채팅 메시지가 올바르지 않습니다.');
  const text=value.normalize('NFC').replace(/[\u0000-\u001f\u007f]/g,' ').trim();
  if(!text)return;
  if([...text].length>200)throw Error('채팅은 200자까지 입력할 수 있어요.');
  s.chatTimes=(s.chatTimes||[]).filter(time=>now-time<5000);
  if(s.chatTimes.length>=5)throw Error('채팅을 너무 빠르게 보내고 있어요. 잠시 후 다시 보내 주세요.');
  s.chatTimes.push(now);
  const message={type:'chat',id:randomUUID(),senderId:s.id,nickname:s.account.character.nickname,text,time:now};
  const packet=JSON.stringify(message);
  for(const member of room.members.values())if(member.socket?.readyState===1&&(member.socket.bufferedAmount||0)<1024*1024)member.socket.send(packet);
  return message;
 }
 start(s){const r=this.rooms.get(s.room);if(!r||r.index!==-1)throw Error('마을에서 시작해 주세요.');const p=r.world.players.get(s.id),f=DATA.facilities.find(f=>f.id==='challenge');if(Math.hypot(...p.pos.map((x,i)=>x-f.pos[i]))>f.radius)throw Error('숲 입구 가까이에서 시작해 주세요.');if([...r.members.values()].some(s=>!s.socket))throw Error('재접속 대기 중인 참가자가 있습니다.');r.run=randomUUID();r.elapsed=0;r.completed=false;for(const s of r.members.values())s.eligible=r.run;this.transition(r,0);}
 transition(r,index){r.index=index;r.world=new World(index===-1?DATA.village:DATA.stages[index]);for(const [id,s]of r.members){r.world.add(id);s.queue=[];s.input=neutral();s.ack=s.received;}r.epoch=(r.epoch||0)+1;}
 trade(s,action,id){
  const r=this.rooms.get(s.room),p=r?.world.players.get(s.id);
  if(!p)throw Error('캐릭터를 찾을 수 없습니다.');
  if(!['wear','unequip'].includes(action)){
   if(r.index!==-1)throw Error('마을에서 이용해 주세요.');
   const facilityId=action==='rename'?'rename':action==='reset-style'?(id==='hair'?'salon':'clinic'):items[id]?itemShop(items[id]):null;
   const facility=DATA.facilities.find(f=>f.id===facilityId);
   if(!facility||Math.hypot(...p.pos.map((x,i)=>x-facility.pos[i]))>facility.radius)throw Error('해당 시설 가까이에서 이용해 주세요.');
  }
  const next=transact(s.account,action,id),previous=s.account;this.store.accounts[s.token]=next;
  try{this.persist();}catch(e){this.store.accounts[s.token]=previous;throw e;}s.account=next;
 }
 tick(){for(const r of this.rooms.values()){
   for(const s of [...r.members.values()])if(s.disconnectedAt&&Date.now()-s.disconnectedAt>30000)this.leave(s,true);
   if(!r.members.size)continue;const inputs=new Map();for(const [id,s]of r.members){const item=s.queue.shift();if(item){s.input=item.input;s.ack=item.seq;s.lastSeen=Date.now();}else if(Date.now()-s.lastSeen>200)s.input=neutral();inputs.set(id,s.socket?s.input:neutral());}
   if(!r.completed){r.world.step(inputs);for(const s of r.members.values())s.input={...s.input,grab:false,portal:false,interact:false};if(r.index>=0)r.elapsed+=DT;
    const active=[...r.members.values()].filter(s=>s.socket);if(r.index>=0&&active.length&&active.every(s=>r.world.players.get(s.id)?.finished)){
     if(r.index===0)this.transition(r,1);else{const reward=rewardFor(r.elapsed);let paid=true;for(const s of r.members.values()){if(!s.socket||s.eligible!==r.run||!r.world.players.get(s.id)?.finished)continue;const key=r.run+':'+s.token;if(this.store.receipts[key])continue;const next=structuredClone(s.account);next.meso+=reward;next.best_time=next.best_time===null?r.elapsed:Math.min(next.best_time,r.elapsed);const prev=s.account;this.store.accounts[s.token]=next;this.store.receipts[key]={reward,time:r.elapsed};try{this.persist();s.account=next;}catch{this.store.accounts[s.token]=prev;delete this.store.receipts[key];paid=false;}}if(paid){r.completed=true;r.reward=reward;}}
    }
   }
  }}
 snapshot(r,s){return {type:'state',room:r.code,epoch:r.epoch||0,index:r.index,elapsed:r.elapsed,completed:r.completed,reward:this.store.receipts[r.run+':'+s.token]?.reward||0,id:s.id,ack:s.ack,world:r.world.snapshot(),members:[...r.members.values()].map(m=>({id:m.id,character:m.account.character,equipped:m.account.equipped,connected:!!m.socket})),profile:s.account};}
}
