// Fixed orthographic projection of world-space cuboids, cached between stage changes.
export const DOT_COLORS={self:'#b6f56a',npc:'#cfadff',other:'#ff6464',portal:'#589bff',monkey:'#ffe16a'};
export const iso=([x,y,z])=>[(x-z)*Math.SQRT1_2,(x+z)/Math.sqrt(6)-y*Math.sqrt(2/3)];
const corners=b=>[b.lo[0],b.hi[0]].flatMap(x=>[b.lo[1],b.hi[1]].flatMap(y=>[b.lo[2],b.hi[2]].map(z=>[x,y,z])));
const ropeTop=r=>Math.max(r.top+1.4,r.anchor_height??r.top);
export function mapGeometry(stage,facilities=[]){
 const boxes=stage.boxes.filter(b=>!b.name.startsWith('collision:')&&(stage.kind==='town'||b.name!=='Forest floor'));
 const points=boxes.flatMap(corners);
 for(const r of stage.ropes||[])points.push([r.x,r.bottom,r.z],[r.x,ropeTop(r),r.z]);
 points.push(stage.spawn,...corners(stage.goal),...(stage.monkeys||[]).map(m=>m.pos));
 if(stage.kind==='town')points.push(...facilities.map(f=>f.pos));
 // Reserve headroom for jumps without making the camera follow moving actors.
 points.push(...(stage.route||[]).map(p=>[p[0],p[1]+3,p[2]]));
 const projected=points.map(iso),lo=[0,1].map(i=>Math.min(...projected.map(p=>p[i]))),hi=[0,1].map(i=>Math.max(...projected.map(p=>p[i])));
 return {boxes,lo,hi};
}
export function fitMap(geometry,width,height){
 const {lo,hi}=geometry,pad=10,scale=Math.min((width-pad*2)/Math.max(1,hi[0]-lo[0]),(height-pad*2)/Math.max(1,hi[1]-lo[1]));
 return {scale,project:p=>{const q=iso(p);return [width/2+(q[0]-(lo[0]+hi[0])/2)*scale,height/2+(q[1]-(lo[1]+hi[1])/2)*scale];}};
}
export class Minimap{
 constructor(facilities){
  this.facilities=facilities;this.panel=document.createElement('section');this.panel.id='minimap';this.panel.hidden=true;
  this.panel.innerHTML='<button type="button" aria-expanded="true" aria-label="미니맵 접기/펼치기"><span></span><b>−</b></button><canvas aria-label="고정 사선 3D 미니맵: 나 연두, NPC 연보라, 다른 플레이어 빨강, 포탈 파랑, 원숭이 노랑"></canvas>';
  document.body.append(this.panel);this.canvas=this.panel.querySelector('canvas');this.ctx=this.canvas.getContext('2d');this.cache=document.createElement('canvas');
  this.panel.querySelector('button').onclick=()=>{this.folded=!this.folded;this.canvas.hidden=this.folded;this.panel.querySelector('button').setAttribute('aria-expanded',String(!this.folded));this.panel.querySelector('b').textContent=this.folded?'+':'−';};
 }
 hide(){this.panel.hidden=true;}
 rebuild(stage,width,height){
  this.stage=stage;this.canvas.width=this.cache.width=width;this.canvas.height=this.cache.height=height;
  this.geometry=mapGeometry(stage,this.facilities);this.transform=fitMap(this.geometry,width,height);const project=this.transform.project,c=this.cache.getContext('2d');
  c.fillStyle='#222b30';c.fillRect(0,0,width,height);
  const faces=[];
  for(const b of this.geometry.boxes){const [x,y,z]=b.lo,[X,Y,Z]=b.hi;
   for(const [vertices,color]of [ [[[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],'#526d68'], [[[X,y,z],[X,y,Z],[X,Y,Z],[X,Y,z]],'#698c7a'], [[[x,Y,z],[X,Y,z],[X,Y,Z],[x,Y,Z]],'#aac49a'] ])faces.push({vertices,color,depth:vertices.reduce((s,p)=>s+p[0]+p[1]+p[2],0)/4});
  }
  faces.sort((a,b)=>a.depth-b.depth);
  for(const f of faces){c.beginPath();f.vertices.forEach((v,i)=>{const p=project(v);i?c.lineTo(...p):c.moveTo(...p);});c.closePath();c.fillStyle=f.color;c.fill();c.strokeStyle='#314d45';c.lineWidth=.65;c.stroke();}
  // Ropes overlay the small blocks so their full climb connection stays legible.
  c.strokeStyle='#f1d29c';c.lineWidth=1.5;
  for(const r of stage.ropes||[]){c.beginPath();c.moveTo(...project([r.x,r.bottom,r.z]));c.lineTo(...project([r.x,ropeTop(r),r.z]));c.stroke();}
  this.panel.querySelector('span').textContent=stage.name;
 }
 draw(world,localId,remotes={}){
  this.panel.hidden=false;if(this.folded)return;
  const width=this.canvas.clientWidth||230,height=this.canvas.clientHeight||164;
  if(this.stage!==world.stage||this.canvas.width!==width||this.canvas.height!==height)this.rebuild(world.stage,width,height);
  const c=this.ctx;c.drawImage(this.cache,0,0);this.markers=[];
  const dot=(pos,type)=>{const q=this.transform.project(pos),x=Math.max(4,Math.min(width-5,Math.round(q[0]))),y=Math.max(4,Math.min(height-5,Math.round(q[1])));this.markers.push({type,pos:[...pos],screen:[x,y]});
   // Seven-pixel stepped circle, dark one-pixel silhouette. No depth test.
   for(const [dy,n]of [[-4,3],[-3,5],[-2,7],[-1,9],[0,9],[1,9],[2,7],[3,5],[4,3]]){c.fillStyle='#17262d';c.fillRect(x-(n-1)/2,y+dy,n,1);}
   for(const [dy,n]of [[-3,3],[-2,5],[-1,7],[0,7],[1,7],[2,5],[3,3]]){c.fillStyle=DOT_COLORS[type];c.fillRect(x-(n-1)/2,y+dy,n,1);}
  };
  if(world.stage.kind==='town')for(const f of this.facilities)if(f.action!=='start')dot(f.pos,'npc');
  const g=world.stage.goal;if(g.name==='Portal')dot(g.lo.map((v,i)=>(v+g.hi[i])/2),'portal');
  if(world.stage.kind==='town')for(const f of this.facilities)if(f.action==='start')dot(f.pos,'portal');
  for(const m of world.stage.monkeys||[])dot(m.pos,'monkey');
  for(const [id,p]of world.players)if(id!==localId)dot((remotes[id]||p).pos,'other');
  const player=world.players.get(localId);if(player)dot(player.pos,'self');
 }
 dispose(){this.panel.remove();}
}
