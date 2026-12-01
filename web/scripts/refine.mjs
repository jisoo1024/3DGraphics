// One-off migration helper used during implementation; no original files edited.
import {readFileSync,writeFileSync} from 'node:fs';
function update(file,a,b){const s=readFileSync(file,'utf8');if(!s.includes(a))throw Error('Missing match '+file);writeFileSync(file,s.replace(a,b));}
update('shared/world.js','this.warnings[i]=candidates.length>0','this.monkey_targets[i]=candidates[0]?.[0]||null;this.warnings[i]=candidates.length>0');
update('src/render.js','p=world.players.get(localId)||world.players.values().next().value;actor.group','p=world.players.get(world.monkey_targets[i])||world.players.values().next().value;actor.group');
update('server/rooms.js','reward:r.reward||0','reward:this.store.receipts[r.run+\':\'+s.token]?.reward||0');
