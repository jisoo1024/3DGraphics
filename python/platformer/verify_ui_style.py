"""Live visual regression for the classic UI, without using the player's save."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import pygame

from . import game, verify_village
from .character import make_character
from .save import SaveStore, defaults
from .session import Session
from .village import FACILITIES


def main():
    root = Path(__file__).resolve().parents[2]
    output = root/'docs/maple-ui-validation'
    output.mkdir(parents=True, exist_ok=True)
    with patch.object(verify_village, 'OUTPUT', output):
        verify_village.main()
    path = root/'.tmp/ui-style-preview.json'
    class PreviewSession(Session):
        def __init__(self, store):
            super().__init__(store)
            self.dialogue = (FACILITIES[-1].name, FACILITIES[-1].dialogue)
    try:
        for screen, size in (('lobby', (480, 360)), ('shop', (640, 480)),
                             ('dialogue', (640, 480)), ('settings', (640, 480)), ('paused', (640, 480))):
            profile = defaults()
            if screen != 'lobby':
                profile['character'] = make_character('숲의모험가')
                profile['meso'] = 1234  # Only this disposable visual-test save.
            assert SaveStore(path).write(profile)
            name = 'creation-480' if screen == 'lobby' else screen+'-640'
            args = SimpleNamespace(size=size, fps=0, frames=4, hidden=True, resources=None,
                                   save=str(path), debug=False, autoplay=False, play=False, stage=1,
                                   screen=screen, capture_dir=None, screenshot=str(output/(name+'.png')))
            with patch.object(game, 'Session', PreviewSession):
                game.run(args)
            pygame.quit()
    finally:
        path.unlink(missing_ok=True)
        pygame.quit()


if __name__ == '__main__':
    main()
