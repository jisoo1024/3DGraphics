import {DATA} from '../shared/world.js';
import {inventoryItems,equipmentItems,itemShop,slotNames,serviceSlots} from '../shared/profile.js';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const wardrobeScreens=['shop','salon','clinic','inventory','equipment'];
export function showWardrobe(ui,screen){
 if(screen==='inventory'||screen==='equipment'){showEquipmentPopups(ui,screen);return;}
 const p=ui.game.profile,b=ui.button.bind(ui),inventory=screen==='inventory',equipment=screen==='equipment',service=screen==='salon'||screen==='clinic';
 const titles={shop:'이끼바늘 상점',salon:'미용실',clinic:'성형외과',inventory:'인벤토리 · I',equipment:'장비창 · U'};
 let list=inventory?inventoryItems(p):equipment?equipmentItems(p):DATA.items.filter(i=>itemShop(i)===screen);
 if(!inventory&&!equipment)list.sort((a,b)=>Number(a.shape==='pending')-Number(b.shape==='pending'));
 if(screen==='shop'&&ui.wardrobeFilter&&ui.wardrobeFilter!=='all')list=list.filter(i=>i.slot===ui.wardrobeFilter);
 const cards=list.map(i=>{
  const owned=p.owned.includes(i.id),active=p.equipped[i.slot]===i.id;
  const icon=i.model?`<img alt="${esc(i.name)}" src="/assets/models/character_items/reference_voxel_01/previews/icons/${i.id.replace(/^style_/,'')}.png">`:`<span class="wardrobe-placeholder" style="--item-color:${i.color}">◆</span>`;
  let action,label;
  if(inventory){action='wear';label='장착';}
  else if(equipment){action='unequip';label='해제';}
  else if(service){action=owned?'style':'buy';label=active?'선택 중':owned?'선택':'구매';}
  else{action=active?'equipment':owned?'inventory':'buy';label=active?'장비창 보기':owned?'인벤토리 보기':'구매';}
  const pending=i.shape==='pending';
  return `<article class="wardrobe-card" data-item-id="${esc(i.id)}" data-slot="${esc(i.slot)}">${icon}<div class="wardrobe-info"><strong>${esc(i.name)}</strong><small>${esc(slotNames[i.slot]||i.slot)}${!inventory&&!equipment?` · ${i.price.toLocaleString()} 메소`:''}</small><span>${pending?'모델 준비 중':active?'선택 중':owned?'보유 중':'미구매'}</span></div><button data-do="${action}" data-id="${esc(i.id)}" ${service&&active||pending?'disabled':''}>${label}</button></article>`;
 }).join('');
 const note=service?'한 번 구매하면 이 건물에서 다시 선택할 수 있습니다. 헤어·눈은 인벤토리에 들어가지 않습니다.':equipment?'해제하면 인벤토리로 돌아갑니다. 헤어·눈은 해당 건물에서 변경하세요.':'장착한 아이템은 장비창에만 표시됩니다. 같은 부위의 장비를 바꾸면 이전 장비는 인벤토리로 돌아갑니다.';
 const tabs=screen==='shop'?`<nav class="wardrobe-tabs">${b('전체','wardrobe-filter','all')}${b('모자','wardrobe-filter','hat')}${b('의상','wardrobe-filter','outfit')}</nav>`:'';
 const empty=equipment?'장착된 장비가 없습니다.':inventory?'보관 중인 아이템이 없습니다. 상점에서 구매해 보세요.':'해당 상품이 없습니다.';
 let actions=b('인벤토리 I','inventory')+b('장비창 U','equipment');
 if(service)actions=b('기본 외형으로','reset-style',screen==='salon'?'hair':'eyes');
 ui.show(titles[screen],`<div class="wardrobe-heading"><strong>${p.meso.toLocaleString()} 메소</strong><span>${list.length}개</span></div><p class="wardrobe-note">${note}</p>${tabs}<div class="wardrobe-grid" data-view="${screen}">${cards||`<p class="wardrobe-empty">${empty}</p>`}</div>`,actions+b('닫기','close'));
}

function itemIcon(i){return i.model?`<img draggable="false" alt="${esc(i.name)}" src="/assets/models/character_items/reference_voxel_01/previews/icons/${i.id.replace(/^style_/,'')}.png">`:`<span style="color:${i.color}">◆</span>`;}
export function showEquipmentPopups(ui,screen){
 const p=ui.game.profile;
 const cell=(item,slot)=>`<div class="item-cell ${item?'occupied':''}" data-slot="${slot||item?.slot||''}" ${item?`tabindex="0" draggable="true" data-item="${esc(item.id)}" title="${esc(item.name)} · ${esc(slotNames[item.slot])}" aria-label="${esc(item.name)} · ${esc(slotNames[item.slot])}"`:''}>${item?itemIcon(item):`<span class="empty-slot">${slot?esc(slotNames[slot]):''}</span>`}</div>`;
 const equipped=equipmentItems(p),bag=inventoryItems(p),slots=['hat','outfit','back','color'];
 const title=(name,view)=>`<header class="item-window-title"><strong>${name}</strong><span>${view==='inventory'?'I':'U'}</span><button data-do="close" aria-label="닫기">×</button></header>`;
 const gear=`<section class="item-popup gear-popup" data-view="equipment" aria-label="장비창">${title('EQUIPMENT · 장비','equipment')}<div class="gear-layout">${slots.map(slot=>`<div class="gear-slot"><small>${esc(slotNames[slot])}</small>${cell(equipped.find(i=>i.slot===slot),slot)}</div>`).join('')}<div class="gear-center"><span>✦</span><strong>${esc(p.character?.nickname||'모험가')}</strong><small>장착한 장비</small></div></div><footer>더블클릭으로 해제<br>인벤토리로 끌어서 해제</footer></section>`;
 const inv=`<section class="item-popup bag-popup" data-view="inventory" aria-label="인벤토리">${title('INVENTORY · 인벤토리','inventory')}<nav class="bag-tab">장비 <span>${bag.length}개</span></nav><div class="bag-slots">${Array.from({length:Math.max(32,Math.ceil(bag.length/4)*4)},(_,i)=>cell(bag[i])).join('')}</div><footer><strong>${p.meso.toLocaleString()} 메소</strong><small>더블클릭 또는 장비창으로 드래그하여 장착</small></footer></section>`;
 document.exitPointerLock?.();ui.game.input?.clear();ui.overlay.hidden=false;
 ui.overlay.classList.add('item-popup-overlay');
 ui.overlay.innerHTML=`<div class="item-popup-pair">${gear}${inv}</div><div class="item-tooltip" role="tooltip" hidden></div>`;
 const tooltip=ui.overlay.querySelector('.item-tooltip');let drag=null;
 const transfer=async(action,id)=>{try{await ui.game.trade(action,id);if(!ui.game.online)showEquipmentPopups(ui,screen);}catch(e){ui.toast(e.message);}};
 for(const panel of ui.overlay.querySelectorAll('.item-popup')){
  const saved=ui.itemWindowPositions?.[panel.dataset.view];
  if(saved){panel.style.position='fixed';panel.style.left=Math.max(0,Math.min(innerWidth-panel.offsetWidth,saved.x))+'px';panel.style.top=Math.max(0,Math.min(innerHeight-panel.offsetHeight,saved.y))+'px';}
  panel.addEventListener('dblclick',e=>{const item=e.target.closest('[data-item]');if(item)transfer(panel.dataset.view==='inventory'?'wear':'unequip',item.dataset.item);});
  panel.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.dataset.item)transfer(panel.dataset.view==='inventory'?'wear':'unequip',e.target.dataset.item);});
  panel.addEventListener('dragstart',e=>{const item=e.target.closest('[data-item]');if(!item)return;drag={id:item.dataset.item,slot:item.dataset.slot,view:panel.dataset.view};e.dataTransfer.setData('text/plain',drag.id);e.dataTransfer.effectAllowed='move';tooltip.hidden=true;});
  const accepts=e=>drag&&drag.view!==panel.dataset.view&&(panel.dataset.view==='inventory'||!e.target.closest('.item-cell')?.dataset.slot||e.target.closest('.item-cell').dataset.slot===drag.slot);
  panel.addEventListener('dragover',e=>{if(accepts(e)){e.preventDefault();e.dataTransfer.dropEffect='move';panel.classList.add('drop-ready');}});
  panel.addEventListener('dragleave',e=>{if(!panel.contains(e.relatedTarget))panel.classList.remove('drop-ready');});
  panel.addEventListener('drop',e=>{e.preventDefault();panel.classList.remove('drop-ready');if(accepts(e))transfer(panel.dataset.view==='equipment'?'wear':'unequip',drag.id);drag=null;});
  panel.addEventListener('dragend',()=>{drag=null;ui.overlay.querySelectorAll('.drop-ready').forEach(el=>el.classList.remove('drop-ready'));});
  panel.addEventListener('pointermove',e=>{const item=e.target.closest('[data-item]');tooltip.hidden=!item||!!drag;if(item){tooltip.textContent=item.title;tooltip.style.left=Math.min(innerWidth-220,e.clientX+14)+'px';tooltip.style.top=Math.min(innerHeight-60,e.clientY+16)+'px';}});
  panel.addEventListener('pointerleave',()=>tooltip.hidden=true);
  const header=panel.querySelector('header');
  header.addEventListener('pointerdown',e=>{if(e.target.closest('button'))return;const r=panel.getBoundingClientRect(),x=e.clientX-r.x,y=e.clientY-r.y;header.setPointerCapture(e.pointerId);panel.style.position='fixed';panel.style.left=r.x+'px';panel.style.top=r.y+'px';panel.style.margin='0';header.onpointermove=ev=>{panel.style.left=Math.max(0,Math.min(innerWidth-r.width,ev.clientX-x))+'px';panel.style.top=Math.max(0,Math.min(innerHeight-r.height,ev.clientY-y))+'px';};header.onpointerup=()=>{header.onpointermove=null;const pos=panel.getBoundingClientRect();ui.itemWindowPositions??={};ui.itemWindowPositions[panel.dataset.view]={x:pos.x,y:pos.y};};});
 }
}
