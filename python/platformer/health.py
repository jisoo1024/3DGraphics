"""Integer damage and recovery, deterministic across snapshots and both runtimes."""
MAX_HP=100
REGEN_SECONDS=5
DAMAGE_LIFETIME=.9

def init_health(p):
    p.max_hp=p.hp=MAX_HP
    p.regen_elapsed=0.0
    p.damage_rng=0x6d2b79f5
    p.last_damage=0
    p.damage_age=1.0
    p.damage_pos=p.pos.copy()

def reset_health(p):
    p.hp=p.max_hp
    p.regen_elapsed=0.0
    p.damage_age=1.0
    p.last_damage=0

def take_damage(p):
    p.damage_rng=(p.damage_rng*1664525+1013904223)&0xffffffff
    p.last_damage=1+p.damage_rng%5
    p.hp=max(0,p.hp-p.last_damage)
    p.damage_pos=p.pos.copy()
    p.damage_pos[1]+=p.body_height+.45
    p.damage_age=p.regen_elapsed=0.0

def update_health(p,dt):
    p.damage_age=min(1.0,p.damage_age+dt)
    if p.hp>=p.max_hp:
        p.regen_elapsed=0.0
        return
    p.regen_elapsed+=dt
    amount=int((p.regen_elapsed+1e-9)//REGEN_SECONDS)
    if amount:
        p.hp=min(p.max_hp,p.hp+amount)
        p.regen_elapsed=max(0,p.regen_elapsed-amount*REGEN_SECONDS)
