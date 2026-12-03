import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {mkdirSync,writeFileSync} from 'node:fs';
const out='../docs/player-base-validation/integration';
mkdirSync(out,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1280,height:720}}),errors=[];
page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto('http://127.0.0.1:5173/?test=1');
 await page.waitForFunction(()=>window.__forest?.render?.actors.get('self')?.role==='PlayerBase',null,{timeout:90000});
 await page.screenshot({path:`${out}/web-creation.png`});
 await page.locator('[name=nickname]').fill('BaseHero');
 await page.getByRole('button',{name:'캐릭터 생성',exact:true}).click();
 await page.waitForFunction(()=>window.__forest.ui.screen===null);
 const report=await page.evaluate(async()=>{
  const {Actor}=await import('/src/assets.js'),g=window.__forest;
  const actor=g.render.actors.get('self'),p=g.player,meshes=[];
  actor.model.traverse(o=>{if(o.isMesh&&!o.userData.starterItem)meshes.push(o);});
  const sockets=['HairSocket','FaceSocket','HatSocket','BodySocket','BackSocket','LeftHandSocket','RightHandSocket','LeftFootSocket','RightFootSocket'];
  const check={role:actor.role,meshNames:meshes.map(o=>o.name).sort(),triangles:meshes.reduce((n,o)=>n+o.geometry.index.count/3,0),sockets:sockets.every(n=>!!actor.model.getObjectByName(n)),colliderMesh:!!actor.model.getObjectByName('AABB_Collider').isMesh,nearest:meshes.every(o=>o.material.map.minFilter===1003&&o.material.map.magFilter===1003),scale:actor.fit.scale.x,states:[]};
  const other=new Actor(g.assets);
  check.sharedGeometry=other.model.getObjectByName('Head').geometry===actor.model.getObjectByName('Head').geometry;
  const original=JSON.stringify(p.bounds()),view={...p,pos:[...p.pos],velocity:[0,0,0],grounded:true,rope:null,body_height:1.4,heading:.8};
  const saved={character:{appearance:{hair:'silver',top:'sky'}},equipped:{hat:'hat_crown',back:'back_leaf'}};
  for(const requested of ['Idle','Walk','Jump','Fall','Land','Crouch','Climb','Hit']){
   Object.assign(view,{velocity:[requested==='Walk'?2:0,requested==='Jump'?2:requested==='Fall'?-2:0,0],grounded:!['Jump','Fall'].includes(requested),body_height:requested==='Crouch'?.4:1.4,rope:requested==='Climb'?{}:null,climb_input:requested==='Climb'?1:0,knockback_left:requested==='Hit'?.2:0});
   other.land=requested==='Land'?.15:0;other.lastGrounded=view.grounded;
   other.sync(view,.016,saved);
   check.states.push([requested,other.state,other.fit.scale.y]);
  }
  check.noCosmetics=other.extras.children.length===0;
  check.boundsUnchanged=original===JSON.stringify(p.bounds());
  other.group.updateMatrixWorld(true);other.pose('Walk',0,0);const a=other.model.getObjectByName('LeftHandSocket').getWorldPosition(other.group.position.clone());other.pose('Walk',0,.4);const b=other.model.getObjectByName('LeftHandSocket').getWorldPosition(other.group.position.clone());check.animatedSocket=a.distanceTo(b)>.01;
  other.dispose();return check;
 });
 assert.equal(report.role,'PlayerBase');assert.equal(report.triangles,await page.evaluate(()=>window.__forest.assets.meta('PlayerBase').triangle_count));
 assert.ok(report.triangles<=4000);
 assert.deepEqual(report.meshNames,['Head','LeftArm','LeftLeg','RightArm','RightLeg','Torso']);
 for(const k of ['sockets','nearest','sharedGeometry','noCosmetics','boundsUnchanged','animatedSocket'])assert.equal(report[k],true,k);
 assert.equal(report.colliderMesh,false);assert.equal(report.scale,1);
 assert.ok(report.states.find(s=>s[0]==='Crouch')[2]<.3);
 assert.ok(report.states.every(s=>['Idle','Walk','Jump','Fall','Land'].includes(s[1])));
 await page.screenshot({path:`${out}/web-town.png`});
 await page.keyboard.down('KeyD');await page.waitForTimeout(250);await page.keyboard.up('KeyD');
 assert.ok(await page.evaluate(()=>window.__forest.player.pos[0]>.1));
 await page.keyboard.down('Control');await page.waitForFunction(()=>window.__forest.player.body_height<.5);await page.screenshot({path:`${out}/web-crouch.png`});await page.keyboard.up('Control');
 await page.waitForFunction(()=>window.__forest.player.body_height>1.39);
 await page.keyboard.down('Space');await page.waitForFunction(()=>window.__forest.player.pos[1]>.3);await page.screenshot({path:`${out}/web-jump.png`});await page.keyboard.up('Space');
 await page.evaluate(()=>window.__forest.setWorld(0));await page.waitForFunction(()=>window.__forest.render.actors.get('self')?.role==='PlayerBase');
 await page.screenshot({path:`${out}/web-stage.png`});
 assert.deepEqual(errors,[]);writeFileSync(`${out}/web-report.json`,JSON.stringify(report,null,2));
 console.log('PASS voxel base: creation/town/stage, six meshes, nine sockets, nearest, shared geometry, eight gameplay states, fixed collision, movement/crouch/jump; no browser errors');
}finally{await browser.close();}
