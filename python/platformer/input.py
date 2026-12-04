"""Mouse capture and automatic orbit controls for the platformer scene."""
import pygame


class MovementInput:
    """Modifier edges are sampled before Space; rope handling wins in physics."""
    CTRL = (pygame.K_LCTRL, pygame.K_RCTRL)
    SHIFT = (pygame.K_LSHIFT, pygame.K_RSHIFT)

    def __init__(self):
        self.held = set()
        self.interact_down = False

    @property
    def climb(self):
        return int(bool(self.held.intersection(self.SHIFT)))-int(bool(self.held.intersection(self.CTRL)))

    def apply(self, player):
        player.set_crouch_held(bool(self.held.intersection(self.CTRL)))

    def clear(self, player=None):
        self.held.clear()
        self.interact_down = False
        if player is not None:
            self.apply(player)
            player.set_jump_held(False)
            player._jump_pending = player._drop_pending = False
            player.climb_input = 0

    def handle(self, event, world, interact=None, portal=None):
        if event.type not in (pygame.KEYDOWN, pygame.KEYUP):
            return
        shift_down = bool(self.held.intersection(self.SHIFT))
        if event.key in self.CTRL+self.SHIFT:
            if event.type == pygame.KEYDOWN:
                self.held.add(event.key)
            else:
                self.held.discard(event.key)
        self.apply(world.player)
        if (event.key in self.SHIFT and event.type == pygame.KEYDOWN
                and not shift_down and not getattr(event, 'repeat', False)):
            (portal or (lambda: world.grab_rope() or world.activate_goal('SHIFT')))()
        if event.key == pygame.K_SPACE:
            world.player.set_jump_held(event.type == pygame.KEYDOWN)
        elif event.key == pygame.K_e:
            if event.type == pygame.KEYUP:
                self.interact_down = False
            elif not self.interact_down and not getattr(event, 'repeat', False):
                self.interact_down = True
                if interact:interact()


class MouseLook:
    def __init__(self, camera, capture=True):
        self.camera = camera
        self.captured = False
        self.focused = True
        self.set_capture(capture)

    def set_capture(self, enabled):
        self.captured = bool(enabled and self.focused)
        pygame.event.set_grab(self.captured)
        pygame.mouse.set_visible(not self.captured)
        pygame.mouse.get_rel()  # discard stale deltas when capture changes

    def handle(self, event):
        if event.type == pygame.WINDOWFOCUSLOST:
            self.focused = False
            self.set_capture(False)
        elif event.type == pygame.WINDOWFOCUSGAINED:
            self.focused = True
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            self.set_capture(not self.captured)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.set_capture(True)
        elif event.type == pygame.MOUSEMOTION and self.captured:
            self.camera.rotate(*event.rel)
        elif event.type == pygame.MOUSEWHEEL and self.focused:
            self.camera.zoom(event.y)
