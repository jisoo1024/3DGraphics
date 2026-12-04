"""Standalone reference-inspired voxel wardrobe. Python standard library only.

Run this file to rebuild only this asset pack. No game files are modified.
Geometry is joint-local; glTF node translations assemble the neutral rest pose.
"""
import json
import math
import struct
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
G=.02
REST={'HairSocket':(0,1.4,0),'HatSocket':(0,1.4,0),'FaceSocket':(0,1.05,.281),
      'TorsoJoint':(0,.35,0),'LeftArmJoint':(.245,.66,0),'RightArmJoint':(-.245,.66,0),
      'LeftLegJoint':(.115,.35,0),'RightLegJoint':(-.115,.35,0)}
SKIN='#f9cfae';INK='#252631';WHITE='#fff3d6';GOLD='#d8b34b'

def shade(color,factor):
    return '#'+''.join(f'{min(255,round(int(color[i:i+2],16)*factor)):02x}' for i in (1,3,5))

class Vox:
    def __init__(self):self.cells={}
    def box(self,lo,hi,color):
        for x in range(round(lo[0]/G),round(hi[0]/G)):
            for y in range(round(lo[1]/G),round(hi[1]/G)):
                for z in range(round(lo[2]/G),round(hi[2]/G)):self.cells[x,y,z]=color
        return self
    def band(self,y0,y1,w,d,color,bevel=.06,cx=0,cz=0):
        for x in range(round((cx-w)/G),round((cx+w)/G)):
            for z in range(round((cz-d)/G),round((cz+d)/G)):
                if abs((x+.5)*G-cx)+abs((z+.5)*G-cz)>w+d-bevel:continue
                for y in range(round(y0/G),round(y1/G)):self.cells[x,y,z]=color
        return self
    def ellipsoid(self,center,radius,color):
        c=center;r=radius
        for x in range(math.floor((c[0]-r[0])/G),math.ceil((c[0]+r[0])/G)):
            for y in range(math.floor((c[1]-r[1])/G),math.ceil((c[1]+r[1])/G)):
                for z in range(math.floor((c[2]-r[2])/G),math.ceil((c[2]+r[2])/G)):
                    if sum((((p+.5)*G-a)/b)**2 for p,a,b in zip((x,y,z),c,r))<=1:self.cells[x,y,z]=color
        return self
    def cut(self,other):
        for p in other.cells:self.cells.pop(p,None)
        return self
    def shift(self,offset):
        off=[round(v/G) for v in offset];self.cells={tuple(p[i]+off[i] for i in range(3)):c for p,c in self.cells.items()};return self
    def grain(self,color):
        for (x,y,z),c in list(self.cells.items()):
            if c==color and ((x//3+z//4)%5==0 and y%6 in (1,2)):
                self.cells[x,y,z]=shade(color,1.17)
        return self

def surfaces(vox):
    planes={}
    for p,color in vox.cells.items():
        for axis in range(3):
            u,v=(axis+1)%3,(axis+2)%3
            for sign in (-1,1):
                q=list(p);q[axis]+=sign
                if tuple(q) not in vox.cells:
                    planes.setdefault((axis,sign,p[axis]+(sign==1)),{})[p[u],p[v]]=color
    groups=defaultdict(list)
    for (axis,sign,layer),mask in sorted(planes.items()):
        u,v=(axis+1)%3,(axis+2)%3
        while mask:
            a,b=min(mask);color=mask[a,b];w=h=1
            while mask.get((a+w,b))==color:w+=1
            while all(mask.get((a+i,b+h))==color for i in range(w)):h+=1
            for i in range(w):
                for j in range(h):del mask[a+i,b+j]
            quad=[]
            for du,dv in ((0,0),(w,0),(w,h),(0,h)):
                p=[0,0,0];p[axis]=layer;p[u]=a+du;p[v]=b+dv;quad.append([round(x*G,6) for x in p])
            if sign<0:quad.reverse()
            normal=[0,0,0];normal[axis]=sign;groups[color].append((quad,normal))
    return groups

ITEMS=[]
def export(category,name,label,parts,inspiration):
    folder=ROOT/category;folder.mkdir(parents=True,exist_ok=True)
    binary=bytearray();views=[];accessors=[];meshes=[];nodes=[];materials=[];colors={};bindings={}
    obj=[f'mtllib {name}.mtl'];obj_offset=0;world_points=[];triangles=0;part_info=[]
    def acc(values,kind,component=5126,bounds=False):
        while len(binary)%4:binary.append(0)
        start=len(binary);flat=[c for row in values for c in (row if isinstance(row,(list,tuple)) else [row])]
        binary.extend(struct.pack('<'+('f' if component==5126 else 'I')*len(flat),*flat))
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(binary)-start))
        a=dict(bufferView=len(views)-1,componentType=component,count=len(values),type=kind)
        if bounds:a.update(min=[min(p[i] for p in values) for i in range(3)],max=[max(p[i] for p in values) for i in range(3)])
        accessors.append(a);return len(accessors)-1
    for part,joint,vox in parts:
        assert vox.cells,(name,part)
        primitives=[];offset=REST[joint];part_points=[];part_triangles=0
        for color,faces in sorted(surfaces(vox).items()):
            if color not in colors:
                colors[color]=len(materials);rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
                linear=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
                materials.append(dict(name='Voxel_'+color[1:],pbrMetallicRoughness=dict(baseColorFactor=linear+[1],metallicFactor=0,roughnessFactor=1)))
            positions=[];normals=[];indices=[]
            for quad,n in faces:
                start=len(positions);positions.extend(quad);normals.extend([n]*4)
                indices.extend(start+i for i in (0,1,2,0,2,3))
            primitives.append(dict(attributes=dict(POSITION=acc(positions,'VEC3',bounds=True),NORMAL=acc(normals,'VEC3')),
                                   indices=acc(indices,'SCALAR',5125),material=colors[color]))
            obj.append(f'g {part}');obj.append('usemtl Voxel_'+color[1:])
            for p in positions:obj.append('v '+' '.join(f'{p[i]+offset[i]:.6f}' for i in range(3)))
            for k in range(0,len(indices),3):obj.append('f '+' '.join(str(obj_offset+i+1) for i in indices[k:k+3]))
            obj_offset+=len(positions);part_triangles+=len(indices)//3;part_points.extend(positions)
            world_points.extend([[p[i]+offset[i] for i in range(3)] for p in positions])
        meshes.append(dict(name=part,primitives=primitives));bindings[part]=joint
        nodes.append(dict(name=part,mesh=len(meshes)-1,translation=offset,
                          extras=dict(bind_joint=joint,reset_translation_on_bind=True)))
        triangles+=part_triangles
        part_info.append(dict(node=part,joint=joint,triangles=part_triangles,voxels=len(vox.cells),rest_translation=offset))
    doc=dict(asset=dict(version='2.0',generator='Reference voxel wardrobe 01'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],
             nodes=nodes,meshes=meshes,materials=materials,buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=accessors)
    payload=json.dumps(doc,separators=(',',':')).encode();payload+=b' '*(-len(payload)%4)
    binary.extend(b'\0'*(-len(binary)%4))
    glb=struct.pack('<III',0x46546c67,2,28+len(payload)+len(binary))+struct.pack('<II',len(payload),0x4e4f534a)+payload+struct.pack('<II',len(binary),0x004e4942)+binary
    (folder/(name+'.glb')).write_bytes(glb)
    (folder/(name+'.obj')).write_text('\n'.join(obj)+'\n',encoding='utf-8')
    mtl=[]
    for color in colors:
        rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
        mtl.extend(['newmtl Voxel_'+color[1:],'Kd '+' '.join(f'{c:.6f}' for c in rgb),'Ka 0 0 0','Ks 0 0 0','Ns 0',''])
    (folder/(name+'.mtl')).write_text('\n'.join(mtl),encoding='utf-8')
    metadata=dict(id=name,label=label,category=category,rig_standard='player_base_v1',voxel_grid=G,
                  coordinate_system='Y-up, +Z front, metres',bindings=bindings,parts=part_info,triangles=triangles,
                  bounds=dict(min=[min(p[i] for p in world_points) for i in range(3)],max=[max(p[i] for p in world_points) for i in range(3)]),
                  inspiration=inspiration,game_connected=False,
                  binding_note='Mesh vertices are joint-local. Clear each node translation before parenting it to its bind_joint.')
    (folder/(name+'.json')).write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    ITEMS.append(dict(id=name,label=label,category=category,model=f'{category}/{name}.glb',metadata=f'{category}/{name}.json',triangles=triangles))
    print(f'{category}/{name}: {triangles} triangles')

def dome(color):
    v=Vox()
    for a,b,w,d in ((-.06,.02,.44,.34),(.02,.12,.46,.36),(.12,.22,.42,.32),(.22,.28,.34,.26)):
        v.band(a,b,w,d,color,.10)
    v.cut(Vox().band(-.12,.18,.40,.30,color,.10));return v

def hats():
    v=dome('#f1e8d9')
    v.box((-.50,.00,-.12),(-.40,.16,.14),'#ddcfc4').box((.40,.00,-.12),(.50,.16,.14),'#ddcfc4')
    for x,dy in ((-.24,0),(.20,.06)):
        v.band(.22,.60+dy,.10,.08,'#f1e8d9',.04,cx=x).band(.60+dy,.68+dy,.06,.06,'#f1e8d9',.02,cx=x)
        v.box((x-.04,.30,.075),(x+.04,.59+dy,.095),'#e6a3ac')
    export('hats','rabbit_hood','토끼 귀 후드',[('RabbitHood','HatSocket',v)],'흰 토끼 모자와 분홍 귀 안쪽')
    v=Vox().band(-.04,.04,.43,.32,'#553e31',.12).cut(Vox().band(-.08,.08,.38,.27,INK,.10))
    for side in (-1,1):
        for i in range(6):
            x=side*(.28+i*.012);w=.12-i*.015
            v.box((x-w,.02+i*.04,-.06),(x+w,.06+i*.04,.10),'#a36d36')
            if i<4:v.box((x-w*.45,.04+i*.04,.101),(x+w*.45,.08+i*.04,.121),'#e7bdab')
    export('hats','cat_ear_band','갈색 고양이 귀 머리띠',[('CatEars','HatSocket',v)],'갈색 고양이 귀 장식')
    v=dome('#775738');v.band(-.05,.03,.46,.35,'#c4ac77',.10)
    for x in (-.18,.18):
        v.box((x-.14,-.06,.30),(x+.14,.12,.40),'#473d33').box((x-.10,-.02,.40),(x+.10,.08,.42),'#a6d2d7')
        v.box((x-.07,.04,.42),(x-.01,.08,.44),WHITE)
    v.box((-.04,.00,.37),(.04,.05,.41),GOLD)
    export('hats','aviator_goggles','고글 비행 모자',[('AviatorCap','HatSocket',v)],'갈색 비행 모자와 큰 둥근 고글의 각진 재해석')
    v=dome('#92b6ac');v.band(-.08,.02,.46,.36,'#e2d7ba',.10)
    for x in range(-20,21,4):v.box((x*G,-.08,.31),(x*G+.02,.02,.37),'#baccc0')
    v.ellipsoid((0,.32,0),(.10,.10,.10),'#d8dfce')
    export('hats','mint_beanie','민트 니트 모자',[('Beanie','HatSocket',v)],'민트색 둥근 니트 모자')
    v=dome('#eee7d5');v.band(-.06,.00,.46,.36,'#263e54',.10)
    v.band(-.08,-.04,.40,.46,'#263e54',.10,cz=.12)
    v.box((-.07,.02,.34),(.07,.16,.38),GOLD).box((-.03,.00,.38),(.03,.18,.40),GOLD)
    export('hats','captain_cap','흰색 선장 모자',[('CaptainCap','HatSocket',v)],'흰색 제복 모자와 금색 문장')
    v=dome('#526b35');v.band(.08,.20,.49,.38,'#76964a',.12,cx=-.07)
    v.band(-.07,.00,.43,.33,'#334b2d',.08)
    for i in range(5):v.box((.29-i*.02,.12+i*.04,.21),(.35-i*.02,.18+i*.04,.25),'#b36345')
    export('hats','forest_beret','숲빛 베레모',[('ForestBeret','HatSocket',v)],'초록 베레모와 깃털 장식')
    v=Vox().band(-.04,.02,.57,.44,'#c7aa60',.16).band(.02,.20,.37,.28,'#d8bb70',.10)
    v.cut(Vox().band(-.10,.14,.32,.23,INK,.08)).band(.02,.07,.39,.30,'#7c6c35',.10)
    export('hats','straw_hat','숲 소풍 밀짚모자',[('StrawHat','HatSocket',v)],'넓은 챙의 갈색 밀짚모자')
    v=Vox().band(-.03,.03,.43,.32,'#496b32',.10).cut(Vox().band(-.08,.08,.38,.27,INK,.08))
    for i,x in enumerate((-.32,-.16,0,.16,.32)):
        y=.02+(1-abs(x)/.32)*.06;z=.31-abs(x)*.12;c=('#e69ca7','#e2cc70','#d6b4de')[i%3]
        v.box((x-.08,y+.02,z),(x+.08,y+.08,z+.06),c).box((x-.04,y-.02,z),(x+.04,y+.12,z+.06),c)
        v.box((x-.02,y+.04,z+.06),(x+.02,y+.08,z+.08),GOLD)
    export('hats','flower_crown','파스텔 꽃 화관',[('FlowerCrown','HatSocket',v)],'꽃 화관, 이마 위 작은 꽃과 잎')

def hair_shell(color,style):
    v=Vox()
    for a,b,w,d in ((.18,.30,.40,.30),(.30,.54,.42,.32),(.54,.64,.38,.30),(.64,.72,.32,.24),(.72,.76,.24,.18)):
        v.band(a,b,w,d,color,.08)
    inner=Vox()
    for a,b,w,d in ((.08,.26,.40,.30),(.26,.52,.38,.30),(.52,.60,.34,.26),(.60,.68,.28,.22)):
        inner.band(a,b,w,d,color,.08)
    v.cut(inner).cut(Vox().box((-.32,.10,.06),(.32,.48,.42),color))
    for i,x in enumerate((-.28,-.14,0,.14,.28)):
        low=(.44,.52,.56,.50,.40)[i] if style!='bob' else .46
        v.box((x-.06,low,.28),(x+.06,.62,.34),color)
    return v

def hairs():
    specs=[('golden_spikes','골드 뾰족머리','#c6a23d','spike'),('crimson_spikes','레드 뾰족머리','#aa3645','spike'),
           ('teal_spikes','청록 스파이크','#399f9e','spike'),('raven_bob','검은 단발','#242b32','bob'),
           ('chestnut_swept','밤색 가르마','#794b34','swept'),('golden_curls','금빛 웨이브','#c7a03b','curls'),
           ('pink_twin_buns','분홍 양갈래 번','#d48b9d','buns'),('silver_long','은빛 긴 머리','#a7b2bd','long')]
    for name,label,color,style in specs:
        v=hair_shell(color,style)
        if style=='spike':
            for x,z,h in ((-.28,0,.18),(-.12,-.12,.26),(.04,.04,.24),(.22,-.08,.20),(.02,-.24,.18)):
                for i in range(round(h/G)):
                    w=max(.02,.10-i*.008);v.box((x-w,.66+i*G,z-w),(x+w,.68+i*G,z+w),color)
        if style=='swept':
            for i in range(7):v.box((-.30+i*.07,.46+i*.018,.28),(-.18+i*.07,.66,.36),color)
        if style in ('long','curls'):
            v.box((-.32,-.12,-.30),(.32,.34,-.24),color)
            for side in (-1,1):
                for i in range(5):
                    x=side*(.34+(i%2)*.04);y=.28-i*.09
                    v.band(y-.09,y+.03,.08,.16,color,.04,cx=x,cz=-.10)
        if style=='buns':
            for side in (-1,1):
                v.ellipsoid((side*.39,.56,-.10),(.15,.16,.15),color)
                v.band(.22,.30,.10,.12,color,.04,cx=side*.38,cz=-.16)
                v.box((side*.40-.05,.32,.02),(side*.40+.05,.40,.06),'#a45b77')
        if style=='bob':
            for side in (-1,1):v.box((side*.37-.05,.12,-.24),(side*.37+.05,.38,.12),color)
        v.grain(color).shift((0,-.68,0))
        export('hair',name,label,[('Hair','HairSocket',v)],'소스 이미지의 '+label+' 실루엣을 2cm voxel로 단순화')

def torso(color):
    v=Vox().band(-.02,.30,.22,.16,color,.04).band(.30,.38,.18,.14,color,.04)
    inner=Vox().band(-.06,.30,.18,.12,INK,.04).band(.30,.42,.12,.09,INK,.02)
    return v.cut(inner)

def outfits():
    specs=[('sailor_mint','민트 세일러','#c3ddd4','#355c62','sailor'),('navy_captain','남색 선장 제복','#344e68','#d8b34b','captain'),
           ('rose_dress','장미 리본 원피스','#ce8b9a','#f5e2cc','dress'),('forest_ranger','숲 여행자','#67824a','#d8c18f','ranger'),
           ('red_cape_tunic','붉은 망토 튜닉','#eee0bb','#a54748','cape'),('striped_summer','파랑 줄무늬 여름옷','#e8e3cf','#498ba3','stripe'),
           ('cream_pajamas','크림 잠옷','#e9d8bc','#a4c6bd','pajama'),('sky_wizard_robe','하늘 마법사 로브','#6b9eba','#ece1c2','robe')]
    for name,label,color,trim,style in specs:
        v=torso(color)
        v.box((-.22,.00,.14),(.22,.04,.18),trim)
        if style in ('sailor','captain'):
            v.box((-.18,.28,.14),(.18,.34,.18),trim)
            for x in (-.10,.08):v.box((x,.18,.16),(x+.04,.28,.20),trim)
            v.box((-.03,.16,.18),(.03,.30,.22),'#b76156' if style=='sailor' else GOLD)
        elif style=='stripe':
            for y in (.06,.14,.22):v.box((-.22,y,.14),(.22,y+.04,.18),trim)
        else:
            v.box((-.02,.04,.16),(.02,.30,.18),trim)
            for y in (.10,.18,.26):v.box((.04,y,.16),(.06,y+.02,.20),GOLD)
        if style=='ranger':
            v.box((-.24,.14,.17),(.24,.19,.21),'#79533b').box((-.08,.12,.20),(.00,.20,.24),GOLD)
        if style in ('dress','robe'):
            for a,b,w,d in ((-.22,-.14,.30,.20),(-.14,-.04,.28,.18),(-.04,.04,.24,.16)):
                v.band(a,b,w,d,color,.06)
            v.cut(Vox().band(-.24,-.02,.18,.12,INK,.04))
            v.band(-.23,-.19,.30,.20,trim,.06)
            if style=='dress':
                v.box((-.12,.03,.17),(.12,.09,.23),trim).box((-.04,-.01,.20),(.04,.13,.25),trim)
        if style=='cape':
            for i in range(8):v.box((-.22-i*.01,.30-i*.06,-.21),(.22+i*.01,.36-i*.06,-.17),trim)
            v.box((-.18,.30,-.18),(.18,.38,.12),trim)
        parts=[('OutfitTorso','TorsoJoint',v)]
        for side in ('Left','Right'):
            sleeve=Vox().band(-.20,.04,.11,.12,color,.04)
            sleeve.cut(Vox().band(-.24,.08,.08,.08,INK,.02))
            sleeve.band(-.20,-.16,.11,.12,trim,.04)
            parts.append((side+'Sleeve',side+'ArmJoint',sleeve))
            pants=Vox().band(-.25,.02,.105,.12,trim if style in ('sailor','stripe') else shade(color,.66),.04)
            pants.cut(Vox().band(-.27,.05,.08,.08,INK,.02))
            parts.append((side+'Bottom',side+'LegJoint',pants))
        export('outfits',name,label,parts,'참고 코디의 '+label+' 색 조합과 칼라·장식, 무기 제외')

def eyes():
    specs=[('blue_clear','맑은 파란 눈','#4d91bd','clear'),('violet_soft','부드러운 보라 눈','#9270af','soft'),
           ('emerald_calm','차분한 초록 눈','#5a9773','soft'),('amber_bright','반짝이는 호박 눈','#bd9147','clear'),
           ('crimson_sharp','또렷한 붉은 눈','#ad5b67','sharp'),('smile_arc','웃는 초승달 눈',INK,'smile')]
    for name,label,color,style in specs:
        v=Vox()
        for side in (-1,1):
            center=side*.16
            if style=='smile':
                for i in range(6):
                    y=.02+(.04 if i in (2,3) else .02 if i in (1,4) else 0)
                    v.box((center-.06+i*.02,y,.002),(center-.04+i*.02,y+.02,.022),INK)
                continue
            rows=['.####.','######','######','######','######','######','.####.']
            if style=='sharp':rows=['######','.#####','######','######','######','.####.']
            for j,row in enumerate(rows):
                for i,cell in enumerate(row):
                    if cell!='#':continue
                    c=INK
                    if 1<=i<=4 and 2<=j<=5:c=color
                    if 2<=i<=3 and 2<=j<=4:c=shade(color,.42)
                    if (i,j) in ((1,1),(2,1),(1,2)):c=WHITE
                    if (i,j)==(4,5):c=shade(color,1.40)
                    x=center-.06+i*.02;y=.08-j*.02
                    v.box((x,y,.002),(x+.02,y+.02,.022),c)
            if style in ('soft','sharp'):
                x=center+side*.06
                v.box((min(x,x+side*.04),.06,.002),(max(x,x+side*.04),.08,.022),INK)
            v.box((center-.06,.14,.002),(center+.06,.16,.022),shade(color,.48))
        export('eyes',name,label,[('Eyes','FaceSocket',v)],'도트 윤곽·홍채·하이라이트를 독립된 얇은 voxel 메시로 제작')

if __name__=='__main__':
    hats();hairs();outfits();eyes()
    manifest=dict(name='Reference Voxel Wardrobe 01',rig_standard='player_base_v1',voxel_grid=G,
                  game_connected=False,counts={k:sum(i['category']==k for i in ITEMS) for k in ('hats','hair','outfits','eyes')},
                  rest_joints=REST,items=ITEMS,
                  omitted=['pets','weapons','wings','floating effects','exact sprite replication'],
                  notes=['Reference-inspired adaptations; original sprites remain untouched.',
                         'Static rigid joint pieces, no skinning or animations.',
                         'Large hairstyles and enclosing hats may need hair hiding when integrated.'])
    (ROOT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Exported {len(ITEMS)} independent items to {ROOT}')
