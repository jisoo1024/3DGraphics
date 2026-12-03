import * as T from 'three';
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
  const key=JSON.stringify(look);if(actor.profileKey===key)return;actor.profileKey=key;actor.appearanceSelection=look;
  for(const mesh of actor.outfit||[]){mesh.removeFromParent();actor.materials=actor.materials.filter(m=>m!==mesh.material);mesh.material.dispose();}
  actor.outfit=[];
  const head=actor.model.getObjectByName('Head');head.material.map=this.faces.get(look.face);head.material.needsUpdate=true;
  const hair=m.hair[look.hair],shoe=m.shoes[look.shoes];
  for(const [name,tints]of [[hair.model,{Hair:hair.color,HairLight:hair.light}],[m.top_models?.[look.top]||'top',{Shirt:m.top[look.top]}],['bottom',{Pants:m.bottom[look.bottom]}],[shoe.model,{Shoe:shoe.color}]]){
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
 }
 dispose(){
  const textures=new Set(),materials=new Set();
  for(const {model}of this.models.values())model.traverse(o=>{if(o.isMesh){o.geometry.dispose();materials.add(o.material);if(o.material.map)textures.add(o.material.map);}});
  for(const m of materials)m.dispose();for(const t of textures)t.dispose();for(const t of this.faces.values())t.dispose();
 }
}
