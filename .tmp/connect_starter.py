from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
p=root/'web/src/assets.js';t=p.read_text(encoding='utf-8')
t=t.replace("import {GLTFLoader}","import {StarterAppearance} from './starter-appearance.js';\nimport {GLTFLoader}",1)
t=t.replace('async load(){await Promise.all','async load(){this.starter=new StarterAppearance(this.loader);await this.starter.load();await Promise.all',1)
t=t.replace('dispose(){const geometries=', 'dispose(){this.starter?.dispose();const geometries=',1)
t=t.replace("if(this.role==='PlayerBase'){this.extras.clear();return;}","if(this.role==='PlayerBase'){this.assets.starter.apply(this,profile);return;}",1)
t=t.replace('if(!o.isMesh)return;matrix.multiplyMatrices','if(!o.isMesh||o.userData.starterItem)return;matrix.multiplyMatrices',1)
p.write_text(t,encoding='utf-8')
for rel in ('web/src/ui.js','python/platformer/town_ui.py'):
 p=root/rel;t=p.read_text(encoding='utf-8');t=t.replace('기본 캐릭터 적용 · 외형 옵션은 저장만','헤어 · 얼굴 · 의상 선택 즉시 적용');p.write_text(t,encoding='utf-8')
p=root/'python/platformer/character.py';t=p.read_text(encoding='utf-8');t=t.replace(' · 준비중','');p.write_text(t,encoding='utf-8')
p=root/'web/shared/course.json';data=json.loads(p.read_text(encoding='utf-8'))
for options in data['appearance'].values():
 for o in options:o['name']=o['name'].replace(' · 준비중','')
p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=root/'web/tests/creation-check.mjs';t=p.read_text(encoding='utf-8');t=t.replace("window.__forest.render.actors.get('self').materials.every(m=>m.name==='PlayerBase_SkinAtlas')","window.__forest.render.actors.get('self').appearanceSelection.top==='sky'&&window.__forest.render.actors.get('self').appearanceSelection.hair==='silver'")
p.write_text(t,encoding='utf-8')
p=root/'web/tests/player-base.mjs';t=p.read_text(encoding='utf-8');t=t.replace('if(o.isMesh)meshes.push(o);','if(o.isMesh&&!o.userData.starterItem)meshes.push(o);');p.write_text(t,encoding='utf-8')
