import * as T from 'three';
import {Actor} from './assets.js';
import {DATA} from '../shared/world.js';
export class SelectionView{
 constructor(assets){
  this.assets=assets;this.scene=new T.Scene();this.scene.background=new T.Color('#91bed1');this.scene.fog=new T.Fog('#91bed1',23,55);
  this.scene.add(new T.HemisphereLight('#fff4d6','#4d795a',2.6));
  const sun=new T.DirectionalLight('#fff0cb',3);sun.position.set(-4,9,8);this.scene.add(sun);
  for(const b of DATA.selection.boxes)this.scene.add(assets.box(b.size,b.color,b.pos));
  this.camera=new T.OrthographicCamera(-6.4,6.4,3.5,-3.5,.1,60);this.camera.position.set(0,3.15,16);this.camera.lookAt(0,3.15,0);
  this.actors=[];this.key='';this.highlight=assets.box([1.30,.035,.80],'#f5d775',[0,0,0]);this.scene.add(this.highlight);
 }
 draw(renderer,roster,page,dt){
  const key=JSON.stringify([roster.characters,page]);
  if(key!==this.key){this.key=key;for(const a of this.actors)a.dispose();this.actors=[];
   for(const [i,c]of roster.characters.slice(page*3,page*3+3).entries()){
    const a=new Actor(this.assets);a.appearance({character:c.character,equipped:c.equipped});a.group.position.fromArray(DATA.selection.slots[i]);a.group.rotation.y=-.10;this.scene.add(a.group);a.identity=c.id;this.actors.push(a);
   }
  }
  const r=document.querySelector('#selection-scene')?.getBoundingClientRect()||{x:24,y:70,width:innerWidth-48,height:innerHeight-160,bottom:innerHeight-90};
  const cam=this.camera,viewWidth=innerWidth<=600?9.2:12.8,h=viewWidth*r.height/r.width;
  cam.position.y=innerWidth>600&&innerWidth<=700?1.35+.2*h:3.15;cam.lookAt(0,cam.position.y,0);cam.updateMatrixWorld();
  const center=innerWidth<=600?-.2:0;cam.left=center-viewWidth/2;cam.right=center+viewWidth/2;cam.top=h/2;cam.bottom=-h/2;cam.updateProjectionMatrix();
  for(const a of this.actors){a.pose('Idle',dt);if(a.identity===roster.selected_id){this.highlight.position.copy(a.group.position);this.highlight.position.y+=.015;}}
  this.highlight.visible=this.actors.some(a=>a.identity===roster.selected_id);
  renderer.setScissorTest(true);renderer.setViewport(r.x,innerHeight-r.bottom,r.width,r.height);renderer.setScissor(r.x,innerHeight-r.bottom,r.width,r.height);
  renderer.render(this.scene,cam);renderer.setScissorTest(false);renderer.setViewport(0,0,innerWidth,innerHeight);
  for(const el of document.querySelectorAll('[data-slot]')){
   const p=DATA.selection.slots[Number(el.dataset.slot)],v=new T.Vector3(p[0],p[1]+.65,p[2]).project(cam),height=2.45/h*r.height;
   el.style.left=`${r.x+(v.x*.5+.5)*r.width}px`;el.style.top=`${r.y+(-v.y*.5+.5)*r.height}px`;el.style.height=`${height}px`;el.style.width=`${Math.min(165,r.width*(innerWidth<=600?.21:.16))}px`;el.style.setProperty('--label-y',`${.65/h*r.height+8}px`);
  }
 }
 dispose(){for(const a of this.actors)a.dispose();}
}
