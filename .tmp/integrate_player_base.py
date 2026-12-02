from pathlib import Path

root = Path(__file__).resolve().parents[1]
path = root/'web/src/assets.js'
text = path.read_text(encoding='utf-8')
text = text.replace("const paths={Player:","const paths={PlayerBase:'characters/player_base/player_base',Player:",1)
text = text.replace("constructor(assets,role='Player')","constructor(assets,role='PlayerBase')",1)
text = text.replace("appearance(profile){const key=", "appearance(profile){if(this.role==='PlayerBase'){this.extras.clear();return;}const key=",1)
old = "this.pose(state,rope&&!p.climb_input?0:dt,state==='Crouch'?(1.4-p.body_height)/1*.12:undefined);this.fit.scale.x=.8;if(state==='Crouch'){"
new = "const base=this.role==='PlayerBase',poseState=base?({Crouch:'Idle',Climb:'Walk',Hit:p.grounded?'Idle':'Fall'}[state]||state):state;this.pose(poseState,rope&&!p.climb_input?0:dt,!base&&state==='Crouch'?(1.4-p.body_height)/1*.12:undefined);this.fit.scale.x=base?1:.8;if(base?crouch:state==='Crouch'){"
assert old in text
text = text.replace(old,new,1)
path.write_text(text,encoding='utf-8')
for relative in ('web/src/ui.js','python/platformer/town_ui.py'):
    path = root/relative
    text = path.read_text(encoding='utf-8')
    assert '색상만 적용 · 준비중 옵션은 저장' in text
    path.write_text(text.replace('색상만 적용 · 준비중 옵션은 저장','기본 캐릭터 적용 · 외형 옵션은 저장만'),encoding='utf-8')
path = root/'web/tests/creation-check.mjs'
text = path.read_text(encoding='utf-8')
text = text.replace("window.__forest.render.actors.get('self').materials.some(m=>m.name==='Forest_shirt'&&m.color.getHexString()==='82c7ec')", "window.__forest.render.actors.get('self').role==='PlayerBase'&&window.__forest.render.actors.get('self').materials.every(m=>m.name==='PlayerBase_SkinAtlas')")
text = text.replace('live model colors','base model with saved appearance choices')
path.write_text(text,encoding='utf-8')
