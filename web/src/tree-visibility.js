import {sweep} from '../shared/physics.js';
export const TREE_OCCLUDED_OPACITY=.2;
export function treeBlocksView(eye,target,lo,hi){
 return sweep(eye,target,lo.map(v=>v-.65),hi.map(v=>v+.65))!==null;
}
export function updateTreeVisibility(groups,eye,target){
 for(const group of groups){
  const opacity=treeBlocksView(eye,target,group.lo,group.hi)?TREE_OCCLUDED_OPACITY:1;
  for(const mesh of group.meshes){mesh.material.opacity=opacity;mesh.material.transparent=opacity<1;mesh.material.depthWrite=opacity===1;}
 }
}
