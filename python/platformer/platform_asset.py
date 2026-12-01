"""Landing-centred platform placement shared by rendering and collision."""
from functools import lru_cache
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from scene import ROOT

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
            result.append(replace(box, lo=tuple(lo), hi=tuple(hi)))
        else:
            result.append(box)
    return tuple(result)


def tiled_placements(box, render_bounds, horizontal_scale=2.0, top_inset=.04):
    """Tile the exact render footprint, not the authored inset collision box.

    Equal cells cover the existing floor exactly; no overhanging last tile or
    internal collision seams. The model pivot may be off-centre in any axis.
    Returns placements only: the caller retains ONE solid floor collider.
    """
    low, high = np.asarray(render_bounds, dtype=float)
    extent = high-low
    if np.any(extent <= 0) or horizontal_scale <= 0:
        raise ValueError('Tile dimensions and scale must be positive')
    lo, hi = np.asarray(box.lo, dtype=float), np.asarray(box.hi, dtype=float)
    count = np.maximum(1, np.ceil((hi-lo)[[0, 2]]/(extent[[0, 2]]*horizontal_scale)).astype(int))
    size = hi-lo
    size[[0, 2]] /= count
    fit = size/extent
    return tuple((fit.copy(), lo+np.array((x*size[0], -top_inset, z*size[2]))-low*fit)
                 for x in range(count[0]) for z in range(count[1]))
