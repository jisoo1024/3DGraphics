import * as T from 'three';
import {Actor} from './assets.js';
import {DATA,World} from '../shared/world.js';
import {spikeState,spikeBounds} from '../shared/physics.js';
import {SelectionView} from './selection.js';
import {Minimap} from './minimap.js';
import {updateTreeVisibility} from './tree-visibility.js';
export class Renderer{
 drawSelection(roster,page,dt){this.minimap.hide();this.selectionView??=new SelectionView(this.assets);this.selectionView.draw(this.renderer,roster,page,dt);}
 constructor(canvas,assets,camera){this.minimap=new Minimap(DATA.facilities);this.assets=assets;this.camera=camera;this.renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});this.renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));this.renderer.outputColorSpace=T.SRGBColorSpace;this.renderer.shadowMap.enabled=true;this.renderer.shadowMap.type=T.PCFSoftShadowMap;this.renderer.toneMapping=T.ACESFilmicToneMapping;this.renderer.toneMappingExposure=1.2;this.scene=new T.Scene();this.scene.background=new T.Color('#243e39');this.scene.fog=new T.FogExp2('#243e39',.018);this.scene.add(new T.HemisphereLight('#d9efdf','#534c31',2));this.sun=new T.DirectionalLight('#fff3cd',2.5);this.sun.position.set(-10,25,15);this.sun.castShadow=true;this.sun.shadow.mapSize.set(2048,2048);Object.assign(this.sun.shadow.camera,{left:-18,right:18,top:18,bottom:-18,near:1,far:70});this.sun.shadow.bias=-.0003;this.sun.shadow.normalBias=.025;this.scene.add(this.sun,this.sun.target);this.stageGroup=new T.Group();this.scene.add(this.stageGroup);this.actors=new Map();this.labels=[];this.staticBatches=[];this.resize=()=>{this.renderer.setSize(innerWidth,innerHeight);camera.camera.aspect=innerWidth/innerHeight;camera.camera.updateProjectionMatrix();};window.addEventListener('resize',this.resize);this.resize();this.labelLayer=document.querySelector('#labels');this.debugGroup=new T.Group();this.scene.add(this.debugGroup);}
 async prewarm(){
  // Hidden hazards otherwise compile their shader at the first attack mid-play.
  // Include invisible prototypes and the actual scene, with its lights and fog.
  const prototypes=new T.Group();
  for(const role of this.assets.cache.keys())prototypes.add(this.assets.model(role));
  await this.renderer.compileAsync(prototypes,this.camera.camera,this.scene);
  await this.renderer.compileAsync(this.scene,this.camera.camera);
 }
 batch(objects){
  const buckets=new Map();this.viewTrees=[];const groups=new Map();
  for(const object of objects){object.updateMatrixWorld(true);
   const groupId=object.userData.fadeTree;
   if(groupId!==undefined){const box=new T.Box3().setFromObject(object);if(!groups.has(groupId))groups.set(groupId,{box:new T.Box3(),meshes:[]});groups.get(groupId).box.union(box);}
   object.traverse(o=>{
   if(!o.isMesh)return;
   // A scene-wide bounding sphere kept every floor tile/tree instance visible
   // if any one instance intersected a camera. Cull the same geometry in cells.
   const p=o.matrixWorld.elements,cell=object.userData.spatialFloor?`${Math.floor(p[12]/16)},${Math.floor(p[14]/16)}`:'global';
   const key=o.geometry.uuid+':'+(Array.isArray(o.material)?o.material.map(m=>m.uuid).join(','):o.material.uuid)+':'+cell+':'+(groupId??'solid');
   if(!buckets.has(key))buckets.set(key,{geometry:o.geometry,material:o.material,groupId,matrices:[]});
   buckets.get(key).matrices.push(o.matrixWorld.clone());
  });}
  for(const {geometry,material,matrices,groupId}of buckets.values()){
   const mesh=new T.InstancedMesh(geometry,groupId!==undefined?material.clone():material,matrices.length);
   if(groupId!==undefined){groups.get(groupId).meshes.push(mesh);this.fadeMaterials.push(mesh.material);}
   for(let i=0;i<matrices.length;i++)mesh.setMatrixAt(i,matrices[i]);
   mesh.castShadow=mesh.receiveShadow=true;mesh.computeBoundingSphere();
   this.stageGroup.add(mesh);mesh.updateMatrixWorld(true);
   mesh.matrixAutoUpdate=false;mesh.matrixWorldAutoUpdate=false;this.staticBatches.push(mesh);
  }
  this.viewTrees=[...groups.values()].map(g=>({...g,lo:g.box.min.toArray(),hi:g.box.max.toArray()}));
 }
 label(text,pos){const el=document.createElement('span');el.className='world-label';el.textContent=text;this.labelLayer.append(el);this.labels.push({el,pos:new T.Vector3(...pos)});return el;}
 say(id,text,now=performance.now()){
  this.speech??=new Map();
  for(const [key,message] of this.speech)if(message.expires<=now)this.speech.delete(key);
  this.speech.set(id,{text,expires:now+Math.max(5000,Math.min(12000,3000+[...text].length*50))});
 }
 clearSpeech(){this.speech?.clear();for(const actor of this.actors.values())if(actor.speechLabel){const l=this.labels.find(l=>l.el===actor.speechLabel);if(l)l.active=false;}}
 updateSpeech(id,view,actor){
  const message=this.speech?.get(id),active=message&&message.expires>performance.now();
  if(!active&&message)this.speech.delete(id);
  if(active&&!actor.speechLabel){actor.speechLabel=this.label('',[0,0,0]);actor.speechLabel.classList.add('speech-bubble');}
  if(!actor.speechLabel)return;
  const label=this.labels.find(l=>l.el===actor.speechLabel);label.active=!!active;
  if(active){if(actor.speechLabel.textContent!==message.text)actor.speechLabel.textContent=message.text;label.pos.set(view.pos[0],view.pos[1]+view.body_height+.8,view.pos[2]);}
  // World position is projected through this viewer's camera each frame. The
  // DOM bubble stays front-facing even when viewers orbit in opposite directions.
 }
 updateDamage(view,actor){
  if(!actor.damageLabel&&view.last_damage){actor.damageLabel=this.label('',[0,0,0]);actor.damageLabel.classList.add('damage-number');}
  if(!actor.damageLabel)return;
  const label=this.labels.find(l=>l.el===actor.damageLabel),age=view.damage_age??1;
  label.active=age<.9&&view.last_damage>0;
  actor.damageLabel.textContent=String(view.last_damage||'');
  actor.damageLabel.style.opacity=String(Math.min(1,Math.max(0,(.9-age)/.25)));
  actor.damageLabel.style.fontSize=`${34+Math.max(0,1-age/.12)*8}px`;
  label.pos.fromArray(view.damage_pos||view.pos);label.pos.y+=age*.85;
 }
 setStage(stage){this.clearSpeech();for(const m of this.fadeMaterials||[])m.dispose();this.fadeMaterials=[];this.portalLights=[];for(const a of this.actors.values())a.dispose();this.actors.clear();for(const a of this.monkeys||[])a.dispose();for(const m of this.staticBatches)m.dispose();this.staticBatches=[];this.stageGroup.clear();this.debugGroup.traverse(o=>{if(o.geometry)o.geometry.dispose();if(o.material)o.material.dispose();});this.debugGroup.clear();for(const l of this.labels)l.el.remove();this.labels=[];this.stage=stage;const a=this.assets,objects=[],addBox=(size,color,pos,heading=0)=>{const m=a.box(size,color,pos);m.rotation.y=heading;objects.push(m);return m;},place=(role,pos,scale=[1,1,1],heading=0,spatialFloor=false)=>{const m=a.model(role);m.userData.spatialFloor=spatialFloor;m.position.fromArray(pos);m.scale.fromArray(scale);m.rotation.y=heading;
   if(role==='Portal'){
    m.traverse(o=>{if(o.isMesh){o.material=o.material.clone();o.material.transparent=true;o.material.depthWrite=false;o.material.blending=T.AdditiveBlending;o.material.emissiveIntensity=1.8;o.castShadow=o.receiveShadow=false;this.fadeMaterials.push(o.material);}});
    this.stageGroup.add(m);this.portalLights.push(m);
   }else objects.push(m);return m;};
  for(const b of stage.boxes){
   const size=b.hi.map((v,i)=>v-b.lo[i]),center=b.hi.map((v,i)=>(v+b.lo[i])/2);
   if(b.name==='collision:trap_wall')addBox(size,b.color,center);
   if(!b.name.startsWith('collision:')){
    if(b.name==='Forest floor')objects.push(a.platformPatterns.ground(size,center));
    else{
     objects.push(a.platformPatterns.cap([size[0],.04,size[2]],[center[0],b.hi[1]-.02,center[2]],'top'));
     const bounds=a.meta('Platform').render_bounds,extent=bounds.max.map((v,i)=>v-bounds.min[i]);
     const fit=size.map((v,i)=>(i===1?Math.max(.001,v-.04):v)/extent[i]);
     place('Platform',b.lo.map((v,i)=>v-bounds.min[i]*fit[i]),fit);
    }
   }
   const box=new T.Box3(new T.Vector3(...b.lo),new T.Vector3(...b.hi));this.debugGroup.add(new T.Box3Helper(box,0x9bff95));
  }
  let treeGroupId=0;const tree=(pos,count,scale,decorations=true)=>{const first=objects.length;const base=a.tree.base_height,step=a.tree.repeat_height;const tplace=(role,off,turn=0)=>place(role,pos.map((v,i)=>v+off[i]*scale),[scale,scale,scale],turn);tplace('Tree_Base',[0,0,0]);for(let i=0;i<count;i++){tplace('Tree_Trunk_Mid',[0,base+step*i,0]);const y=base+step*i+.8,side=i%2?-1:1;if(decorations&&i%2===0){const bs=(i/2)%2?-1:1;tplace('Tree_Branch_Attach',[bs*.5,y,0],bs<0?Math.PI:0);}if(decorations)tplace('Tree_Vine_Attach',[side*.3,y+.3,.4]);}tplace('Tree_Top',[0,base+step*count,0]);if(stage.fallen_logs?.length){for(let i=first;i<objects.length;i++)objects[i].userData.fadeTree=treeGroupId;treeGroupId++;}};
  if(stage.kind==='town'){
   for(const [x,y,z,scale,count]of DATA.trees)tree([x,y,z],count,scale);for(const x of [-7.5,7.5])tree([x,-.25,.5],3,1.3);
   for(const side of [-1,1])for(let i=0;i<3;i++)addBox([5.2-i*.5,.42,.7],'#79563a',[side*(3.2+i*.6),.1,-8+i*1.3],side*.28);
   for(const h of DATA.houses){const [x,y,z]=h.pos;addBox([2.7,2.2,2],'#946d47',[x,y+1.1,z]);for(const s of [-1,1]){addBox([.16,2.35,.16],'#59402c',[x+s*1.3,y+1.15,z+1.02]);addBox([.42,.55,.07],'#c9e8df',[x+s*.9,y+1.3,z+1.04]);addBox([.05,.6,.08],'#59402c',[x+s*.9,y+1.3,z+1.06]);}for(let r=0;r<4;r++)addBox([3.4-r*.6,.24,2.6],h.color,[x,y+2.3+r*.22,z]);addBox([.72,1.5,.06],'#493a30',[x,y+.75,z+1.03]);if(h.id==='salon')for(let stripe=0;stripe<7;stripe++)addBox([.18,.16,.18],['#e1e4d5','#bf6667','#7393b9'][stripe%3],[x+1,y+.6+stripe*.16,z+1.18]);if(h.id==='clinic'){addBox([.55,.14,.08],'#f0eedc',[x,y+2,z+1.08]);addBox([.14,.55,.08],'#f0eedc',[x,y+2,z+1.09]);}}
   for(const z of [-4.48,-3.12]){addBox([17,.055,.055],'#d0bc88',[-2,4.12,z]);for(const x of [-10,-7,-4,-1,2,5,6])addBox([.1,.7,.1],'#695139',[x,3.95,z]);}
   for(const f of DATA.facilities){const [x,y,z]=f.pos;this.label(f.name,[x,y+2.2,z]);if(f.id==='challenge'){place('Portal',f.pos);continue;}addBox([.12,1.7,.12],'#6a4f35',[x+.65,y+.85,z-.3]);addBox([1.4,.55,.12],f.color,[x+.65,y+1.5,z-.3]);if(f.id==='ranking'){addBox([1.6,1.6,.18],'#587681',[x,y+1,z-.7]);for(let i=0;i<4;i++)addBox([1.05,.055,.05],'#d9dbc0',[x,y+1.48-i*.25,z-.59]);}else{place('Player',[x-.45,y,z-.2],[.8,1,1]);addBox([.85,.09,.7],f.color,[x-.45,y+1.43,z-.2]);addBox([.42,.4,.4],f.color,[x-.45,y+1.67,z-.2]);}}
   for(const [x,y,z]of [[-3,2.6,-6],[3,3.1,-6],[-7,5.8,-4],[6,5.8,-4],[-2,1.7,2],[2,1.9,2]])addBox([.1,.1,.1],'#d0f6df',[x,y,z]);
  }else{for(const [x,z,s]of [[-28,-18,1.1],[28,-18,1.2],[-28,12,1.1],[28,12,1.2],[-12,-32,1.05],[12,-32,1.15],[-12,26,1.05],[12,26,1.15],[-29,-3,1.15],[29,-3,1.1],[-22,-29,1.05],[22,-29,1.2],[0,-34,1.1],[-23,24,1.15],[23,24,1.05],[0,29,1.2]])tree([x,-.8,z],13,s);const g=stage.goal;place(g.name==='Portal'?'Portal':'Goal_Flowers',[(g.lo[0]+g.hi[0])/2,g.lo[1],(g.lo[2]+g.hi[2])/2]);}
  for(const t of stage.interior_trees||[])tree(t.pos,t.mid_count,t.scale,false);
  for(const log of stage.fallen_logs||[])place('Fallen_Log',log.pos,[1,1,log.length_scale],log.heading).userData.fadeTree=treeGroupId++;
  for(const h of stage.hazards)if(h.contact_boost){const n=Math.hypot(...h.launch_direction);for(let j=0;j<3;j++)addBox([.10,.035,.10],'#ffd25e',h.base.map((v,a)=>v+h.launch_direction[a]/n*(.28+j*.16)+(a===1?.025:0)));}
  for(const r of stage.ropes){const len=(r.anchor_height??r.top+1.4)-r.bottom;for(let i=0;i<Math.ceil(len);i++)place('Rope_Segment',[r.x,r.bottom+i,r.z],[1,Math.min(1,len-i),1]);}
  for(const [text,pos]of stage.hints||[])this.label(text,pos);
  this.batch(objects);this.monkeys=stage.monkeys.map(m=>{const actor=new Actor(a,'Lupin');actor.holdBanana(DATA.settings.banana_scale*.75/DATA.settings.monkey_scale);actor.group.position.fromArray(m.pos);actor.group.position.y-=.2*DATA.settings.monkey_scale;actor.group.scale.setScalar(DATA.settings.monkey_scale);this.stageGroup.add(actor.group);return actor;});this.monkeyWarnings=stage.monkeys.map(m=>{const o=a.box([.13,.25,.13],'#ffcc52',m.pos.map((v,i)=>v+(i===1?1.15:0)));this.stageGroup.add(o);return o;});this.spikes=stage.hazards.map(h=>{const o=h.axis===0?a.box(h.size,'#b9dbd5',h.base):a.model(h.model_role);o.position.fromArray(h.base);this.stageGroup.add(o);return o;});this.spikeWarnings=stage.hazards.map(h=>{const o=a.box([.16,.09,.16],'#ffd24a',h.base.map((v,i)=>v+(i===1?.85:0)));this.stageGroup.add(o);return o;});this.bananas=Array.from({length:DATA.settings.projectile_limit},()=>{const o=a.model('Banana');o.visible=false;this.stageGroup.add(o);return o;});for(const m of stage.monkeys){const o=a.box([1,.2,.7],'#795034',m.pos.map((v,i)=>v-(i===1?.3:0)));this.stageGroup.add(o);}
 }
 draw(world,profiles,dt,localId,remotes={},debug=false,creation=false){const a=this.assets;for(const [id,p]of world.players){let actor=this.actors.get(id);if(!actor){actor=new Actor(a);actor.nameLabel=this.label('',[0,0,0]);this.actors.set(id,actor);this.scene.add(actor.group);}const profile=profiles[id]||{character:{nickname:'모험가'},equipped:{}};const view=id===localId?p:(remotes[id]||p);actor.sync(view,dt,profile);const name=profile.character?.nickname||'모험가';if(actor.nameLabel.textContent!==name)actor.nameLabel.textContent=name;const l=this.labels.find(l=>l.el===actor.nameLabel);l.pos.set(view.pos[0],view.pos[1]+view.body_height+.3,view.pos[2]);this.updateDamage(view,actor);this.updateSpeech(id,view,actor);}
  for(const [id,actor]of this.actors)if(!world.players.has(id)){actor.nameLabel.remove();actor.damageLabel?.remove();actor.speechLabel?.remove();this.speech?.delete(id);this.labels=this.labels.filter(l=>l.el!==actor.nameLabel&&l.el!==actor.damageLabel&&l.el!==actor.speechLabel);actor.dispose();this.actors.delete(id);}
  for(let i=0;i<this.monkeys.length;i++){const m=world.stage.monkeys[i],actor=this.monkeys[i],clock=world.monkey_clocks[i],p=world.players.get(world.monkey_targets[i])||world.players.values().next().value;actor.group.position.set(0,0,0);actor.group.rotation.y=0;actor.pose(clock<.08?'Attack_Throw':clock<.38?'Attack_Recover':world.warnings[i]?'Attack_Prepare':'Idle',dt,clock<.08?.14+clock:clock<.38?clock-.08:world.warnings[i]?Math.min(.35,clock-(m.interval-.65)):clock%1.2);actor.group.position.fromArray(m.pos);actor.group.position.y-=.2*DATA.settings.monkey_scale;actor.group.scale.setScalar(DATA.settings.monkey_scale);actor.group.rotation.y=Math.atan2(m.direction[0],m.direction[2]);actor.heldBanana.visible=clock>=.38;this.monkeyWarnings[i].visible=world.warnings[i];}
  for(let i=0;i<this.spikes.length;i++){const h=world.stage.hazards[i],[state,exposure]=spikeState(h,world.time),o=this.spikes[i],size=a.meta(h.model_role).dimensions;o.visible=exposure>1e-5;if(h.axis===0){const [lo,hi]=spikeBounds(h,world.time);o.position.fromArray(lo.map((v,j)=>(v+hi[j])/2));o.scale.set(exposure,1,1);}else o.scale.set(h.size[0]/size[0],h.size[1]/size[1]*exposure,h.size[2]/size[2]);this.spikeWarnings[i].visible=state==='warning';}
  for(let i=0;i<this.bananas.length;i++){const o=this.bananas[i],b=world.projectiles[i];o.visible=!!b;if(b){o.position.fromArray(b.pos);o.rotation.y=world.time*5;o.scale.setScalar(DATA.settings.banana_scale);}}
  for(const portal of this.portalLights||[]){const pulse=1+Math.sin(world.time*2.2)*.025;portal.scale.x=pulse;portal.scale.z=pulse;}
  this.debugGroup.visible=debug;const p=world.players.get(localId);if(p&&!creation){this.camera.update(p.pos,dt);this.sun.target.position.set(p.pos[0],p.pos[1],p.pos[2]);this.sun.position.set(p.pos[0]-10,p.pos[1]+25,p.pos[2]+15);}
  if(p&&!creation)updateTreeVisibility(this.viewTrees,this.camera.camera.position.toArray(),p.pos.map((v,i)=>v+(i===1?.9:0)));
  this.renderer.render(this.scene,creation?this.creationCamera:this.camera.camera);if(creation)this.minimap.hide();else this.minimap.draw(world,localId,remotes);for(const l of this.labels){vertex.copy(l.pos).project(this.camera.camera);const visible=l.active!==false&&vertex.z<1&&vertex.z>-1&&Math.abs(vertex.x)<1.1&&Math.abs(vertex.y)<1.1,display=visible?'block':'none';if(l.el.style.display!==display)l.el.style.display=display;if(visible){const transform=`translate(-50%,-100%) translate(${(vertex.x*.5+.5)*innerWidth}px,${(-vertex.y*.5+.5)*innerHeight}px)`;if(l.el.style.transform!==transform)l.el.style.transform=transform;}}
 }
 // Python CREATION_STAGE: same village, raised plinth and fixed orbit camera.
 drawCreation(draft,dt){
  if(!this.creationWorld){const stage={...DATA.village,spawn:[0,.3,6.5],boxes:[...DATA.village.boxes,{name:'Creation plinth',lo:[-.8,.06,5.9],hi:[.8,.3,7.1],color:'#a7bb83'}]};this.creationWorld=new World(stage);this.creationWorld.add('self');this.creationCamera=new T.PerspectiveCamera(55,1,.1,300);}
  if(this.stage!==this.creationWorld.stage)this.setStage(this.creationWorld.stage);
  const camera=this.creationCamera,p=this.creationWorld.players.get('self'),target=new T.Vector3(p.pos[0],p.pos[1]+.8,p.pos[2]);
  camera.aspect=innerWidth/innerHeight;camera.position.copy(target).add(new T.Vector3(0,Math.sin(.5)*3.8,Math.cos(.5)*3.8));camera.lookAt(target);camera.updateProjectionMatrix();
  // Confine the camera image to the central column on narrow screens.
  const preview=document.querySelector('.creation-preview');if(innerWidth<700&&preview){const r=preview.getBoundingClientRect();camera.aspect=r.width/r.height;camera.updateProjectionMatrix();this.renderer.setViewport(r.x,innerHeight-r.bottom,r.width,r.height);this.renderer.setScissor(r.x,innerHeight-r.bottom,r.width,r.height);this.renderer.setScissorTest(true);}
  const hemi=this.scene.children.find(o=>o.isHemisphereLight),saved={sky:hemi.color.clone(),ground:hemi.groundColor.clone(),intensity:hemi.intensity,sun:this.sun.color.clone(),power:this.sun.intensity,pos:this.sun.position.clone(),target:this.sun.target.position.clone(),exposure:this.renderer.toneMappingExposure,background:this.scene.background,fog:this.scene.fog};
  hemi.color.setRGB(.55,.72,.95);hemi.groundColor.setRGB(.30,.27,.22);hemi.intensity=2;this.sun.color.setRGB(1,.95,.85);this.sun.intensity=2*Math.PI;this.sun.target.position.copy(target);this.sun.position.copy(target).add(new T.Vector3(10,25,7.5));this.renderer.toneMappingExposure=1;this.scene.background=new T.Color().setRGB(.53,.72,.66);this.scene.fog=new T.FogExp2(this.scene.background,.012);
  this.draw(this.creationWorld,{self:{character:{nickname:draft.nickname,appearance:draft.appearance},equipped:{}}},dt,'self',{},false,true);
  hemi.color.copy(saved.sky);hemi.groundColor.copy(saved.ground);hemi.intensity=saved.intensity;this.sun.color.copy(saved.sun);this.sun.intensity=saved.power;this.sun.position.copy(saved.pos);this.sun.target.position.copy(saved.target);this.renderer.toneMappingExposure=saved.exposure;this.scene.background=saved.background;this.scene.fog=saved.fog;this.renderer.setScissorTest(false);this.renderer.setViewport(0,0,innerWidth,innerHeight);
 }
 dispose(){for(const m of this.fadeMaterials||[])m.dispose();this.minimap.dispose();this.selectionView?.dispose();window.removeEventListener('resize',this.resize);for(const actor of this.actors.values())actor.dispose();for(const actor of this.monkeys||[])actor.dispose();for(const m of this.staticBatches)m.dispose();this.debugGroup.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});for(const l of this.labels)l.el.remove();this.renderer.dispose();}
}
const vertex=new T.Vector3();
