"""Deterministic pixel grass landing surfaces, bark and wooden bridges."""
from pathlib import Path
import math
import random

from PIL import Image, ImageDraw, ImageEnhance

OUT = Path(__file__).resolve().parents[1] / 'assets/textures/platforms'
SIZE = 1024
rng = random.Random(731)


def line(draw, points, color, width):
    draw.line(points, fill=color, width=width, joint='curve')


def vine(draw, points, leaves=True):
    # Dark outline and a warm sunlit ridge give the stems a wrapped appearance.
    line(draw, [(x+3, y+5) for x,y in points], '#493c25', 19)
    line(draw, points, '#294b25', 16)
    line(draw, [(x-2, y-2) for x,y in points], '#65843a', 10)
    line(draw, [(x-3, y-3) for x,y in points], '#9aa34c', 3)
    if not leaves:
        return
    for i in range(15, len(points)-12, 27):
        x,y = points[i]
        dx,dy = points[i+2][0]-x,points[i+2][1]-y
        angle = math.atan2(dy,dx)
        for side in (-1,1):
            a = angle + side*1.05
            length = rng.uniform(56,79)
            ux,uy = math.cos(a),math.sin(a)
            tip = (x+ux*length,y+uy*length)
            mid = (x+ux*length*.48,y+uy*length*.48)
            w = length*.34
            poly = [(x,y),(mid[0]-uy*w,mid[1]+ux*w),tip,
                    (mid[0]+uy*w,mid[1]-ux*w),(x,y)]
            draw.polygon(poly, fill='#284b28')
            draw.polygon([(x,y),(mid[0]-uy*(w-3),mid[1]+ux*(w-3)),tip],fill='#668d37')
            draw.polygon([(x,y),(mid[0]+uy*(w-3),mid[1]-ux*(w-3)),tip],fill='#38672c')
            line(draw, [(x,y),tip], '#9bab59', 2)


def wood_top():
    im = Image.new('RGB',(SIZE,SIZE),'#956b3c')
    d = ImageDraw.Draw(im)
    # An uneven cross-section, with nested rings and broad worn grain.
    for r in range(760,10,-22):
        pts=[]
        for i in range(361):
            a=i*math.tau/360
            wobble=1+.025*math.sin(5*a)+.018*math.sin(9*a+.4)
            pts.append((475+math.cos(a)*r*wobble,540+math.sin(a)*r*.88*wobble))
        line(d,pts,rng.choice(['#805831','#896237','#aa8047','#b58a4e']),rng.choice([2,3,5]))
    for r in (69,139,239,352,467,587,701):
        pts=[]
        for i in range(401):
            a=i*math.tau/400
            rr=r*(1+.028*math.sin(5*a)+.015*math.sin(9*a+.4))
            pts.append((475+math.cos(a)*rr,540+math.sin(a)*rr*.88))
        line(d,[(x+3,y+3) for x,y in pts],'#bf9557',4)
        line(d,pts,'#78532f',5)
    # Bark edging and sparse moss stay at the rim so the wood remains readable.
    for inset,width,color in [(0,28,'#473b25'),(17,19,'#626435'),(29,7,'#8d9550')]:
        d.rectangle((inset,inset,SIZE-1-inset,SIZE-1-inset),outline=color,width=width)
    for _ in range(330):
        edge=rng.randrange(4);x=rng.randrange(SIZE);y=rng.randrange(10,46)
        if edge==1:x,y=y,x
        elif edge==2:y=SIZE-y
        elif edge==3:x,y=SIZE-y,x
        r=rng.randrange(2,8)
        d.ellipse((x-r,y-r,x+r,y+r),fill=rng.choice(['#537137','#738846','#9d9e54']))
    for a in (.35,2.4,4.6):
        pts=[]
        for i in range(75):
            r=390+i*4
            pts.append((475+math.cos(a+.012*math.sin(i*.17))*r,
                        540+math.sin(a+.012*math.sin(i*.17))*r*.88))
        line(d,pts,'#654729',4)
    # One off-centre stem enters from the left and curls into the upper corner.
    # Leave the right and lower edges open rather than framing all four sides.
    vine(d,[(i*4,148+65*math.sin(i/29)+i*.24) for i in range(166)])
    vine(d,[(105+38*math.sin(i/22),i*4) for i in range(91)])
    pts=[]
    for i in range(110):
        a=i*.055;r=58*(1-i/135)
        pts.append((605+math.cos(a)*r,235+math.sin(a)*r))
    vine(d,pts,False)
    return im


def bark():
    im=Image.new('RGB',(SIZE,SIZE),'#765133');d=ImageDraw.Draw(im)
    for x in range(-60,SIZE+60,33):
        pts=[(x+10*math.sin(y/91+x)+5*math.sin(y/43),y) for y in range(0,SIZE+1,4)]
        line(d,[(a+10,b) for a,b in pts],'#a17943',12)
        line(d,pts,'#4a3826',7)
        line(d,[(a-3,b) for a,b in pts],'#bd9151',2)
    # A few elongated knots interrupt the bark grooves.
    for x,y in [(210,420),(710,680),(480,140)]:
        for r in range(48,5,-9):
            d.ellipse((x-r*.55,y-r*1.7,x+r*.55,y+r*1.7),outline='#513b27',width=4)
    vine(d,[(i*4,450+155*math.sin(i*math.tau/256)) for i in range(257)])
    vine(d,[(i*4,960+48*math.sin(i*math.tau/256)) for i in range(257)],False)
    # An uneven turf fringe hangs over the timber without hiding its thickness.
    for x in range(0,SIZE,16):
        height=32+int(35*(1+math.sin(x*.049))*.5)+rng.randrange(0,30)
        d.rectangle((x,0,x+15,height),fill='#4d8528')
        d.rectangle((x,0,x+15,18),fill='#8dbc42')
        if x%48==0:d.rectangle((x+3,15,x+11,height+18),fill='#659d2e')
    return im


def wood_ground():
    """Seamless longitudinal grain, without the small platform's framed rings."""
    im=Image.new('RGB',(SIZE,SIZE),'#88633b');d=ImageDraw.Draw(im)
    for x in range(-64,SIZE+65,29):
        pts=[(x+13*math.sin(y*math.tau/SIZE)+6*math.sin(y*math.tau*3/SIZE+x),y)
             for y in range(0,SIZE+1,4)]
        line(d,[(a+5,b) for a,b in pts],'#a57b45',5)
        line(d,pts,'#76512f',6)
    return im


def bridge():
    im=wood_ground();d=ImageDraw.Draw(im)
    # Plank seams are painted into the one landing surface, never overlaid faces.
    for i in range(1,7):
        y=round(i*SIZE/7)
        line(d,[(0,y),(SIZE,y)],'#402f20',12)
        line(d,[(0,y+12),(SIZE,y+12)],'#b18a50',5)
    return im


def grass(framed=False):
    """Broad readable pixel clusters, with a sunlit rim on jump platforms."""
    randomizer=random.Random(217 if framed else 816)
    im=Image.new('RGB',(64,64),'#408b25' if framed else '#2d4e26')
    d=ImageDraw.Draw(im)
    palette=['#347b22','#499725','#60a82c','#408b25','#357222'] if framed else ['#2a4824','#315127','#36582a','#294723','#304e26']
    for _ in range(240):
        x=randomizer.randrange(64);y=randomizer.randrange(64)
        w=randomizer.choice((2,3,4));h=randomizer.choice((1,2,3))
        d.rectangle((x,y,x+w,y+h),fill=randomizer.choice(palette))
    for _ in range(70):
        x=randomizer.randrange(64);y=randomizer.randrange(64)
        d.line([(x-1,y+1),(x,y-1),(x,y+1),(x+2,y)],fill='#83c53e' if framed else '#426331',width=1)
    if framed:
        d.rectangle((0,0,63,63),outline='#335b23',width=1)
        # Chunky irregular blades define the true landing edge on every side.
        for n in range(1,63,3):
            length=randomizer.choice((2,3,4))
            for points in [(n,1,n+1,length),(1,n,length,n+1),(n,62-length,n+1,62),(62-length,n,62,n+1)]:
                d.rectangle(points,fill='#82c63b' if n%2 else '#66ab30')
    return im.resize((SIZE,SIZE),Image.Resampling.NEAREST)


def top():return grass(True)
def ground():return grass(False)


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for name,source in [('top',top()),('bark',bark()),('ground',ground()),('bridge',bridge())]:
        # Paint into a small pixel grid and retain a compact, earthy palette.
        source=ImageEnhance.Brightness(source).enhance(1.0 if name=='top' else .88 if name=='ground' else .64)
        source=source.resize((64,64),Image.Resampling.BOX).quantize(colors=24)
        source.resize((SIZE,SIZE),Image.Resampling.NEAREST).save(OUT/f'wood-ivy-{name}.png',optimize=True)
    print(f'Wrote platform patterns to {OUT}')
