"""Version 3 roster; the gameplay profile stays a separate, flat value."""
from copy import deepcopy
from uuid import uuid4
from .save import defaults, validate
from .character import make_character

def record(profile):
    p=validate(dict(version=2,**{k:v for k,v in profile.items() if k!='version'}))
    return {k:v for k,v in p.items() if k not in ('options','version')}

def normalize(value):
    if not isinstance(value,dict) or value.get('version')!=3:
        p=validate(value or defaults())
        return dict(version=3,characters=[dict(id='legacy',**record(p))] if p['character'] else [],
                    selected_id='legacy' if p['character'] else None,options=p['options'],legacy=None if p['character'] else record(p))
    options=validate(dict(version=2,options=value.get('options',{})))['options']
    characters=[];ids=set()
    for entry in value.get('characters',[]) if isinstance(value.get('characters'),list) else []:
        if not isinstance(entry,dict) or not isinstance(entry.get('id'),str) or not entry['id'] or entry['id'] in ids:continue
        data=record(entry)
        if not data['character']:continue
        ids.add(entry['id']);characters.append(dict(id=entry['id'],**data))
    selected=value.get('selected_id')
    return dict(version=3,characters=characters,selected_id=selected if selected in ids else characters[0]['id'] if characters else None,
                options=options,legacy=record(value['legacy']) if value.get('legacy') else None)

def selected_profile(roster):
    p=next((c for c in roster['characters'] if c['id']==roster['selected_id']),roster.get('legacy') or {})
    return validate(dict(version=2,**{k:v for k,v in p.items() if k not in ('version','options')},options=roster['options']))

def update_profile(roster,profile):
    out=deepcopy(roster);out['options']=deepcopy(profile['options'])
    for i,c in enumerate(out['characters']):
        if c['id']==out['selected_id']:
            out['characters'][i]=dict(id=c['id'],**record(profile));break
    else:out['legacy']=record(profile)
    return normalize(out)

def add_character(roster,name,appearance=None):
    out=deepcopy(roster);p=dict(out.get('legacy') or record(defaults()))
    p['character']=make_character(name,appearance);identity=uuid4().hex
    out['characters'].append(dict(id=identity,**record(p)));out['selected_id']=identity;out['legacy']=None
    return normalize(out)

def select_character(roster,identity):
    if not any(c['id']==identity for c in roster['characters']):raise ValueError('캐릭터를 선택해 주세요.')
    out=deepcopy(roster);out['selected_id']=identity;return out

def delete_character(roster,identity):
    if not any(c['id']==identity for c in roster['characters']):raise ValueError('삭제할 캐릭터가 없습니다.')
    out=deepcopy(roster);out['characters']=[c for c in out['characters'] if c['id']!=identity]
    if out['selected_id']==identity:out['selected_id']=out['characters'][0]['id'] if out['characters'] else None
    return normalize(out)
