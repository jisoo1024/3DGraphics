import test from 'node:test';
import assert from 'node:assert/strict';
import {clipArm,Camera} from '../src/camera.js';
test('vertical mouse direction stays original with an extended upward range',()=>{
 const camera=new Camera();camera.rotate(0,20);assert.ok(camera.pitch>.5);
 camera.rotate(0,-10000);assert.equal(camera.pitch,-1.05);
 camera.rotate(0,10000);assert.equal(camera.pitch,1.35);
});
test('expanded wall clips both smoothed focus and camera orbit arm',()=>{const wall={lo:[-1,0,2],hi:[1,5,2.05]};const eye=clipArm([0,1,0],[0,1,10],[wall],.02);assert.ok(eye[2]<1.78);assert.ok(eye[2]>0);const target=clipArm([0,1,0],[0,1,4],[wall]);assert.ok(target[2]<1.78);const cam=new Camera();cam.boxes=[wall];cam.reset([0,0,0]);cam.update([0,0,0],.016);assert.ok(cam.camera.position.z<2);});
