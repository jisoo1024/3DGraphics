"""Pygame HUD drawing primitives and presentation-only state; no game physics."""
from collections import OrderedDict, deque
from dataclasses import dataclass
from pathlib import Path
import time

import pygame

from scene import ROOT


@dataclass(frozen=True)
class Theme:
    margin: int = 10
    gap: int = 8
    title_height: int = 28
    radius: int = 5
    compact_width: int = 960
    tiny_width: int = 600
    bar_height: int = 84
    compact_bar_height: int = 112
    tiny_bar_height: int = 120
    minimap_width: int = 230
    compact_minimap_width: int = 180
    minimap_height: int = 164
    compact_minimap_height: int = 126
    quest_width: int = 280
    compact_quest_width: int = 250
    quest_height: int = 146
    menu_width: int = 268
    compact_menu_width: int = 224
    tiny_menu_width: int = 204
    message_width: int = 420
    message_height: int = 106
    border: tuple = (76, 67, 52)
    ink: tuple = (58, 54, 46)
    muted: tuple = (99, 105, 109)
    ivory_top: tuple = (255, 253, 241, 255)
    ivory_bottom: tuple = (235, 231, 213, 255)
    header_top: tuple = (247, 251, 253, 255)
    header_bottom: tuple = (172, 195, 211, 255)
    orange_top: tuple = (255, 237, 158, 255)
    orange_bottom: tuple = (244, 166, 44, 255)
    blue: tuple = (48, 116, 170)
    log_background: tuple = (18, 27, 33, 166)
    minimap_background: tuple = (34, 43, 48, 255)
    bar_top: tuple = (252, 251, 243, 255)
    bar_bottom: tuple = (192, 197, 196, 255)
    hp_colors: tuple = ((255, 156, 137, 255), (225, 54, 53, 255))
    mp_colors: tuple = ((155, 215, 255, 255), (51, 114, 218, 255))
    progress_colors: tuple = ((130, 206, 232, 255), (56, 132, 184, 255))
    info: tuple = (218, 230, 237)
    hit: tuple = (255, 166, 133)
    complete: tuple = (255, 225, 133)
    log_limit: int = 32
    log_lifetime: float = 14.0
    text_cache_limit: int = 512
    panel_cache_limit: int = 96


THEME = Theme()


@dataclass(frozen=True)
class PreviewStatus:
    """Unconnected HUD samples, deliberately never written into player state."""
    level: int = 1
    hp: int = 100
    max_hp: int = 100
    mp: int = 100
    max_mp: int = 100


def height_progress(world):
    start = float(world.stage.spawn[1])
    goal = float(world.stage.goal.lo[1])
    current = float(world.player.pos[1])
    highest = float(world.highest_y)
    fraction = max(0.0, min(1.0, (current-start)/max(.001, goal-start)))
    return current, highest, goal, fraction


class HUDState:
    def __init__(self, theme=THEME):
        self.theme = theme
        self.minimap_open = True
        self.quest_open = True
        self.preview = PreviewStatus()
        self.messages = deque(maxlen=theme.log_limit)
        self.world = None
        self.hits = self.respawns = 0
        self.completed = False
        self.last_notice = ''

    def observe(self, session, now=None):
        """Counts survive event draining/disposal during stage transitions.

        Read each world once per frame, but emit only counter changes. No
        invulnerability polling and no mutation of the session or event queue.
        """
        now = time.monotonic() if now is None else now
        world = session.world
        if world is not self.world:
            if self.world is not None and self.world.completed and not self.completed:
                self.messages.append((now, 'complete', f'{self.world.stage.name} 완료!'))
            self.world = world
            self.hits = self.respawns = 0
            self.completed = False
            if world is not None:
                self.messages.append((now, 'info', f'{world.stage.name} 시작'))
        if world is None:
            return
        p = world.player
        if world.stage.kind == 'town':
            notice = session.message
            if notice and notice != self.last_notice:
                self.messages.append((now, 'info', notice))
            self.last_notice = notice
        if p.hit_count > self.hits:
            self.messages.append((now, 'hit', f'피격 · {p.last_hit or "장애물"} · 잠시 무적'))
        if p.respawn_count > self.respawns:
            self.messages.append((now, 'info', '맵을 벗어나 시작 위치로 복귀했습니다.'))
        if world.completed and not self.completed:
            self.messages.append((now, 'complete', f'{world.stage.name} 완료!'))
        self.hits, self.respawns, self.completed = p.hit_count, p.respawn_count, world.completed

    def recent(self, now=None):
        now = time.monotonic() if now is None else now
        return [m for m in self.messages if now-m[0] < self.theme.log_lifetime]


def hud_layout(width, height, state, theme=THEME):
    """Physical pixels: fonts stay readable instead of scaling the entire HUD."""
    margin, gap = theme.margin, theme.gap
    compact = width < theme.compact_width
    tiny = width < theme.tiny_width
    bar_height = theme.compact_bar_height if compact else theme.bar_height
    if tiny:
        bar_height = theme.tiny_bar_height
    bar = pygame.Rect(0, height-bar_height, width, bar_height)
    mini_width = theme.compact_minimap_width if compact else theme.minimap_width
    quest_width = min(theme.quest_width if not compact else theme.compact_quest_width, width-mini_width-3*margin)
    mini = pygame.Rect(margin, margin, mini_width,
                       (theme.compact_minimap_height if compact else theme.minimap_height)
                       if state.minimap_open else theme.title_height)
    quest = pygame.Rect(width-margin-quest_width, margin, quest_width,
                        theme.quest_height if state.quest_open else theme.title_height)
    # At very short sizes leave room between the top windows and bottom bar.
    mini.height = min(mini.height, max(theme.title_height, bar.top-margin*3))
    quest.height = min(quest.height, max(theme.title_height, bar.top-margin*3))
    chat_width = min(theme.message_width, int(width*.48))
    available = max(0, bar.top-max(mini.bottom, quest.bottom)-3*gap)
    chat = pygame.Rect(margin, bar.top-gap-min(theme.message_height, available),
                       chat_width, min(theme.message_height, available))
    return {'minimap': mini, 'quest': quest, 'messages': chat, 'bar': bar,
            'compact': compact, 'tiny': tiny}


class Canvas:
    """Bounded caches for font objects, glyph runs, gradients and shape icons."""
    def __init__(self, width, height, theme=THEME):
        self.theme = theme
        paths = [Path(ROOT)/'assets/font/Maplestory Light.ttf',
                 Path(ROOT)/'assets/fonts/NotoSansKR-Regular.ttf', Path('C:/Windows/Fonts/malgun.ttf')]
        self.font_path = next((str(p) for p in paths if p.exists()), None)
        if self.font_path is None:
            self.font_path = pygame.font.match_font('malgungothic,nanumgothic,notosanscjkkr,applegothic')
        self.korean = self.font_path is not None
        bold = Path(ROOT)/'assets/font/Maplestory Bold.ttf'
        self.bold_path = str(bold) if bold.exists() else self.font_path
        self.fonts = {}
        self.text_cache = OrderedDict()
        self.panel_cache = OrderedDict()
        self.icon_cache = {}
        self.art_cache = OrderedDict()
        self.buttons = []
        self.regions = []
        self.pressed = None
        self.hover = (-1, -1)
        self.resize_surface(width, height)

    def resize_surface(self, width, height):
        self.width, self.height = max(1, int(width)), max(1, int(height))
        self.surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self.buttons.clear()
        self.regions.clear()
        self.pressed = None

    def t(self, korean, english):
        return korean if self.korean else english

    def font(self, size, bold=False):
        key = (size, bold)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.Font(self.bold_path if bold else self.font_path, size)
        return self.fonts[key]

    @staticmethod
    def remember(cache, key, value, limit):
        cache[key] = value
        cache.move_to_end(key)
        while len(cache) > limit:
            cache.popitem(last=False)
        return value

    def fit(self, text, size, width, bold=False):
        text = str(text)
        font = self.font(size, bold)
        if font.size(text)[0] <= width:
            return text
        while text and font.size(text+'…')[0] > width:
            text = text[:-1]
        return text+'…' if text else ''

    def text(self, text, xy, size=16, color=None, *, width=None, bold=False, center=False):
        color = color or self.theme.ink
        text = str(text) if width is None else self.fit(text, size, width, bold)
        key = (text, size, tuple(color), bold)
        rendered = self.text_cache.get(key)
        if rendered is None:
            rendered = self.remember(self.text_cache, key, self.font(size, bold).render(text, True, color),
                                     self.theme.text_cache_limit)
        else:
            self.text_cache.move_to_end(key)
        rect = rendered.get_rect(center=xy) if center else rendered.get_rect(topleft=xy)
        self.surface.blit(rendered, rect)
        return rect

    def panel(self, rect, *, top=None, bottom=None, radius=None):
        rect = pygame.Rect(rect)
        if rect.width <= 0 or rect.height <= 0:
            return
        top = top or self.theme.ivory_top
        bottom = bottom or self.theme.ivory_bottom
        radius = self.theme.radius if radius is None else radius
        key = (rect.size, top, bottom, radius)
        cached = self.panel_cache.get(key)
        if cached is None:
            cached = pygame.Surface(rect.size, pygame.SRCALPHA)
            for y in range(rect.height):
                fraction = y/max(1, rect.height-1)
                color = tuple(round(a+(b-a)*fraction) for a, b in zip(top, bottom))
                pygame.draw.line(cached, color, (0, y), (rect.width-1, y))
            mask = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
            cached.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            pygame.draw.rect(cached, self.theme.border, cached.get_rect(), 1, border_radius=radius)
            pygame.draw.line(cached, (255, 255, 255, 155), (radius, 1), (rect.width-radius-1, 1))
            if min(rect.size) >= 8 and sum(top[:3]) > 360:
                # Two inset edges and a lower shadow give the small bevel of
                # classic game windows; no shadow extends into the play space.
                pygame.draw.rect(cached, (255, 255, 248, 220), cached.get_rect().inflate(-2, -2),
                                 1, border_radius=max(0, radius-1))
                pygame.draw.line(cached, (144, 131, 105, 180), (3, rect.height-3), (rect.width-4, rect.height-3))
            self.remember(self.panel_cache, key, cached, self.theme.panel_cache_limit)
        else:
            self.panel_cache.move_to_end(key)
        self.surface.blit(cached, rect)

    def icon(self, name, xy):
        if name not in self.icon_cache:
            icon = pygame.Surface((18, 18), pygame.SRCALPHA)
            color = self.theme.ink
            if name == 'sound':
                pygame.draw.polygon(icon, color, ((2, 7), (6, 7), (11, 3), (11, 16), (6, 12), (2, 12)))
                pygame.draw.arc(icon, color, (9, 3, 8, 14), -1.2, 1.2, 2)
            elif name == 'settings':
                pygame.draw.circle(icon, color, (9, 9), 6, 2)
                pygame.draw.circle(icon, color, (9, 9), 2)
                for a, b in (((9, 0), (9, 4)), ((9, 14), (9, 17)), ((0, 9), (4, 9)), ((14, 9), (17, 9))):
                    pygame.draw.line(icon, color, a, b, 2)
            elif name == 'menu':
                for y in (4, 9, 14):
                    pygame.draw.line(icon, color, (2, y), (16, y), 2)
            else:
                pygame.draw.circle(icon, self.theme.blue, (9, 9), 8)
                pygame.draw.line(icon, (255, 255, 255), (9, 3), (9, 10), 2)
                pygame.draw.circle(icon, (255, 255, 255), (9, 13), 1)
            self.icon_cache[name] = icon
        self.surface.blit(self.icon_cache[name], xy)

    def button(self, rect, label, action, *, small=False, icon=None):
        rect = pygame.Rect(rect)
        hover = rect.collidepoint(self.hover)
        down = self.pressed == action and hover
        top, bottom = self.theme.orange_top, self.theme.orange_bottom
        secondary = action in ('back', 'resume') or action.startswith('hud:minimap') or action.startswith('hud:quest')
        if secondary:
            top, bottom = (220, 241, 252, 255), (118, 175, 212, 255)
        if down:
            top, bottom = ((103, 158, 193, 255), (201, 230, 243, 255)) if secondary else ((219, 142, 33, 255), (255, 214, 112, 255))
        elif hover:
            top, bottom = ((241, 252, 255, 255), (147, 205, 235, 255)) if secondary else ((255, 250, 205, 255), (255, 195, 65, 255))
        self.panel(rect, top=top, bottom=bottom, radius=4)
        if rect.height >= 24:
            pygame.draw.line(self.surface, (255, 255, 245, 185), (rect.x+4, rect.y+rect.height//2), (rect.right-5, rect.y+rect.height//2))
        shift = 1 if down else 0
        if icon:
            self.icon(icon, (rect.centerx-9, rect.y+5+shift))
            self.text(label, (rect.centerx, rect.bottom-10+shift), 13, center=True, width=rect.width-4)
        else:
            self.text(label, (rect.centerx, rect.centery+shift), 14 if small else 18,
                      bold=not small, center=True, width=rect.width-8)
        # A small invisible margin makes titlebar controls easier to hit while
        # keeping the compact appearance. Neighbouring controls retain a gap.
        self.buttons.append((rect.inflate(4, 4) if small else rect, action))

    def window(self, rect, title, action):
        rect = pygame.Rect(rect)
        self.panel(rect)
        header = pygame.Rect(rect.x, rect.y, rect.width, self.theme.title_height)
        self.panel(header, top=self.theme.header_top, bottom=self.theme.header_bottom, radius=6)
        pygame.draw.rect(self.surface, (232, 169, 58), (rect.x+7, rect.y+10, 5, 7), border_radius=1)
        self.text(title, (rect.x+17, rect.y+6), 14, width=rect.width-53, bold=True)
        button = pygame.Rect(rect.right-29, rect.y+2, 27, self.theme.title_height-4)
        self.button(button, '-' if rect.height > self.theme.title_height else '+', action, small=True)
        self.regions.append(rect)

    def caption(self, rect, title, tag=''):
        """An orange name tab on a silver title rail, shared by all dialogs."""
        rect = pygame.Rect(rect)
        self.panel(rect, top=self.theme.header_top, bottom=self.theme.header_bottom, radius=4)
        width = min(rect.width-(64 if tag else 12), self.font(16, True).size(title)[0]+26)
        tab = pygame.Rect(rect.x+4, rect.y+3, width, rect.height-6)
        self.panel(tab, top=self.theme.orange_top, bottom=self.theme.orange_bottom, radius=3)
        self.text(title, (tab.x+10, tab.y+4), 16, bold=True, width=tab.width-18)
        if tag:self.text(tag, (rect.right-55, rect.y+8), 13, self.theme.blue, bold=True, width=51)

    def art(self, kind, rect, color='#8bac73'):
        """Original project pixel portraits/item symbols; cached, no copied icons."""
        rect = pygame.Rect(rect)
        key = (kind, rect.size, color)
        sprite = self.art_cache.get(key)
        if sprite is None:
            pixel = pygame.Surface((32, 40), pygame.SRCALPHA)
            ink, light, accent = (71, 57, 42), (255, 246, 213), pygame.Color(color)
            def block(c, r):pygame.draw.rect(pixel, c, r)
            if kind.startswith('portrait'):
                block((111, 81, 52), (7, 7, 18, 19));block((244, 215, 164), (9, 12, 14, 14))
                block((111, 81, 52), (8, 9, 15, 6));block(ink, (11, 18, 2, 3));block(ink, (20, 18, 2, 3))
                block((228, 158, 134), (10, 23, 4, 2));block((89, 142, 154), (10, 27, 13, 9))
                block((71, 76, 88), (10, 35, 5, 4));block((71, 76, 88), (18, 35, 5, 4))
                if kind != 'portrait:hero':
                    pygame.draw.polygon(pixel, ink, ((3, 12), (16, 0), (29, 12)))
                    pygame.draw.polygon(pixel, accent, ((5, 11), (16, 2), (27, 11)))
                    block(accent, (3, 11, 26, 3));block(light, (15, 5, 2, 2))
            elif kind == 'leaf':
                pygame.draw.ellipse(pixel, ink, (5, 18, 22, 13))
                pygame.draw.ellipse(pixel, accent, (7, 20, 18, 9))
                block(ink, (3, 28, 26, 3));block(accent, (4, 28, 24, 1))
                pygame.draw.line(pixel, ink, (16, 21), (16, 11), 2)
                pygame.draw.polygon(pixel, ink, ((16, 16), (7, 7), (7, 15), (16, 19), (25, 13), (25, 6)))
                pygame.draw.polygon(pixel, accent, ((15, 15), (9, 10), (10, 14), (16, 17), (23, 12), (23, 9)))
            elif kind == 'crown':
                pygame.draw.polygon(pixel, ink, ((3, 27), (6, 11), (13, 19), (16, 6), (21, 19), (27, 11), (29, 29)))
                pygame.draw.polygon(pixel, accent, ((5, 26), (8, 15), (14, 21), (16, 11), (21, 22), (25, 15), (27, 26)))
                block(light, (8, 25, 17, 2))
            elif kind == 'wings':
                for points in (((15, 23), (3, 10), (5, 27), (13, 31)), ((17, 23), (29, 10), (27, 27), (19, 31))):
                    pygame.draw.polygon(pixel, ink, points)
                    pygame.draw.polygon(pixel, accent, points, 3)
            elif kind == 'color':
                pygame.draw.polygon(pixel, ink, ((16, 6), (5, 23), (7, 30), (16, 34), (25, 30), (27, 23)))
                pygame.draw.polygon(pixel, accent, ((16, 10), (8, 23), (10, 28), (16, 31), (22, 28), (24, 23)))
                block(light, (12, 19, 3, 7))
            else:
                block(ink, (5, 11, 22, 21));block(accent, (7, 13, 18, 17))
                block(light, (14, 13, 4, 17));block(light, (7, 20, 18, 4))
                pygame.draw.polygon(pixel, accent, ((16, 12), (8, 4), (6, 12), (26, 12), (24, 4)))
            sprite = pygame.transform.scale(pixel, rect.size)
            self.remember(self.art_cache, key, sprite, 96)
        else:self.art_cache.move_to_end(key)
        self.surface.blit(sprite, rect)

    def gauge(self, rect, fraction, colors, label='', size=13):
        rect = pygame.Rect(rect)
        self.panel(rect, top=(51, 61, 68, 255), bottom=(91, 101, 102, 255), radius=4)
        fill = rect.inflate(-4, -4)
        fill.width = round(fill.width*max(0, min(1, fraction)))
        if fill.width > 1:
            self.panel(fill, top=colors[0], bottom=colors[1], radius=3)
            if fill.height >= 8 and fill.width >= 8:
                pygame.draw.line(self.surface, (255, 255, 255, 160), (fill.x+3, fill.y+2), (fill.right-3, fill.y+2))
        if label:
            self.text(label, (rect.centerx+1, rect.centery+1), size, (55, 48, 43), center=True, width=rect.width-6, bold=True)
            self.text(label, rect.center, size, (255, 255, 255), center=True, width=rect.width-6, bold=True)
