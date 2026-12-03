"""Shared art layout for the book-framed treehouse character selection."""
SLOTS=((-1.55,1.35,.55),(.65,1.35,.55),(2.85,1.35,.55))
BOXES=[]
def box(size,color,pos):BOXES.append(dict(size=size,color=color,pos=pos))
# A branch bridge: separate planks, end-grain caps, supports and rope posts.
for i in range(30):
    x=-5.8+i*.4
    box((.38,.18,1.15),'#bd9055' if i%2 else '#d8ae6c',(x,1.24,.2))
    box((.30,.21,.08),'#f0d59c',(x,1.20,.82))
box((12,.18,.18),'#69482d',(0,.97,.68))
for x in (-5.3,-2.7,4.7,5.6):
    box((.20,1.55,.20),'#865b34',(x,.48,.20))
    box((.12,.75,.12),'#ad8451',(x,1.64,-.20))
for i in range(24):
    x=-5.3+i*.46
    box((.48,.055,.06),'#d3ba81',(x,1.91-abs(x)*.015,-.20))
# Treehouse at the left edge, with a layered roof and green arched door.
box((1.70,6,1.75),'#85623e',(-4.6,1.6,-.90))
box((2.20,2.2,1.85),'#dfbc75',(-4.6,2.30,-.10))
for i in range(7):box((2.7-i*.21,.18,2.1-i*.15),'#b96c2e' if i<3 else '#d48c3b',(-4.6,3.35+i*.18,-.10))
box((.85,1.45,.08),'#294b37',(-4.6,2.02,.88))
box((.64,1.18,.10),'#477557',(-4.6,1.91,.94))
box((.08,.08,.06),'#efc664',(-4.36,1.92,1.01))
box((.62,.64,.08),'#64482c',(-4.6,2.94,.88))
box((.42,.43,.10),'#a8d4d0',(-4.6,2.94,.94))
box((.06,.45,.06),'#e6cb8f',(-4.6,2.94,1.02))
box((.43,.06,.06),'#e6cb8f',(-4.6,2.94,1.02))
# Low-poly foliage and soft distant clouds, all behind the actual characters.
for x,y,w in ((-5,5.7,3.5),(-3.5,5.1,2.6),(-5.9,4.8,2.7),(5.8,5.4,3.1),(5.7,3.9,2.3)):
    for i in range(3):box((w-.35*abs(i-1),.5,1.7),'#467f54' if i%2 else '#639461',(x,y+i*.32,-2.1))
for x,y in ((-.8,4.8),(2.2,5.5),(4.3,3.7)):
    for i in range(3):box((1.25,.25+i*.08,.5),'#e5f0df',(x+i*.45,y+i*.08,-3.5))
LAYOUT=dict(slots=SLOTS,boxes=BOXES)

class SelectionVisual:
    def __init__(self,resources):
        self.resources=resources;self.static=[resources.instance('selection_art',b['size'],b['color'],b['pos']) for b in BOXES]
        self.static=resources.batch_static(self.static);self.bodies=[];self.key=None
        self.highlight=resources.instance('selection_highlight',(1.30,.035,.80),'#f5d775')

    def sync(self,session,dt):
        from .controller import MovementSettings
        key=(session.revision,session.selection_page)
        if self.key!=key:
            self.key=key;self.bodies=[]
            for slot,c in enumerate(session.roster['characters'][session.selection_page*3:session.selection_page*3+3]):
                if (self.resources.root/'models/characters/player_base/player_base.glb').exists():
                    body=self.resources.base_player(MovementSettings());body.kit.appearance(body,dict(character=c['character'],equipped=c['equipped']))
                    body.pos[:]=SLOTS[slot];body.heading=-.10;body.play('Idle')
                else:
                    import numpy as np
                    body=self.resources.instance('character',(.64,1.4,.64),'#d1edf0',np.array(SLOTS[slot])+(0,.7,0));body.clothing=[]
                self.bodies.append((body,c['id']))
        drawn=list(self.static)
        for body,identity in self.bodies:
            if hasattr(body,'update'):body.update(dt)
            drawn.extend([body]+body.clothing)
            if identity==session.roster['selected_id']:
                self.highlight.pos[:]=body.pos+(0,.015,0);drawn.append(self.highlight)
        return drawn
