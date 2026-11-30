"""Landing-centred platform placement shared by rendering and collision."""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

from scene import ROOT
from .controller import StaticBox

METADATA = Path('models/platforms/platform_single.json')


@lru_cache(maxsize=8)
def load_platform(root=None):
    path = (Path(root) if root else Path(ROOT) / 'assets') / METADATA
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding='utf-8'))
    lo, hi = np.array(data['collision']['min']), np.array(data['collision']['max'])
    if (lo.shape != (3,) or hi.shape != (3,) or not np.all(np.isfinite([lo, hi]))
            or np.any(hi <= lo) or abs(hi[1] - data['landing_surface_height']) > 1e-6):
        raise ValueError('Invalid platform collision bounds or landing height')
    return data


def placement(box, data):
    """Fit the safe collider to the existing course, preserving jump distances."""
    lo, hi = np.asarray(data['collision']['min']), np.asarray(data['collision']['max'])
    scale = (np.asarray(box.hi) - box.lo) / (hi - lo)
    origin = np.asarray(box.lo) - lo * scale
    return scale, origin


def course_colliders(boxes):
    data = load_platform()
    if data is None:
        return boxes
    result = []
    for box in boxes:
        if box.name.isdecimal():
            scale, origin = placement(box, data)
            lo = origin + np.asarray(data['collision']['min']) * scale
            hi = origin + np.asarray(data['collision']['max']) * scale
            result.append(StaticBox(box.name, tuple(lo), tuple(hi), box.color))
        else:
            result.append(box)
    return tuple(result)
