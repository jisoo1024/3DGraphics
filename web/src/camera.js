import * as T from 'three';
import {sweep,clamp,G} from '../shared/physics.js';
export function clipArm(anchor,target,boxes,min=0){let fraction=1;for(const b of boxes){const hit=sweep(anchor,target,b.lo.map(v=>v-.22),b.hi.map(v=>v+.22));if(hit!==null)fraction=Math.min(fraction,Math.max(min,hit-.025));}return anchor.map((v,i)=>v+(target[i]-v)*fraction);}
export class Camera{
 constructor(){this.camera=new T.PerspectiveCamera(55,1,.1,300);this.yaw=0;this.pitch=.5;this.distance=G.camera_distance;this.target=[0,.9,6.5];this.boxes=[];}
 rotate(dx,dy,sensitivity=1){this.yaw-=dx*.005*sensitivity;this.pitch=clamp(this.pitch+dy*.005*sensitivity,-1.05,1.35);}
 zoom(steps){this.distance=clamp(this.distance*.9**steps,3,30);}
 reset(p){this.target=p.map((v,i)=>v+(i===1?.9:0));this.yaw=0;}
 update(p,dt){const anchor=p.map((v,i)=>v+(i===1?.9:0)),f=1-Math.exp(-10*dt);this.target=clipArm(anchor,this.target.map((v,i)=>v+(anchor[i]-v)*f),this.boxes);const cp=Math.cos(this.pitch),offset=[cp*Math.sin(this.yaw),Math.sin(this.pitch),cp*Math.cos(this.yaw)],desired=this.target.map((v,i)=>v+offset[i]*this.distance),eye=clipArm(this.target,desired,this.boxes,.02);this.camera.position.fromArray(eye);this.camera.lookAt(...this.target);}
}
