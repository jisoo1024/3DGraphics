"""Audit exported GLBs and compare immutable rig transforms with the git baseline.

Run from repository root: python -B tools/validate_voxel_player.py
No Blender session, browser, or rendering context is required.
"""
import json
import struct
import subprocess
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
import gltf
import numpy as np

def document(raw):
    size=struct.unpack_from('<I',raw,12)[0]
    return json.loads(raw[20:20+size])

def contract(doc):
    nodes=doc['nodes'];parents={c:n['name'] for n in nodes for c in n.get('children',[])}
    return {n['name']:dict(parent=parents.get(i),translation=n.get('translation',[0,0,0]),
        rotation=n.get('rotation',[0,0,0,1]),scale=n.get('scale',[1,1,1]))
        for i,n in enumerate(nodes) if 'mesh' not in n}

path='assets/models/characters/player_base/player_base.glb'
old=subprocess.check_output(['git','show','HEAD:'+path],cwd=ROOT)
assert contract(document(old))==contract(document((ROOT/path).read_bytes())),'rig rest contract changed'
base=gltf.Model(str(ROOT/path))
records={}
paths=[ROOT/path]+sorted((ROOT/'assets/models/character_items/starter').glob('*.glb'))
for path in paths:
    model=gltf.Model(str(path));meta=json.loads(path.with_suffix('.json').read_text())
    count=0;calls=0
    for mesh in model.meshes:
        for p in mesh:
            calls+=1;count+=len(p.indices)//3
            assert np.isfinite(p.position).all() and np.isfinite(p.uv).all()
            np.testing.assert_allclose(np.abs(p.normal).sum(axis=1),1,atol=1e-6)
            for tri in p.indices.reshape(-1,3):
                a,b,c=p.position[tri];assert np.linalg.norm(np.cross(b-a,c-a))>1e-8
    assert all(m['nearest'] for m in model.materials)
    assert count==meta.get('triangle_count',meta.get('triangles'))
    records[path.stem]=dict(triangles=count,draw_calls_per_pass=calls,materials=len(model.materials))

# Verify the greedy extractor is closed and correctly wound even at ledges:
# the signed enclosed volume must equal the sum of occupied cell volumes.
from voxel_surface import GRID,bands,surface
cells=bands([(0,.2,.16,.04),(.08,.16,.12,.04),(.20,.16,.12,.04)])
for mirror in (False,True):
    vs,fs=surface(cells,mirror_x=mirror);vs=np.array(vs);volume=0
    for f in fs:
        a,b,c,d=vs[list(f)]
        volume+=np.dot(a,np.cross(b,c))/6+np.dot(a,np.cross(c,d))/6
    assert np.isclose(volume,len(cells)*GRID**3,atol=1e-9)

report=dict(rig_rest_matches_git_HEAD=True,axis_aligned_flat_normals=True,
    greedy_volume_and_winding_verified=True,voxel_grid=GRID,assets=records)
out=ROOT/'docs/starter-appearance-validation/geometry-report.json'
out.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
