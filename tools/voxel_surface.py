"""Shared 2cm lattice and deterministic greedy surface extraction (no buried faces).

Coordinates are joint-local Y-up. Rest transforms need not lie on the lattice.
Closed surfaces deliberately retain joint end caps for rigid animation.
"""

GRID = .02

def box(lo, hi):
    return {(x,y,z) for x in range(round(lo[0]/GRID),round(hi[0]/GRID))
            for y in range(round(lo[1]/GRID),round(hi[1]/GRID))
            for z in range(round(lo[2]/GRID),round(hi[2]/GRID))}

def bands(rings, center=(0,0,0)):
    cells=set()
    for (y,w,d,b), upper in zip(rings,rings[1:]):
        for c in box((-w+center[0],y+center[1],-d+center[2]),
                     (w+center[0],upper[0]+center[1],d+center[2])):
            x,z=abs((c[0]+.5)*GRID-center[0]),abs((c[2]+.5)*GRID-center[2])
            if x+z <= w+d-b+1e-8: cells.add(c)
    return cells

def surface(cells, mirror_x=False):
    """Merge coplanar exposed unit faces; shared coordinates are welded."""
    planes={}
    for c in sorted(cells):
        for axis in range(3):
            u,v=(axis+1)%3,(axis+2)%3
            for sign in (-1,1):
                n=list(c);n[axis]+=sign
                if tuple(n) not in cells:
                    if mirror_x and (c[0]<0 if axis!=0 else c[0]+(sign==1)<=0):
                        continue
                    key=(axis,sign,c[axis]+(sign==1))
                    planes.setdefault(key,set()).add((c[u],c[v]))
    vertices=[];faces=[];lookup={}
    for (axis,sign,level),mask in sorted(planes.items()):
        u,v=(axis+1)%3,(axis+2)%3
        while mask:
            a,b=min(mask);w=1
            while (a+w,b) in mask:w+=1
            h=1
            while all((a+i,b+h) in mask for i in range(w)):h+=1
            mask.difference_update((a+i,b+j) for i in range(w) for j in range(h))
            face=[]
            for i,j in ((a,b),(a+w,b),(a+w,b+h),(a,b+h)):
                p=[0,0,0];p[axis]=level;p[u]=i;p[v]=j;p=tuple(p)
                if p not in lookup:lookup[p]=len(vertices);vertices.append(tuple(t*GRID for t in p))
                face.append(lookup[p])
            faces.append(tuple(face if sign==1 else face[::-1]))
    if mirror_x:
        original=list(faces); reflected={}
        for i,p in enumerate(vertices.copy()):
            key=tuple(round(t/GRID) for t in (-p[0],p[1],p[2]))
            if key not in lookup:
                lookup[key]=len(vertices);vertices.append(tuple(t*GRID for t in key))
            reflected[i]=lookup[key]
        faces.extend(tuple(reflected[i] for i in reversed(f)) for f in original)
    return vertices,faces
