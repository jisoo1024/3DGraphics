"""Character option IDs and optional model bindings, separate from UI/rendering."""
from dataclasses import dataclass
import re
import unicodedata


@dataclass(frozen=True)
class AppearanceOption:
    id: str
    name: str
    # (material name, color, optional node prefix). Empty means a saved placeholder.
    bindings: tuple = ()
    model: str | None = None


CATEGORY_NAMES = {'face': '얼굴', 'hair': '헤어스타일', 'top': '상의', 'bottom': '하의', 'shoes': '신발'}
APPEARANCE = {
    'face': (AppearanceOption('clear', '맑은 얼굴'), AppearanceOption('gentle', '온화한 얼굴')),
    'hair': (AppearanceOption('brown', '검정 가르마 머리', (('Forest_hair', '#171b22', None), ('Forest_hair_light', '#56606c', None))),
             AppearanceOption('silver', '은빛 숲 머리', (('Forest_hair', '#a1b6bf', None), ('Forest_hair_light', '#d2dce0', None))),
             AppearanceOption('wave', '물결 머리')),
    'top': (AppearanceOption('forest', '연하늘색 티셔츠', (('Forest_shirt', '#d1edf0', None),)),
            AppearanceOption('sky', '흰색 티셔츠', (('Forest_shirt', '#e6edf1', None),)),
            AppearanceOption('rose', '장미빛 셔츠', (('Forest_shirt', '#df95ac', None),)),
            AppearanceOption('scarf', '보라 스카프와 창')),
    'bottom': (AppearanceOption('navy', '갈색 반바지', (('Forest_pants', '#946843', None),)),
               AppearanceOption('sand', '파란 반바지', (('Forest_pants', '#416da0', None),))),
    'shoes': (AppearanceOption('brown', '베이지 신발', (('Forest_brown_dark', '#baa17d', 'Player_Leg'),)),
              AppearanceOption('blue', '푸른 신발', (('Forest_brown_dark', '#405e88', 'Player_Leg'),)),
              AppearanceOption('boots', '보라색 장화')),
}


def default_appearance():
    return {category: options[0].id for category, options in APPEARANCE.items()}


def validate_appearance(value):
    value = value if isinstance(value, dict) else {}
    return {key: value.get(key) if value.get(key) in {o.id for o in options} else options[0].id
            for key, options in APPEARANCE.items()}


def nickname(value):
    """No server exists: this validates syntax only, never claims uniqueness."""
    if not isinstance(value, str):
        return '', '닉네임을 입력해 주세요.'
    name = unicodedata.normalize('NFC', value).strip()
    if not name:
        return name, '닉네임을 입력해 주세요.'
    if not 2 <= len(name) <= 12:
        return name, '닉네임은 2~12자로 입력해 주세요.'
    if re.fullmatch(r'[가-힣A-Za-z0-9]+', name) is None:
        return name, '완성된 한글·영문·숫자만 사용할 수 있습니다.'
    return name, ''


def make_character(name, appearance=None):
    name, error = nickname(name)
    if error:
        raise ValueError(error)
    return {'nickname': name, 'appearance': validate_appearance(appearance)}


def display_name(profile):
    return (profile.get('character') or {}).get('nickname', '나의 모험가')


def appearance_bindings(profile):
    selected = validate_appearance((profile.get('character') or {}).get('appearance'))
    return tuple(binding for category, options in APPEARANCE.items()
                 for option in options if option.id == selected[category] for binding in option.bindings)
