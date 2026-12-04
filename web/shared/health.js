export const MAX_HP=100,REGEN_SECONDS=5,DAMAGE_LIFETIME=.9;
export function initHealth(p){p.max_hp=MAX_HP;p.hp=MAX_HP;p.regen_elapsed=0;p.damage_rng=0x6d2b79f5;p.last_damage=0;p.damage_age=1;p.damage_pos=[...p.pos];}
export function resetHealth(p){p.hp=p.max_hp;p.regen_elapsed=0;p.damage_age=1;p.last_damage=0;}
export function takeDamage(p){
 // Snapshot the generator state so server reconciliation and replays cannot reroll a hit.
 p.damage_rng=(Math.imul(p.damage_rng,1664525)+1013904223)>>>0;
 p.last_damage=1+p.damage_rng%5;p.hp=Math.max(0,p.hp-p.last_damage);
 p.damage_pos=p.pos.map((v,i)=>v+(i===1?p.body_height+.45:0));p.damage_age=0;p.regen_elapsed=0;
}
export function updateHealth(p,dt){
 p.damage_age=Math.min(1,p.damage_age+dt);
 if(p.hp>=p.max_hp){p.regen_elapsed=0;return;}
 p.regen_elapsed+=dt;
 const amount=Math.floor((p.regen_elapsed+1e-9)/REGEN_SECONDS);
 if(amount){p.hp=Math.min(p.max_hp,p.hp+amount);p.regen_elapsed=Math.max(0,p.regen_elapsed-amount*REGEN_SECONDS);}
}
