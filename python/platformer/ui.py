"""Responsive Korean HUD and menus, rendered as a state-preserving GL overlay."""
import numpy as np
import pygame
from OpenGL.GL import *  # noqa: F401,F403

from renderer import Program
from .hud import Canvas, HUDState, THEME, height_progress, hud_layout
from .inventory import ITEMS
from .progress import Screen
from .config import DEFAULT_OPTIONS
from .town_ui import TownScreens
from .character import display_name
from .session import WORLD_SCREENS
from .village import FACILITIES


def format_time(seconds):
    return f'{int(seconds // 60):02d}:{int(seconds % 60):02d}'


class UI(TownScreens, Canvas):
    def __init__(self, renderer, width, height, theme=THEME):
        super().__init__(width, height, theme)
        self.hud = HUDState(theme)
        self.init_town_ui()
        self.unmuted = None
        self.program = None
        self.layout = {}
        self.dim_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.dim_surface.fill((16, 25, 31, 152))
        if renderer is not None:
            self.program = Program('''#version 330 core
out vec2 uv;
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
uv=p;gl_Position=vec4(p*2.0-1.0,0,1);}
''', '''#version 330 core
in vec2 uv;out vec4 frag;uniform sampler2D text_tex;
void main(){frag=texture(text_tex,vec2(uv.x,1.0-uv.y));}
''')
            self.vao = glGenVertexArrays(1)
            self.texture = renderer._texture_from_rgba(np.zeros((height, width, 4), np.uint8))
            glBindTexture(GL_TEXTURE_2D, self.texture)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)

    def resize(self, width, height):
        if (width, height) == (self.width, self.height):
            return
        self.resize_surface(width, height)
        self.panel_cache.clear()
        self._uploaded_pixels = None
        self.dim_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        self.dim_surface.fill((16, 25, 31, 152))
        if self.program is not None:
            active = int(glGetIntegerv(GL_ACTIVE_TEXTURE))
            glActiveTexture(GL_TEXTURE0)
            previous = int(glGetIntegerv(GL_TEXTURE_BINDING_2D))
            glBindTexture(GL_TEXTURE_2D, self.texture)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, self.width, self.height, 0,
                         GL_RGBA, GL_UNSIGNED_BYTE, None)
            glBindTexture(GL_TEXTURE_2D, previous)
            glActiveTexture(active)

    def click(self, position):
        return next((action for rect, action in reversed(self.buttons) if rect.collidepoint(position)), None)

    def handle_pointer(self, event):
        """Consume UI events before MouseLook can capture or rotate the camera."""
        if event.type not in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION, pygame.MOUSEWHEEL):
            return False, None
        position = getattr(event, 'pos', pygame.mouse.get_pos())
        over = any(rect.collidepoint(position) for rect in self.regions)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pressed = self.click(position)
            return over, None
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self.pressed
            self.pressed = None
            action = self.click(position)
            return over or was_pressed is not None, action if action == was_pressed else None
        return over or self.pressed is not None, None

    def activate(self, session, action):
        if self.town_action(session, action):
            return action
        if action == 'hud:minimap':
            self.hud.minimap_open = not self.hud.minimap_open
        elif action == 'hud:quest':
            self.hud.quest_open = not self.hud.quest_open
        elif action == 'hud:menu':
            session.progress.pause()
        elif action == 'hud:sound':
            options = session.profile['options']
            if options['bgm'] > 0 or options['sfx'] > 0:
                self.unmuted = {k: options[k] for k in ('bgm', 'sfx')}
                for key in ('bgm', 'sfx'):
                    session.action(f'option:{key}:{-options[key]}')
            else:
                for key in ('bgm', 'sfx'):
                    session.action(f'option:{key}:{(self.unmuted or DEFAULT_OPTIONS)[key]}')
        elif action != 'quit':
            session.action(action)
        return action

    def draw(self, session, world, fps=0, debug=False):
        self.buttons.clear()
        self.regions.clear()
        self.hover = pygame.mouse.get_pos()
        self.surface.fill((0, 0, 0, 0))
        self.hud.observe(session)
        self.sync_form(session)
        if session.world is not None and not session.front_screen and session.progress.screen not in (Screen.CREATE, Screen.SHOP):
            self.draw_world_labels(session, world)
            self.draw_hud(session, world, fps, debug)
        if session.progress.screen == Screen.SELECT:
            self.regions[:]=[self.surface.get_rect()]
            self.draw_selection(session)
        elif session.progress.screen == Screen.CREATE:
            self.buttons.clear()
            self.regions[:] = [self.surface.get_rect()]
            self.draw_creation(session)
        elif session.progress.screen not in WORLD_SCREENS:
            self.surface.blit(self.dim_surface, (0, 0))
            self.buttons.clear()
            self.regions[:] = [self.surface.get_rect()]
            self.draw_menu(session)
        self.upload()

    def draw_world_labels(self, session, world):
        if self.projection is None or session.progress.screen not in WORLD_SCREENS:return
        view, proj = self.projection
        def label(text, position, color, size=14):
            clip = proj @ view @ np.r_[position, 1.]
            if clip[3] <= 0:return
            ndc = clip[:3]/clip[3]
            if np.any(abs(ndc) > 1):return
            x, y = (ndc[0]+1)*self.width/2, (1-ndc[1])*self.height/2
            width = min(self.width-16, self.font(size, True).size(text)[0]+12)
            rect = pygame.Rect(0, 0, width, 22);rect.center = (int(x), int(y))
            rect.clamp_ip(self.surface.get_rect().inflate(-8, -8))
            self.panel(rect, top=(24, 37, 39, 183), bottom=(24, 37, 39, 183), radius=4)
            self.text(text, rect.center, size, color, center=True, width=width-8, bold=True)
        p = world.player
        label(display_name(session.profile), p.pos+(0, p.body_height+.23, 0), (255, 244, 204))
        for text,position in world.stage.hints:
            if np.linalg.norm(p.pos-np.asarray(position))<7:
                label(text,np.asarray(position),(255,231,168),13)
        if world.stage.kind == 'town':
            for facility in FACILITIES:
                if np.linalg.norm(p.pos-np.array(facility.pos)) < 14:
                    label(facility.name, np.array(facility.pos)+(.6, 2., -.3), (214, 239, 223))

    def draw_hud(self, session, world, fps, debug):
        self.layout = hud_layout(self.width, self.height, self.hud, self.theme)
        mini, quest, bar = (self.layout[k] for k in ('minimap', 'quest', 'bar'))
        compact, tiny = self.layout['compact'], self.layout['tiny']
        p = world.player
        self.window(mini, world.stage.name if self.korean else f'STAGE {session.progress.stage_index+1}', 'hud:minimap')
        if self.hud.minimap_open and mini.height > self.theme.title_height+6:
            inner = pygame.Rect(mini.x+5, mini.y+self.theme.title_height+3,
                                mini.width-10, mini.height-self.theme.title_height-8)
            # Intentionally empty: no map, terrain, markers or placeholder image.
            pygame.draw.rect(self.surface, self.theme.minimap_background, inner)
            pygame.draw.rect(self.surface, (72, 80, 82), inner, 1)
            self.layout['minimap_inner'] = inner
        town = world.stage.kind == 'town'
        self.window(quest, self.t('마을 안내' if town else '목표 알림', 'VILLAGE' if town else 'QUEST'), 'hud:quest')
        current, highest, goal, fraction = height_progress(world)
        if self.hud.quest_open and quest.height >= 130 and town:
            for i, line in enumerate(('이끼바늘 상점 · 숲의 기록판', '이름의 샘 · 닉네임 변경', '숲 입구에서 기존 도전 시작', '가까운 대상에 E · TAB 커서')):
                self.text(line, (quest.x+10, quest.y+37+i*23), 14, width=quest.width-20)
        elif self.hud.quest_open and quest.height >= 130:
            x, y, width = quest.x+10, quest.y+36, quest.width-20
            self.icon('quest', (x, y))
            target = self.t('정상의 꽃에 도달', 'Reach the summit flowers') if session.progress.stage_index else self.t('정상 포털에 도달', 'Reach the summit portal')
            self.text(target, (x+25, y), 16, bold=True, width=width-25)
            self.text(self.t(f'현재 {current:.1f}m / 목표 {goal:.2f}m', f'Now {current:.1f}m / Goal {goal:.2f}m'),
                      (x, y+26), 14, width=width)
            self.text(self.t(f'최고 도달 {highest:.1f}m', f'Best height {highest:.1f}m'),
                      (x, y+48), 14, self.theme.blue, width=width)
            self.gauge((x, quest.bottom-27, width, 17), fraction,
                       self.theme.progress_colors, f'{fraction*100:.0f}%')
        target = session.interaction_target()
        messages = self.layout['messages'].copy()
        if target:
            messages.height = min(messages.height, max(0, bar.top-61-max(mini.bottom, quest.bottom)))
            messages.bottom = bar.top-53
        self.draw_messages(messages)
        self.panel(bar, top=self.theme.bar_top, bottom=self.theme.bar_bottom, radius=0)
        self.regions.append(bar)
        pygame.draw.line(self.surface, (255, 236, 161), (0, bar.y+2), (bar.right, bar.y+2))
        sample = self.hud.preview
        left_width = 145 if tiny else 174 if compact else 200
        self.text(f'Lv.{sample.level}', (12, bar.y+12), 18, self.theme.blue, bold=True)
        self.text(display_name(session.profile), (72, bar.y+13), 16, width=left_width-72)
        self.text(self.t('마을' if town else f'스테이지 {session.progress.stage_index+1}', 'Village' if town else f'Stage {session.progress.stage_index+1}'),
                  (12, bar.y+37), 14, width=78)
        if not tiny:
            self.text(self.t(f'{session.profile["meso"]:,} 메소', f'{session.profile["meso"]:,} meso'),
                      (93, bar.y+37), 13, width=left_width-93)
        menus_width = (self.theme.menu_width if not compact else
                       self.theme.compact_menu_width if not tiny else self.theme.tiny_menu_width)
        menu_x = self.width-menus_width-10
        gauges_x = left_width+10
        gauges_width = (self.width-10 if compact else menu_x-15)-gauges_x
        for divider in (left_width+2, menu_x-9) if not compact else (left_width+2,):
            pygame.draw.line(self.surface, (151, 157, 154), (divider, bar.y+8), (divider, bar.bottom-10))
            pygame.draw.line(self.surface, (255, 255, 245), (divider+1, bar.y+8), (divider+1, bar.bottom-10))
        self.text(self.t('능력치 미연동 · 임시 표시', 'Status preview · unlinked'),
                  (gauges_x, bar.y+9), 13, self.theme.muted, width=gauges_width)
        for i, (name, value, maximum, colors) in enumerate((
                ('HP', sample.hp, sample.max_hp, self.theme.hp_colors),
                ('MP', sample.mp, sample.max_mp, self.theme.mp_colors))):
            y = bar.y+29+i*21
            self.text(name, (gauges_x, y+1), 13, bold=True)
            self.gauge((gauges_x+24, y, gauges_width-24, 18), value/max(1, maximum), colors, f'{value} / {maximum}')
        status = (self.t('피격 경직', 'STUN') if p.knockback_left > p.EPS else
                  self.t('로프 상승' if p.climb_input>0 else '로프 하강' if p.climb_input<0 else '로프 대기',
                         'ROPE UP' if p.climb_input>0 else 'ROPE DOWN' if p.climb_input<0 else 'ROPE HOLD') if p.rope else
                  self.t('엎드림', 'CROUCH') if p.crouching else
                  self.t(f'무적 {p.invulnerability_left:.1f}s', f'IMMUNE {p.invulnerability_left:.1f}s')
                  if p.invulnerability_left > p.EPS else self.t('탐험 중', 'EXPLORING'))
        elapsed = world.time if town else session.progress.elapsed
        if compact:
            self.text(f'{format_time(elapsed)}   '+self.t(f'피격 {p.hit_count} · 복귀 {p.respawn_count}', f'Hits {p.hit_count} / Resets {p.respawn_count}'),
                      (12, bar.y+61), 13, width=menu_x-20)
            self.text(status, (gauges_x, bar.y+72), 13, self.theme.blue, width=menu_x-gauges_x-8)
        else:
            self.text(f'{format_time(elapsed)}   '+self.t(f'피격 {p.hit_count} · 복귀 {p.respawn_count}   ', f'Hits {p.hit_count} / Resets {p.respawn_count}   ')+status,
                      (12, bar.y+62), 13, width=menu_x-24)
        button_y = bar.y+13 if not compact else bar.bottom-43
        button_width = (menus_width-3*5)//4
        options = session.profile['options']
        muted = options['bgm'] == 0 and options['sfx'] == 0
        for i, (label, action, icon) in enumerate(((self.t('도움말', 'Help'), 'help', None),
                (self.t('설정', 'Setup'), 'settings', 'settings'),
                (self.t('음소거' if muted else '소리', 'Muted' if muted else 'Sound'), 'hud:sound', 'sound'),
                (self.t('메뉴', 'Menu'), 'hud:menu', 'menu'))):
            self.button((menu_x+i*(button_width+5), button_y, button_width, 36), label, action, small=True, icon=icon)
        key_y = bar.y+56 if not compact else bar.bottom-22
        key_x = menu_x if not compact else 12
        key_space = menus_width if not compact else menu_x-20
        labels = [('WASD', self.t('이동', 'Move')), ('SPACE', self.t('점프', 'Jump')),
                  ('E', self.t('로프', 'Rope')), ('TAB', self.t('커서', 'Cursor'))]
        if not compact:
            labels = [('WASD', ''), ('SPACE', ''), ('E', self.t('로프', 'Rope')), ('TAB', self.t('커서', 'Cursor'))]
        if p.rope:
            labels = [('SHIFT', ''), ('CTRL', ''), ('SPACE', ''), ('TAB', '')]
        if tiny:
            labels = ([('SHIFT', ''), ('CTRL', ''), ('SPACE', '')] if p.rope else
                      [('SPACE', ''), ('E', ''), ('TAB', '')])
        cursor = key_x
        for key, label in labels:
            cap_width = self.font(13, True).size(key)[0]+10
            word_width = self.font(13).size(label)[0]+6 if label else 0
            if cursor+cap_width+word_width > key_x+key_space:
                break
            self.panel((cursor, key_y, cap_width, 18), top=(251, 251, 246, 255), bottom=(204, 209, 207, 255), radius=3)
            self.text(key, (cursor+cap_width/2, key_y+9), 13, center=True, bold=True)
            if label:
                self.text(label, (cursor+cap_width+3, key_y+2), 13)
            cursor += cap_width+word_width+5
        if debug and quest.left-mini.right > 150:
            self.text(f'{fps:.0f} FPS · {p.state} · vy {p.velocity[1]:+.1f}', (mini.right+12, 14), 14,
                      (245, 250, 248), width=quest.left-mini.right-24)
        if target:
            rect = pygame.Rect(0, bar.top-45, min(340, self.width-24), 32)
            rect.centerx = self.width//2
            self.panel(rect, top=(248, 235, 190, 245), bottom=(224, 209, 162, 245))
            self.text('E  '+target.prompt, rect.center, 16, center=True, width=rect.width-16, bold=True)

    def draw_messages(self, rect):
        recent = self.hud.recent()
        count = max(0, (rect.height-24)//18)
        lines = recent[-count:] if count else []
        if not lines:
            return
        rect = pygame.Rect(rect.x, rect.bottom-24-len(lines)*18, rect.width, 24+len(lines)*18)
        self.panel(rect, top=self.theme.log_background, bottom=self.theme.log_background, radius=5)
        self.regions.append(rect)
        self.text('SYSTEM', (rect.x+9, rect.y+5), 13, (153, 187, 204), bold=True)
        for i, (_, kind, message) in enumerate(lines):
            if not self.korean:
                message = {'info': 'Stage update / return to start', 'hit': 'Hit! Brief immunity', 'complete': 'Stage complete!'}[kind]
            self.text('· '+message, (rect.x+9, rect.y+24+i*18), 13, getattr(self.theme, kind), width=rect.width-18)

    def draw_menu(self, session):
        screen, profile, progress = session.progress.screen, session.profile, session.progress
        if screen in (Screen.MODE,Screen.DELETE_CONFIRM):
            panel=self.service_panel('모험 방식 선택' if screen==Screen.MODE else '캐릭터 삭제 확인',330)
            x=panel.x+20;w=panel.width-40
            if screen==Screen.MODE:
                self.wrapped(display_name(profile)+' 모험가와 숲에 입장합니다.',(x,panel.y+68),w,17)
                self.wrapped('Python 버전은 싱글플레이를 지원합니다. 멀티플레이는 웹 버전에서 이용할 수 있습니다.',(x,panel.y+110),w,14)
                self.button((x,panel.bottom-112,w,34),'싱글플레이 시작','town',small=True)
                self.button((x,panel.bottom-62,w,34),'캐릭터 선택','character-select',small=True)
            else:
                pending=session.pending_delete or {}
                self.wrapped(str(pending.get('name',''))+' 캐릭터를 삭제할까요?',(x,panel.y+68),w,18)
                self.wrapped('이 캐릭터의 메소, 보유 아이템, 장비와 최고 기록도 함께 삭제됩니다.',(x,panel.y+112),w,14)
                self.button((x,panel.bottom-112,w,34),'취소','delete-cancel',small=True)
                self.button((x,panel.bottom-62,w,34),'삭제 확정','delete-confirm:'+pending.get('token',''),small=True)
            if session.message:self.wrapped(session.message,(x,panel.y+165),w,13)
            return
        if self.draw_service(session):return
        if screen == Screen.SHOP:
            self.draw_shop(session)
            return
        preferred = {Screen.PAUSED: (420, 420), Screen.SETTINGS: (500, 420),
                     Screen.HELP: (580, 440), Screen.RESULTS: (460, 360)}
        desired_width, desired_height = preferred[screen]
        width, height = min(desired_width, self.width-24), min(desired_height, self.height-24)
        panel = pygame.Rect((self.width-width)//2, (self.height-height)//2, width, height)
        self.panel(panel)
        titles = {Screen.PAUSED: ('잠시 쉬어가기', 'PAUSED'),
                  Screen.RESULTS: ('숲을 통과했습니다!', 'CHALLENGE COMPLETE'), Screen.SETTINGS: ('환경 설정', 'SETTINGS'),
                  Screen.HELP: ('모험 안내', 'HOW TO PLAY')}
        self.caption((panel.x+7, panel.y+7, panel.width-14, 34), self.t(*titles[screen]), 'MENU')
        pygame.draw.line(self.surface, (164, 172, 169), (panel.x+20, panel.y+55), (panel.right-20, panel.y+55))
        x, content_width = panel.x+22, width-44
        if screen == Screen.PAUSED:
            self.menu_buttons(panel, [('게임 재개', 'Resume', 'resume'), ('기존 도전 시작', 'Start challenge', 'start'),
                                     ('조작법', 'Controls', 'help'), ('설정', 'Settings', 'settings'),
                                     ('마을로 복귀 · 도전 포기', 'Return to village', 'town'),
                                     ('캐릭터 선택', 'Character select', 'character-select'), ('게임 종료', 'Quit', 'quit')], 72)
        elif screen == Screen.RESULTS:
            for i, line in enumerate((self.t('클리어 시간  ', 'Clear time  ')+format_time(progress.elapsed),
                    self.t('획득 보상  ', 'Reward  ')+f'{progress.reward:,}', self.t('보유 메소  ', 'Balance  ')+f'{profile["meso"]:,}')):
                self.text(line, (x, panel.y+85+i*40), 20, width=content_width)
            self.button((x, panel.bottom-60, content_width, 38), self.t('마을로 돌아가기', 'Return to village'), 'town')
        elif screen == Screen.SETTINGS:
            row_height = min(65, (height-150)//3)
            for i, (key, ko, en, amount) in enumerate((('bgm', '배경 음악', 'BGM', .1), ('sfx', '효과음', 'Effects', .1),
                                                      ('sensitivity', '마우스 감도', 'Sensitivity', .2))):
                y = panel.y+72+i*row_height
                self.text(self.t(ko, en), (x, y+8), 16, width=content_width-160)
                self.text(f'{profile["options"][key]:.1f}', (panel.right-151, y+8), 16)
                self.button((panel.right-107, y, 36, 32), '-', f'option:{key}:-{amount}', small=True)
                self.button((panel.right-63, y, 36, 32), '+', f'option:{key}:{amount}', small=True)
            self.button((x, panel.bottom-103, content_width, 34), self.t('그림자 ', 'Shadows ')+('ON' if profile['options']['shadows'] else 'OFF'), 'option:shadows:0', small=True)
            self.button((x, panel.bottom-56, content_width, 34), self.t('돌아가기', 'Back'), 'back', small=True)
        elif screen == Screen.HELP:
            lines = (('WASD  이동 / 마우스  시점 회전', 'WASD move / Mouse look'),
                     ('SPACE  점프 / 로프에서 놓고 점프', 'SPACE jump / release rope'),
                     ('E  로프 잡기 / SHIFT 상승 / CTRL 하강', 'E grab rope / SHIFT up / CTRL down'),
                     ('CTRL  지상에서 엎드리기 / 놓으면 일어서기', 'CTRL crouch / release to stand'),
                     ('CTRL + SPACE  현재 발판 한 층 내려가기', 'CTRL + SPACE drop one platform'),
                     ('TAB  커서 해제·고정 / ESC  메뉴·재개', 'TAB cursor / ESC menu or resume'),
                     ('F3  디버그 / 메뉴에서 도전 처음부터', 'F3 debug / Restart from menu'),
                     ('가시는 위·옆으로 튕깁니다. 반대 입력으로 제동!', 'Spikes launch you. Opposite input brakes.'),
                     ('정상 포털·꽃에 도달하면 스테이지 완료', 'Reach the summit portal or flowers.'),
                     ('HP·MP·레벨은 미연동 임시 표시입니다.', 'HP / MP / level are unlinked previews.'))
            spacing = min(35, (height-134)//len(lines))
            for i, line in enumerate(lines):
                self.text(self.t(*line), (x, panel.y+72+i*spacing), 14 if self.width < 700 else 16, width=content_width)
            self.button((x, panel.bottom-51, content_width, 32), self.t('돌아가기', 'Back'), 'back', small=True)
        if session.message:
            self.text(session.message if self.korean else 'Action processed.', (10, self.height-17), 13,
                      (255, 236, 167), width=self.width-20)

    def menu_buttons(self, panel, buttons, offset):
        step = (panel.height-offset-17)/len(buttons)
        for i, (ko, en, action) in enumerate(buttons):
            self.button((panel.x+22, panel.y+offset+int(i*step), panel.width-44, int(step)-6), self.t(ko, en), action)

    def draw_shop(self, session):
        # A small merchant window with item slots, rather than full-screen cards.
        outer = pygame.Rect(0, 0, min(920, self.width-24), min(552, self.height-24))
        outer.center = self.surface.get_rect().center
        self.panel(outer)
        self.caption((outer.x+7, outer.y+7, outer.width-14, 34), '이끼바늘 치장 상점', 'SHOP')
        sidebar = 166 if outer.width >= 800 else 0
        if sidebar:
            portrait = pygame.Rect(outer.x+14, outer.y+53, sidebar-12, outer.height-120)
            self.panel(portrait, top=(235, 241, 225, 255), bottom=(205, 220, 201, 255))
            self.panel((portrait.x+12, portrait.y+18, portrait.width-24, 154),
                       top=(246, 247, 230, 255), bottom=(193, 211, 193, 255))
            self.art('portrait:merchant', (portrait.centerx-48, portrait.y+34, 96, 120), '#c69b5b')
            self.text('이끼바늘', (portrait.centerx, portrait.y+192), 18, self.theme.blue, center=True, bold=True)
            self.wrapped('숲에서 찾은 작은 멋을 골라 보세요.', (portrait.x+14, portrait.y+220), portrait.width-28, 14)
            self.text('COSMETIC SHOP', (portrait.centerx, portrait.bottom-25), 13,
                      self.theme.muted, center=True, width=portrait.width-12)
        body_x = outer.x+14+sidebar
        body_width = outer.right-14-body_x
        self.panel((body_x, outer.y+51, body_width, 27),
                   top=(250, 236, 194, 255), bottom=(230, 213, 168, 255), radius=3)
        self.art('color', (body_x+5, outer.y+55, 14, 18), '#f6d56e')
        self.text(f'보유 메소   {session.profile["meso"]:,}', (body_x+25, outer.y+58), 14,
                  bold=True, width=body_width-34)
        columns = 2 if outer.width >= 680 else 1
        available = outer.height-153
        minimum = 86 if outer.height >= 450 else 76
        rows = max(1, min(4, available//minimum))
        per_page = columns*rows
        pages = (len(ITEMS)+per_page-1)//per_page
        self.shop_page = min(self.shop_page, pages-1)
        selected = ITEMS[self.shop_page*per_page:(self.shop_page+1)*per_page]
        cell_width = (body_width-6*(columns-1))//columns
        cell_height = available//rows
        slots = {'hat': '머리', 'color': '전신 색', 'back': '등', 'cape': '망토', 'hair': '헤어 장식'}
        for i, item in enumerate(selected):
            rect = pygame.Rect(body_x+(i % columns)*(cell_width+6), outer.y+84+(i//columns)*cell_height,
                               cell_width, cell_height-5)
            self.panel(rect, top=(254, 253, 245, 255), bottom=(237, 236, 222, 255), radius=3)
            slot = pygame.Rect(rect.x+8, rect.y+10, 42, 48)
            self.panel(slot, top=(185, 198, 200, 255), bottom=(237, 240, 225, 255), radius=3)
            self.art(item.shape, slot.inflate(-8, -8), item.color)
            owned = item.id in session.profile['owned']
            equipped = session.profile['equipped'].get(item.slot) == item.id
            text_x = slot.right+8
            button_width = 59
            self.text(item.name, (text_x, rect.y+9), 14, bold=True,
                      width=rect.right-text_x-8)
            self.text(f'{slots.get(item.slot, item.slot)} · {item.price:,} 메소',
                      (text_x, rect.y+29), 13, self.theme.muted,
                      width=rect.right-text_x-button_width-14)
            status = '장착 중' if equipped else '보유 중' if owned else '미보유'
            if item.shape == 'pending':status += ' · 모델 준비중'
            self.text(status, (text_x, rect.y+48), 13,
                      self.theme.blue if owned else self.theme.muted,
                      width=rect.right-text_x-button_width-14)
            self.button((rect.right-button_width-7, rect.bottom-33, button_width, 26),
                        '해제' if equipped else '장착' if owned else '구매',
                        ('equip:' if owned else 'buy:')+item.id, small=True)
        pygame.draw.line(self.surface, (171, 160, 135), (outer.x+12, outer.bottom-66), (outer.right-13, outer.bottom-66))
        self.text(session.message or '치장 전용 · 능력치 영향 없음', (outer.x+15, outer.bottom-59), 13,
                  self.theme.blue, width=outer.width-30)
        self.button((outer.right-110, outer.bottom-38, 94, 27), '닫기', 'back', small=True)
        centre = body_x+body_width//2
        self.button((centre-66, outer.bottom-38, 30, 27), '<', 'shop:page:-1', small=True)
        self.text(f'{self.shop_page+1} / {pages}', (centre, outer.bottom-24), 13, center=True)
        self.button((centre+35, outer.bottom-38, 30, 27), '>', 'shop:page:1', small=True)

    def upload(self):
        if self.program is None:
            return
        enabled = {state: bool(glIsEnabled(state)) for state in (GL_DEPTH_TEST, GL_CULL_FACE, GL_BLEND, GL_SCISSOR_TEST)}
        program = int(glGetIntegerv(GL_CURRENT_PROGRAM))
        vao = int(glGetIntegerv(GL_VERTEX_ARRAY_BINDING))
        viewport = glGetIntegerv(GL_VIEWPORT)
        active = int(glGetIntegerv(GL_ACTIVE_TEXTURE))
        blend = [int(glGetIntegerv(state)) for state in (GL_BLEND_SRC_RGB, GL_BLEND_DST_RGB, GL_BLEND_SRC_ALPHA, GL_BLEND_DST_ALPHA)]
        equations = [int(glGetIntegerv(state)) for state in (GL_BLEND_EQUATION_RGB, GL_BLEND_EQUATION_ALPHA)]
        glActiveTexture(GL_TEXTURE0)
        texture = int(glGetIntegerv(GL_TEXTURE_BINDING_2D))
        try:
            glBindTexture(GL_TEXTURE_2D, self.texture)
            # SDL's native BGRA buffer avoids an entire channel-conversion pass.
            # Other pixel layouts keep the portable RGBA conversion.
            native=(self.surface.get_masks()==(0xff0000,0xff00,0xff,0xff000000)
                    and self.surface.get_pitch()==self.width*4)
            pixels = self.surface.get_buffer().raw if native else pygame.image.tobytes(self.surface,'RGBA')
            pixel_format=GL_BGRA if native else GL_RGBA
            previous = getattr(self,'_uploaded_pixels',None)
            if pixels != previous:
                if previous is None or len(previous)!=len(pixels):
                    glTexSubImage2D(GL_TEXTURE_2D,0,0,0,self.width,self.height,pixel_format,GL_UNSIGNED_BYTE,pixels)
                else:
                    current=np.frombuffer(pixels,np.uint32).reshape(self.height,self.width)
                    old=np.frombuffer(previous,np.uint32).reshape(self.height,self.width)
                    changed=current!=old
                    rows=np.flatnonzero(np.any(changed,axis=1));cols=np.flatnonzero(np.any(changed,axis=0))
                    y0,y1=int(rows[0]),int(rows[-1])+1;x0,x1=int(cols[0]),int(cols[-1])+1
                    patch=np.ascontiguousarray(current[y0:y1,x0:x1]).view(np.uint8).reshape(y1-y0,x1-x0,4)
                    glTexSubImage2D(GL_TEXTURE_2D,0,x0,y0,x1-x0,y1-y0,pixel_format,GL_UNSIGNED_BYTE,patch)
                self._uploaded_pixels=pixels
            glViewport(0, 0, self.width, self.height)
            glDisable(GL_DEPTH_TEST)
            glDisable(GL_CULL_FACE)
            glDisable(GL_SCISSOR_TEST)
            glEnable(GL_BLEND)
            glBlendEquationSeparate(GL_FUNC_ADD, GL_FUNC_ADD)
            glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA)
            glUseProgram(self.program.id)
            self.program.i('text_tex', 0)
            glBindVertexArray(self.vao)
            glDrawArrays(GL_TRIANGLES, 0, 3)
        finally:
            glBindVertexArray(vao)
            glUseProgram(program)
            glBindTexture(GL_TEXTURE_2D, texture)
            glActiveTexture(active)
            glBlendFuncSeparate(*blend)
            glBlendEquationSeparate(*equations)
            glViewport(*viewport)
            for state, was_enabled in enabled.items():
                (glEnable if was_enabled else glDisable)(state)
