"""Read-only export of the actual Python runtime; run with python/.venv Python."""
import sys, json, dataclasses
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'python'))
from platformer.stages import STAGES
from platformer.village import VILLAGE, FACILITIES, HOUSES, TREES
from platformer.controller import MovementSettings
from platformer.config import DEFAULTS
from platformer.character import APPEARANCE, CATEGORY_NAMES
from platformer.inventory import ITEMS
data = dict(stages=STAGES, village=VILLAGE, facilities=FACILITIES, houses=HOUSES,
            trees=TREES, movement=MovementSettings(), settings=DEFAULTS,
            appearance=APPEARANCE, categories=CATEGORY_NAMES, items=ITEMS)
def encode(v):
    if dataclasses.is_dataclass(v): return dataclasses.asdict(v)
    raise TypeError(type(v).__name__)
(root/'web/shared/course.json').write_text(json.dumps(data, default=encode, ensure_ascii=False, indent=2), encoding='utf8')
