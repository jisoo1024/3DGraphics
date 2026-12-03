"""Read-only export of the actual Python runtime; run with python/.venv Python."""
import sys, json, dataclasses
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'python'))
from platformer.stages import STAGES, COURSE_TUNING
from platformer.village import VILLAGE, FACILITIES, HOUSES, TREES
from platformer.controller import MovementSettings
from platformer.config import DEFAULTS, GameSettings
from platformer.character import APPEARANCE, CATEGORY_NAMES
from platformer.inventory import ITEMS
from platformer.tuning import TUNING
from platformer.selection import LAYOUT
data = dict(selection=LAYOUT,stages=STAGES, tuning=TUNING, course_tuning=COURSE_TUNING, village=VILLAGE, facilities=FACILITIES, houses=HOUSES,
            trees=TREES, movement=MovementSettings(), settings=DEFAULTS,
            appearance=APPEARANCE, categories=CATEGORY_NAMES, items=ITEMS)
def encode(v):
    if isinstance(v,GameSettings):return dict(dataclasses.asdict(v),banana_radius=v.banana_radius)
    if dataclasses.is_dataclass(v): return dataclasses.asdict(v)
    raise TypeError(type(v).__name__)
(root/'web/shared/course.json').write_text(json.dumps(data, default=encode, ensure_ascii=False, indent=2), encoding='utf8')
