import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

export class PlatformPatterns{
 constructor(){this.caps=new Map();this.grounds=new Map();}
 async load(model){
  const loader=new T.TextureLoader();
  [this.top,this.bark,this.groundTop,this.bridge]=await Promise.all(['top','bark','ground','bridge'].map(name=>loader.loadAsync(`/assets/textures/platforms/wood-ivy-${name}.png`)));
  for(const texture of [this.top,this.bark,this.groundTop,this.bridge]){texture.colorSpace=T.SRGBColorSpace;texture.wrapS=texture.wrapT=T.RepeatWrapping;texture.magFilter=T.NearestFilter;texture.minFilter=T.LinearMipmapLinearFilter;texture.anisotropy=8;}
  this.material=new T.MeshStandardMaterial({map:this.top,roughness:.95});
  this.bridgeMaterial=new T.MeshStandardMaterial({map:this.bridge,roughness:.95});
  this.groundMaterial=new T.MeshStandardMaterial({map:this.groundTop,roughness:.95});
  this.barkMaterial=new T.MeshStandardMaterial({map:this.bark,roughness:.95});
  const bounds=new T.Box3().setFromObject(model),extent=bounds.getSize(new T.Vector3()),low=bounds.min.toArray(),span=extent.toArray();
  model.traverse(o=>{
   if(!o.isMesh)return;
   const materials=Array.isArray(o.material)?o.material:[o.material];
   for(const m of materials)if(m.name.startsWith('Platform_Bark')){m.map=this.bark;m.color.set('#ffffff');m.roughness=.95;}
   // The exported platform has one primitive per material, so side projection
   // preserves its existing silhouettes, roots, moss and landing dimensions.
   if(!materials.every(m=>m.name.startsWith('Platform_Bark')))return;
   const p=o.geometry.attributes.position,n=o.geometry.attributes.normal,uv=new Float32Array(p.count*2);
   for(let i=0;i<p.count;i++){
    const axis=Math.abs(n.getX(i))>.5?2:0;
    uv[i*2]=(p.getComponent(i,axis)-low[axis])/span[axis];
    uv[i*2+1]=(p.getY(i)-low[1])/span[1];
   }
   o.geometry.setAttribute('uv',new T.BufferAttribute(uv,2));
  });
 }
 cap(size,pos,surface='top'){
  const key=surface+':'+size.join(',');
  if(!this.caps.has(key)){
   const geometry=new T.BoxGeometry(...size),uv=geometry.attributes.uv;
   // Three.js box faces: +/-X, +/-Y, +/-Z. Keep broad floors at log scale.
   for(let i=0;i<uv.count;i++){
    const face=Math.floor(i/8),u=face===0?2:0,v=face===1?2:1;
    uv.setXY(i,uv.getX(i)*Math.max(1,size[u]/2.8),uv.getY(i)*Math.max(1,size[v]/2.8));
   }
   if(surface==='top'){
    const parts=[geometry];
    for(const axis of [0,2])for(const side of [-1,1])for(let i=0;i<7;i++){
     const along=2-axis,length=.06+.018*((i*3+axis)%4),dims=[.065,length,.065],center=[0,0,0];
     dims[along]=Math.min(.10,size[along]/14);center[axis]=side*(size[axis]/2-dims[axis]/2);center[along]=(i-3)*size[along]/8;center[1]=size[1]/2-length/2;
     const blade=new T.BoxGeometry(...dims),buv=blade.attributes.uv;for(let j=0;j<buv.count;j++)buv.setXY(j,.4,.4);
     blade.translate(...center);parts.push(blade);
    }
    const merged=mergeGeometries(parts);for(const part of parts)part.dispose();this.caps.set(key,merged);
   }else this.caps.set(key,geometry);
  }
  const mesh=new T.Mesh(this.caps.get(key),surface==='bridge'?this.bridgeMaterial:this.material);mesh.position.fromArray(pos);mesh.castShadow=mesh.receiveShadow=true;
  return mesh;
 }
 ground(size,pos){
  const key=size.join(',');
  if(!this.grounds.has(key)){
   const geometry=new T.BoxGeometry(...size),uv=geometry.attributes.uv;
   for(let i=0;i<uv.count;i++){
    const face=Math.floor(i/8),u=face===0?2:0,v=face===1?2:1;
    uv.setXY(i,uv.getX(i)*size[u]/6,uv.getY(i)*size[v]/6);
   }
   this.grounds.set(key,geometry);
  }
  const mesh=new T.Mesh(this.grounds.get(key),[this.barkMaterial,this.barkMaterial,this.groundMaterial,this.barkMaterial,this.barkMaterial,this.barkMaterial]);
  mesh.name='continuous-ground-block';mesh.userData.spatialFloor=true;
  mesh.position.fromArray(pos);mesh.castShadow=mesh.receiveShadow=true;return mesh;
 }
 dispose(){for(const geometry of [...this.caps.values(),...this.grounds.values()])geometry.dispose();for(const material of [this.material,this.bridgeMaterial,this.groundMaterial,this.barkMaterial])material?.dispose();for(const texture of [this.top,this.bark,this.groundTop,this.bridge])texture?.dispose();}
}
