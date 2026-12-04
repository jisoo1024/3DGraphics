"""Replaceable village layout, facilities, residents and common E targeting."""
from dataclasses import dataclass
import math

from .controller import StaticBox
from .stages import Stage, Rope, platform


@dataclass(frozen=True)
class Facility:
    id: str
    name: str
    prompt: str
    action: str
    pos: tuple
    color: str
    radius: float = 2.1
    npc_role: str = 'Player'
    dialogue: str = ''


@dataclass(frozen=True)
class House:
    id: str
    pos: tuple
    color: str
    model_role: str | None = None  # optional Resources manifest role for a whole building


FACILITIES = (
    Facility('shop', '이끼바늘 상점', '상점 입장', 'shop', (-5, 0, 4), '#e6ba76'),
    Facility('ranking', '숲의 기록판', '랭킹 확인', 'ranking', (0, 0, 1), '#83c7e2'),
    Facility('rename', '이름의 샘', '닉네임 변경', 'rename', (5, 0, 4), '#c2a0df'),
    Facility('challenge', '인내의 숲 입구', '기존 도전 시작', 'start', (0, 0, -3.5), '#a4dfa4'),
    Facility('salon','미용실','헤어 스타일 보기','salon',(-10.5,0,7.2),'#a7c58d'),
    Facility('clinic','성형외과','눈 모양 보기','clinic',(10.5,0,7.2),'#c6b0db'),
    Facility('resident', '가지 위 요정', '대화', 'dialogue', (4.8, 3.6, -3.8), '#c9e6b5',
             dialogue='별빛나무 마을에 온 걸 환영해요. 숲의 입구에서 인내의 숲 도전을 시작할 수 있어요. 상점과 기록판, 이름지기는 아래 광장에 있답니다.'),
)
HOUSES = (House('shop', (-7.5, 0, 1.8), '#83a862'), House('rename', (7.5, 0, 1.8), '#9e85bc'),
          House('upper_left', (-7, 3.6, -6), '#8bac70'), House('upper_right', (6.5, 3.6, -6), '#83a7af'))
HOUSES += (House('salon',(-10.5,0,4.6),'#a0bd7a'),House('clinic',(10.5,0,4.6),'#b39bc9'))
TREES = ((0, -.5, -9, 2.8, 6), (-19, -.8, -13, 3.2, 5), (19, -.8, -16, 3.8, 5),
         (-12, -.8, -22, 4.1, 5), (10, -.8, -26, 4.6, 5), (-19, -.8, 6, 2.6, 5), (20, -.8, 5, 2.9, 5),
         (-9, -.8, -15, 3.0, 5), (9, -.8, -17, 3.3, 5),
         (-20, -.8, -3, 2.8, 5), (21, -.8, -5, 3.1, 5))
FLOOR = StaticBox('Forest floor', (-18, -1, -14), (18, 0, 14), '#597a52')
BRANCHES = (platform('Lower branch', (-10, 1.2, 0), 3.5, 2.8),
            platform('Middle branch', (-10, 2.4, -2.8), 3.5, 2.8),
            platform('Bridge', (-2, 3.6, -3.8), 17, 1.6),
            platform('Left treehouse deck', (-7, 3.6, -6.2), 5.5, 3.2),
            platform('Right treehouse deck', (6.5, 3.6, -6.2), 4.5, 3.2))
SOLIDS = (StaticBox('collision:great_tree', (-2.1, 0, -11), (2.1, 15, -6.6)),)+tuple(
    StaticBox('collision:house:'+h.id, (h.pos[0]-1.35, h.pos[1], h.pos[2]-1),
              (h.pos[0]+1.35, h.pos[1]+3.08, h.pos[2]+1)) for h in HOUSES)
VILLAGE = Stage('별빛나무 마을', (0, 0, 6.5), (FLOOR,)+BRANCHES+SOLIDS,
                StaticBox('Portal', (-.6, 0, -4), (.6, 1.5, -3)), (),
                ropes=(Rope(-11.05, -3.8, 0, 3.6), Rope(6, -2.5, 0, 3.6)), precision=True, kind='town')
CREATION_STAGE = Stage('첫 번째 이야기', (0, .3, 6.5), VILLAGE.boxes+(
    StaticBox('Creation plinth', (-.8, .06, 5.9), (.8, .3, 7.1), '#a7bb83'),),
    VILLAGE.goal, (), ropes=VILLAGE.ropes, precision=True, kind='town')


@dataclass(frozen=True)
class Interaction:
    id: str
    prompt: str
    action: str
    distance: float
    key: str = 'E'


def nearest_interaction(world):
    p = world.player
    if p.rope is not None or p.knockback_left > p.EPS:
        return None
    candidates = []
    if world.at_goal():
        portal = world.stage.goal.name == 'Portal'
        return Interaction('goal', '다음 스테이지로 이동' if portal else '꽃과 상호작용',
                           'portal' if portal else 'flowers', 0, 'SHIFT' if portal else 'E')
    if world.stage.kind == 'town':
        for facility in FACILITIES:
            distance = math.dist(p.pos, facility.pos)
            if distance <= facility.radius:
                candidates.append(Interaction(facility.id, facility.prompt, facility.action, distance,
                                              'SHIFT' if facility.action == 'start' else 'E'))
    if p.drop_platform is None and p.rope_regrab_left<=p.EPS and p.can_stand():
        for i, rope in enumerate(world.stage.ropes):
            if rope is p.released_rope:continue
            if rope.bottom-.2 <= p.pos[1] <= rope.top+.2:
                distance = math.hypot(p.pos[0]-rope.x, p.pos[2]-rope.z)
                if distance <= world.settings.rope_reach:
                    candidates.append(Interaction(f'rope:{i}', '로프 잡기', 'rope', distance, 'SHIFT'))
    return min(candidates, key=lambda t:(t.distance, t.id)) if candidates else None
