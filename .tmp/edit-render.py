from pathlib import Path
p=Path('web/src/render.js');s=p.read_text(encoding='utf-8').replace("import {DATA} from '../shared/world.js';","import {DATA,World} from '../shared/world.js';")
s=s.replace(" draw(world,profiles,dt,localId,remotes={},debug=false)"," draw(world,profiles,dt,localId,remotes={},debug=false,creation=false)")
s=s.replace("if(p){this.camera.update", "if(p&&!creation){this.camera.update")
s=s.replace("this.renderer.render(this.scene,this.camera.camera);", "this.renderer.render(this.scene,creation?this.creationCamera:this.camera.camera);")
a=s.index(' dispose(){')
s=s[:a]+''' // Python CREATION_STAGE: same village, raised plinth and fixed orbit camera.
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
'''+s[a:];p.write_text(s,encoding='utf-8')
