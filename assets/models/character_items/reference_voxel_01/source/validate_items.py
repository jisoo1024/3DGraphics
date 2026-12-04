"""Validate actual exported geometry, bindings, OBJ parity and standalone files."""
import json
import math
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf-8'))
report=[]
for item in manifest['items']:
    path=ROOT/item['model'];raw=path.read_bytes()
    magic,version,length=struct.unpack_from('<III',raw)
    assert (magic,version,length)==(0x46546c67,2,len(raw)),path
    size,chunk=struct.unpack_from('<II',raw,12);assert chunk==0x4e4f534a
    doc=json.loads(raw[20:20+size]);binary=raw[28+size:]
    meta=json.loads((ROOT/item['metadata']).read_text(encoding='utf-8'))
    assert meta['game_connected'] is False and not doc.get('skins') and not doc.get('animations')
    assert not doc.get('images') and not doc['buffers'][0].get('uri')
    def read(index):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        width={'VEC3':3,'SCALAR':1}[a['type']];fmt={5126:'f',5125:'I'}[a['componentType']]
        start=v.get('byteOffset',0)+a.get('byteOffset',0)
        values=struct.unpack_from('<'+fmt*(a['count']*width),binary,start)
        return [values[i:i+width] for i in range(0,len(values),width)]
    points=[];triangles=0
    for node in doc['nodes']:
        joint=node['extras']['bind_joint'];assert joint in manifest['rest_joints']
        assert meta['bindings'][node['name']]==joint
        offset=node.get('translation',[0,0,0])
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            positions=read(primitive['attributes']['POSITION']);normals=read(primitive['attributes']['NORMAL'])
            ids=[v[0] for v in read(primitive['indices'])]
            assert len(ids)%3==0 and all(0<=i<len(positions) for i in ids)
            assert all(abs(sum(c*c for c in n)-1)<1e-6 for n in normals)
            assert all(math.isfinite(c) and abs(c/.02-round(c/.02))<1e-4 for p in positions for c in p)
            for k in range(0,len(ids),3):
                a,b,c=[positions[i] for i in ids[k:k+3]]
                u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
                cross=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
                assert sum(x*x for x in cross)>1e-14,(path,k)
                assert sum(cross[i]*normals[ids[k]][i] for i in range(3))>0,(path,'inward winding')
            points.extend([[p[i]+offset[i] for i in range(3)] for p in positions]);triangles+=len(ids)//3
    assert triangles==item['triangles']==meta['triangles']
    lines=path.with_suffix('.obj').read_text().splitlines()
    objpoints=[[float(c) for c in line.split()[1:]] for line in lines if line.startswith('v ')]
    faces=[line for line in lines if line.startswith('f ')]
    assert len(faces)==triangles and all(len(line.split())==4 for line in faces)
    assert path.with_suffix('.mtl').is_file()
    for i in range(3):
        for op in (min,max):
            assert abs(op(p[i] for p in points)-op(p[i] for p in objpoints))<2e-6
        assert abs(min(p[i] for p in points)-meta['bounds']['min'][i])<2e-6
        assert abs(max(p[i] for p in points)-meta['bounds']['max'][i])<2e-6
    report.append(dict(id=item['id'],triangles=triangles,parts=len(doc['nodes']),valid=True))
assert len(report)==30
(ROOT/'validation.json').write_text(json.dumps(dict(count=30,all_valid=True,checks=['GLB parse','standalone buffers',
    'joint bindings','voxel grid','finite coordinates','unit normals','triangle winding','nondegenerate triangles',
    'GLB/OBJ bounds parity','metadata bounds','triangle counts','no game integration'],items=report),indent=2),encoding='utf-8')
print('Validated 30 items: GLB/OBJ geometry, winding, grid, bindings and bounds all agree.')
