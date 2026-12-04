import * as T from 'three';
import {items} from '../shared/profile.js';
const colors={Hair:'#171b22',HairLight:'#56606c',Shirt:'#d1edf0',Pants:'#946843',Shoe:'#baa17d'};
export class StarterAppearance{
 constructor(loader){this.loader=loader;this.models=new Map();this.faces=new Map();}
 async load(){
  const base='/assets/models/character_items/starter/';
  this.manifest=await (await fetch(base+'manifest.json')).json();
  await Promise.all(this.manifest.models.map(async name=>{
   const [gltf,meta]=await Promise.all([this.loader.loadAsync(base+name+'.glb'),fetch(base+name+'.json').then(r=>r.json())]);
   this.models.set(name,{model:gltf.scene,meta});
  }));
  await Promise.all(Object.values(items).filter(i=>i.model).map(async item=>{
   const path='/assets/models/'+item.model;
   const [gltf,meta]=await Promise.all([this.loader.loadAsync(path),fetch(path.replace(/\.glb$/,'.json')).then(r=>r.json())]);
   this.models.set(item.id,{model:gltf.scene,meta});
  }));
  const loader=new T.TextureLoader();
  await Promise.all(Object.entries(this.manifest.faces).map(async([name,file])=>{
   const texture=await loader.loadAsync(base+file);texture.colorSpace=T.SRGBColorSpace;
   texture.flipY=false;texture.minFilter=texture.magFilter=T.NearestFilter;texture.generateMipmaps=false;
   this.faces.set(name,texture);
  }));
 }
 apply(actor,profile){
  const input=profile.character?.appearance||{},m=this.manifest;
  const look={face:m.faces[input.face]?input.face:'clear',hair:m.hair[input.hair]?input.hair:'brown',top:m.top[input.top]?input.top:'forest',bottom:m.bottom[input.bottom]?input.bottom:'navy',shoes:m.shoes[input.shoes]?input.shoes:'brown'};
  const equipped=Object.fromEntries(Object.entries(profile.equipped||{}).filter(([slot,id])=>items[id]).map(([slot,id])=>[slot,items[id]]));
  const key=JSON.stringify([look,profile.equipped]);if(actor.profileKey===key)return;actor.profileKey=key;actor.appearanceSelection=look;
  for(const root of actor.referenceRoots||[])root.removeFromParent();actor.referenceRoots=[];
  for(const mesh of actor.outfit||[]){mesh.removeFromParent();actor.materials=actor.materials.filter(m=>m!==mesh.material);mesh.material.dispose();}
  actor.outfit=[];
  const head=actor.model.getObjectByName('Head');actor.blankFace??=head.material.map;
  head.material.map=equipped.eyes?.model?actor.blankFace:this.faces.get(look.face);head.material.needsUpdate=true;
  const hair=m.hair[look.hair],shoe=m.shoes[look.shoes];
  const specs=[[hair.model,{Hair:hair.color,HairLight:hair.light}],[m.top_models?.[look.top]||'top',{Shirt:m.top[look.top]}],['bottom',{Pants:m.bottom[look.bottom]}],[shoe.model,{Shoe:shoe.color}]];
  if(equipped.eyes?.model)specs.push([m.mouth_model,{}]);
  for(const [name,tints]of specs){
   if(name===hair.model&&equipped.hair?.model||['top','top_scarf','bottom'].includes(name)&&equipped.outfit?.model)continue;
   const source=this.models.get(name),clone=source.model.clone(true),meshes=[];
   clone.traverse(o=>{if(o.isMesh)meshes.push(o);});
   for(const mesh of meshes){
    mesh.material=mesh.material.clone();const desired=tints[mesh.material.name];
    if(desired){const target=new T.Color(desired),base=new T.Color(colors[mesh.material.name]);mesh.material.color.multiply(new T.Color().setRGB(target.r/base.r,target.g/base.g,target.b/base.b));}
    mesh.material.userData.base=mesh.material.color.clone();
    mesh.castShadow=mesh.receiveShadow=true;mesh.userData.starterItem=true;
    actor.model.getObjectByName(source.meta.bindings[mesh.name]).add(mesh);
    actor.outfit.push(mesh);actor.materials.push(mesh.material);
   }
  }
  for(const item of Object.values(equipped)){
   if(!item.model){this.legacyAccessory(actor,item);continue;}
   const source=this.models.get(item.id),clone=source.model.clone(true),parts=[];
   clone.traverse(o=>{if(source.meta.bindings[o.name])parts.push(o);});
   for(const part of parts){
    part.position.set(0,0,0);part.traverse(mesh=>{
     if(!mesh.isMesh)return;mesh.material=mesh.material.clone();mesh.material.userData.base=mesh.material.color.clone();
     mesh.castShadow=mesh.receiveShadow=true;mesh.userData.starterItem=true;
     actor.outfit.push(mesh);actor.materials.push(mesh.material);
    });
    actor.model.getObjectByName(source.meta.bindings[part.name]).add(part);actor.referenceRoots.push(part);
   }
  }
  const tint=equipped.color?new T.Color(equipped.color.color):new T.Color('#ffffff');
  for(const material of actor.materials)material.color.copy(material.userData.base).multiply(tint);
 }
 legacyAccessory(actor,item){
  if(!['leaf','crown','wings'].includes(item.shape))return;
  this.legacyGeometry??=new T.BoxGeometry(1,1,1);
  const specs=item.shape==='wings'?[-1,1].map(side=>[[.32,.52,.08],[side*.34,.02,-.04],'BackSocket']):[[[.83,.10,.72],[0,.07,0],'HatSocket'],...(item.shape==='crown'?[0,1,2].map(i=>[[.14,.22,.14],[(i-1)*.26,.22,0],'HatSocket']):[[[.30,.20,.28],[0,.20,0],'HatSocket']])];
  for(const [size,pos,joint]of specs){const material=new T.MeshStandardMaterial({color:item.color,roughness:1});material.userData.base=material.color.clone();const mesh=new T.Mesh(this.legacyGeometry,material);mesh.scale.fromArray(size);mesh.position.fromArray(pos);mesh.userData.starterItem=true;mesh.castShadow=mesh.receiveShadow=true;actor.model.getObjectByName(joint).add(mesh);actor.outfit.push(mesh);actor.materials.push(material);}
 }
 dispose(){
  this.legacyGeometry?.dispose();
  const textures=new Set(),materials=new Set();
  for(const {model}of this.models.values())model.traverse(o=>{if(o.isMesh){o.geometry.dispose();materials.add(o.material);if(o.material.map)textures.add(o.material.map);}});
  for(const m of materials)m.dispose();for(const t of textures)t.dispose();for(const t of this.faces.values())t.dispose();
 }
}
