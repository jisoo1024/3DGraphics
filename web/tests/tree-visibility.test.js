import {test} from 'node:test';
import assert from 'node:assert/strict';
import {treeBlocksView,updateTreeVisibility} from '../src/tree-visibility.js';
test('only trees between camera and player fade to 20 percent opacity and restore',()=>{
 const eye=[0,2,8],target=[0,2,0];
 assert.equal(treeBlocksView(eye,target,[-1,0,3],[1,10,4]),true);
 assert.equal(treeBlocksView(eye,target,[4,0,3],[5,10,4]),false);
 assert.equal(treeBlocksView(eye,target,[-1,0,-4],[1,10,-3]),false);
 assert.equal(treeBlocksView(eye,target,[-1,0,10],[1,10,11]),false);
 const material={},group={lo:[-1,0,3],hi:[1,10,4],meshes:[{material}]};
 updateTreeVisibility([group],eye,target);assert.equal(material.opacity,.2);assert.equal(material.depthWrite,false);
 updateTreeVisibility([group],[8,2,8],[8,2,0]);assert.equal(material.opacity,1);assert.equal(material.transparent,false);assert.equal(material.depthWrite,true);
});
