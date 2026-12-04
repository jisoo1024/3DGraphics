"""Book-style creation and village service forms, with SDL Hangul IME input."""
import pygame
import numpy as np

from .character import APPEARANCE, CATEGORY_NAMES, default_appearance, display_name, nickname
from .progress import Screen
from .session import RENAME_COST
from .selection import SLOTS


class NameEditor:
    def __init__(self, text=''):
        self.text, self.composition = text, ''
        self.cursor = len(text)
        self.select_all = False

    def handle(self, event):
        if event.type == pygame.TEXTEDITING:
            self.composition = event.text
        elif event.type == pygame.TEXTINPUT:
            if self.select_all:
                self.text, self.cursor, self.select_all = '', 0, False
            value = self.text[:self.cursor]+event.text+self.text[self.cursor:]
            if len(value) <= 48:
                self.text = value
                self.cursor += len(event.text)
            self.composition = ''
        elif event.type == pygame.KEYDOWN:
            key = event.key
            if key == pygame.K_a and getattr(event, 'mod', 0) & pygame.KMOD_CTRL:
                self.select_all = True
            elif key in (pygame.K_BACKSPACE, pygame.K_DELETE) and not self.composition:
                if self.select_all:
                    self.text, self.cursor, self.select_all = '', 0, False
                elif key == pygame.K_BACKSPACE and self.cursor:
                    self.text = self.text[:self.cursor-1]+self.text[self.cursor:]
                    self.cursor -= 1
                elif key == pygame.K_DELETE:
                    self.text = self.text[:self.cursor]+self.text[self.cursor+1:]
            elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_HOME, pygame.K_END):
                self.cursor = (0 if key == pygame.K_HOME else len(self.text) if key == pygame.K_END else
                               max(0, min(len(self.text), self.cursor+(-1 if key == pygame.K_LEFT else 1))))
                self.select_all = False


class TownScreens:
    def draw_selection(self,session):
        w,h=self.width,self.height
        # Parchment page edges surround the live treehouse and plank bridge.
        for rect in ((0,0,20,h),(w-20,0,20,h),(0,0,w,22),(0,h-90,w,90)):
            self.panel(rect,top=(250,242,214,255),bottom=(220,200,154,255),radius=0)
        pygame.draw.rect(self.surface,(85,63,40),(3,3,w-6,h-6),9,border_radius=14)
        pygame.draw.rect(self.surface,(225,198,137),(11,11,w-22,h-22),2,border_radius=10)
        self.panel((30,27,min(350,w-160),80),top=(255,247,220,245),bottom=(237,224,184,245))
        self.text('FOREST OF PATIENCE',(45,37),10,(141,120,79))
        self.text('다시, 숲으로 떠날 시간',(45,56),22 if w>700 else 16,bold=True,width=w-220)
        self.text('함께할 모험가를 선택해 주세요.',(45,85),12,(121,119,94))
        self.button((w-118,30,88,30),'환경 설정','settings',small=True)
        from camera import look_at,ortho
        half=6.4*h/w
        cy=1.6 if w<900 else 1.35+.44*half
        view,proj=look_at((0,cy,16),(0,cy,0)),ortho(-6.4,6.4,-half,half,.1,60)
        characters=session.roster['characters']
        for slot,pos in enumerate(SLOTS):
            point=proj@view@np.r_[np.array(pos)+(0,.65,0),1];point/=point[3]
            x=(point[0]*.5+.5)*w;y=(-point[1]*.5+.5)*h
            height=2.15/12.8*w;width=min(165,w*.16)
            rect=pygame.Rect(x-width/2,y-height/2,width,height)
            index=session.selection_page*3+slot
            if index<len(characters):
                c=characters[index];selected=c['id']==session.roster['selected_id']
                self.buttons.append((rect,'select-character:'+c['id']))
                if selected:
                    pygame.draw.rect(self.surface,(255,242,169),rect,2,border_radius=18)
                    self.text('선택한 모험가',(rect.centerx,rect.top+9),11,(255,244,195),center=True,width=width)
                self.panel((rect.x,rect.bottom-43,rect.width,27),top=(255,244,211,245),bottom=(231,211,162,245))
                self.text(c['character']['nickname'],(rect.centerx,rect.bottom-30),14,center=True,width=width-8)
                self.text(f"{c['meso']:,} 메소",(rect.centerx,rect.bottom-7),11,(255,245,205),center=True,width=width)
            else:
                self.buttons.append((rect,'create'))
                self.text('+',(rect.centerx,rect.centery),32,(255,245,212),center=True)
                self.text('빈 슬롯',(rect.centerx,rect.bottom-24),13,(255,245,212),center=True,width=width)
        bx=w-196;by=max(115,int(h*.32));bw=164
        if w>=900:self.panel((bx+bw//2-6,by-10,12,195),top=(131,90,50,255),bottom=(86,58,34,255))
        for i,(label,action,enabled) in enumerate((('게임 시작','start-selected',bool(session.profile['character'])),('캐릭터 만들기','create',True),('캐릭터 삭제','delete-request',bool(session.profile['character'])))):
            rect=(30+i*((w-60)//3+2),h-130,(w-66)//3,34) if w<900 else (bx,by+i*55,bw,42)
            rect=pygame.Rect(rect)
            self.panel(rect,top=(181,128,67,255) if enabled else (150,143,118,255),bottom=(134,85,42,255) if enabled else (121,116,100,255),radius=3)
            for y in range(rect.top+7,rect.bottom-3,9):pygame.draw.line(self.surface,(161,112,57),(rect.left+5,y),(rect.right-5,y))
            pygame.draw.rect(self.surface,(226,186,113),rect.inflate(-4,-4),1,border_radius=2)
            self.text(label,rect.center,14,(255,241,203),center=True,width=rect.width-12,bold=True)
            if enabled:self.buttons.append((rect,action))
        self.text(display_name(session.profile) if session.profile['character'] else '첫 모험가를 만들어 주세요.',(35,h-66),16,bold=True,width=w-210)
        self.text(session.message or '캐릭터를 선택한 뒤 게임 시작을 눌러 주세요.',(35,h-40),12,(130,111,76),width=w-210)
        self.button((w-158,h-62,30,28),'〈','selection-page:-1',small=True)
        self.text(f"{session.selection_page+1} / {len(characters)//3+1}",(w-90,h-48),13,center=True)
        self.button((w-52,h-62,30,28),'〉','selection-page:1',small=True)
    def init_town_ui(self):
        self.editor = NameEditor()
        self.creation_appearance = default_appearance()
        self.form_screen = None
        self.shop_page = 0
        self.projection = None
        self.input_active = False

    def sync_form(self, session):
        screen = session.progress.screen
        if screen in (Screen.CREATE, Screen.RENAME) and self.form_screen != screen:
            self.editor = NameEditor('' if screen == Screen.CREATE else display_name(session.profile))
            self.form_screen = screen
        if screen in (Screen.CREATE, Screen.RENAME):
            if not self.input_active and pygame.display.get_init() and pygame.display.get_surface() is not None:
                pygame.key.start_text_input()
                pygame.key.set_repeat(400, 35)
                self.input_active = True
        else:
            if self.input_active and pygame.display.get_init():
                pygame.key.stop_text_input()
                pygame.key.set_repeat()
                self.input_active = False
            if screen not in (Screen.RENAME_CONFIRM, Screen.HELP, Screen.SETTINGS):
                self.form_screen = None

    def handle_text(self, event, session):
        self.sync_form(session)
        if session.progress.screen not in (Screen.CREATE, Screen.RENAME):
            return False
        if event.type not in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING):
            return False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.editor.composition:
                self.editor.composition = ''
                return True
            return session.progress.screen == Screen.CREATE
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not self.editor.composition:
                self.activate(session, 'character:create' if session.progress.screen == Screen.CREATE else 'rename:request')
            return True
        self.editor.handle(event)
        if event.type in (pygame.TEXTINPUT, pygame.KEYDOWN):
            session.message = ''
        return True

    def preview_profile(self, session):
        if session.progress.screen != Screen.CREATE:
            return session.profile
        return {**session.profile, 'equipped': {},
                'character': {'nickname': self.editor.text, 'appearance': self.creation_appearance}}

    def town_action(self, session, action):
        if action.startswith('appearance:'):
            _, category, step = action.split(':')
            options = APPEARANCE[category]
            index = next(i for i, o in enumerate(options) if o.id == self.creation_appearance[category])
            self.creation_appearance[category] = options[(index+int(step)) % len(options)].id
            session.message = ''
        elif action == 'character:create':
            if not self.editor.composition:
                session.create_character(self.editor.text, self.creation_appearance)
        elif action == 'rename:request':
            if not self.editor.composition:
                session.prepare_rename(self.editor.text)
        elif action == 'text:nickname':
            self.editor.cursor = len(self.editor.text)
            if pygame.display.get_init() and pygame.display.get_surface() is not None:
                pygame.key.start_text_input()
        elif action.startswith('shop:page:'):
            self.shop_page = max(0, self.shop_page+int(action.rsplit(':', 1)[1]))
        else:
            return False
        return True

    def wrapped(self, value, xy, width, size=14, color=None, limit=3):
        lines, line = [], ''
        for char in str(value):
            if self.font(size).size(line+char)[0] > width and line:
                lines.append(line); line = ''
            line += char
        if line:lines.append(line)
        for i, text in enumerate(lines[:limit]):
            self.text(text, (xy[0], xy[1]+i*(size+4)), size, color, width=width)

    def form_button(self, rect, label, action, enabled):
        if enabled:
            self.button(rect, label, action, small=True)
        else:
            rect = pygame.Rect(rect)
            self.panel(rect, top=(207, 207, 195, 255), bottom=(178, 183, 176, 255), radius=5)
            self.text(label, rect.center, 14, (103, 107, 105), center=True, width=rect.width-10)

    def name_field(self, rect):
        rect = pygame.Rect(rect)
        self.panel(rect, top=(255, 253, 234, 255), bottom=(239, 234, 211, 255), radius=4)
        pygame.draw.rect(self.surface, self.theme.blue, rect, 1, border_radius=4)
        value = (self.editor.text[:self.editor.cursor]+self.editor.composition+self.editor.text[self.editor.cursor:]) or '닉네임 입력'
        if self.editor.select_all:
            pygame.draw.rect(self.surface, (191, 217, 232), rect.inflate(-12, -12), border_radius=2)
        cursor = self.editor.cursor+len(self.editor.composition)
        start = 0
        while start < cursor and self.font(16).size(value[start:cursor])[0] > rect.width-20:
            start += 1
        self.text(value[start:], (rect.x+8, rect.y+9), 16, width=rect.width-16)
        caret = min(rect.right-7, rect.x+8+self.font(16).size(value[start:cursor])[0])
        if pygame.time.get_ticks()//500 % 2 == 0:
            pygame.draw.line(self.surface, self.theme.blue, (caret, rect.y+7), (caret, rect.bottom-6))
        self.buttons.append((rect, 'text:nickname'))
        if pygame.display.get_init() and pygame.display.get_surface() is not None:
            pygame.key.set_text_input_rect(rect)

    def draw_creation(self, session):
        self.sync_form(session)
        w, h = self.width, self.height
        margin = 12 if w < 700 else 24
        top = 53 if h < 500 else 82
        side = min(264, max(148, int(w*.23)))
        left = pygame.Rect(margin, top, side, h-top-20)
        right = pygame.Rect(w-margin-side, top, side, h-top-20)
        # The forest/player/pedestal are real 3D art behind the open page centre.
        frame_key = (w, h)
        if getattr(self, '_book_key', None) != frame_key:
            self._book_key = frame_key
            self._book = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(self._book, (90, 68, 42, 255), (3, 3, w-6, h-6), 8, border_radius=12)
            pygame.draw.rect(self._book, (235, 218, 167, 255), (9, 9, w-18, h-18), 2, border_radius=8)
            pygame.draw.rect(self._book, (181, 145, 87, 255), (12, 12, w-24, h-24), 1, border_radius=7)
            for x in (15, w-16):
                for y in (15, h-16):
                    pygame.draw.circle(self._book, (112, 82, 42), (x, y), 7)
                    pygame.draw.circle(self._book, (243, 204, 119), (x, y), 4)
            # Small stacked page edges, with gold spine stitching.
            for offset in (4, 7):
                pygame.draw.line(self._book, (246, 233, 195), (25, h-offset-9), (w-26, h-offset-9))
            for x, direction in ((18, 1), (w-25, -1)):
                for y in range(20, h-25, 32):
                    pygame.draw.ellipse(self._book, (69, 103, 58, 220), (x-4+direction*3, y, 13, 21))
        self.surface.blit(self._book, (0, 0))
        self.panel((margin, 14, min(420, w-180), 30), top=(247, 232, 191, 245), bottom=(221, 202, 153, 245))
        self.text('숲에 쓰는 첫 번째 이야기', (margin+10, 20), 22 if w > 600 else 16, bold=True, width=min(400, w-200))
        self.button((w-151, 15, 62, 28), '설정', 'settings', small=True)
        self.button((w-81, 15, 62, 28), '돌아가기', 'character-select', small=True)
        for rect in (left, right):
            self.panel(rect, top=(245, 232, 196, 249), bottom=(215, 201, 163, 249))
        self.caption((left.x+6, left.y+6, left.width-12, 28), '외형 고르기')
        row_height = min(78, (left.height-42)//5)
        for i, (category, options) in enumerate(APPEARANCE.items()):
            y = left.y+42+i*row_height
            option = next(o for o in options if o.id == self.creation_appearance[category])
            self.panel((left.x+6, y+15, left.width-12, 29), top=(252, 252, 245, 255), bottom=(215, 225, 224, 255), radius=3)
            self.text(CATEGORY_NAMES[category], (left.x+10, y), 13, self.theme.blue, bold=True)
            self.button((left.x+8, y+17, 25, 25), '<', f'appearance:{category}:-1', small=True)
            self.button((left.right-33, y+17, 25, 25), '>', f'appearance:{category}:1', small=True)
            self.text(option.name, (left.centerx, y+30), 13, center=True, width=left.width-72)
        self.caption((right.x+6, right.y+6, right.width-12, 28), '닉네임')
        field = pygame.Rect(right.x+12, right.y+48, right.width-24, 34)
        self.name_field(field)
        name, error = nickname(self.editor.text)
        message = session.message or error or '사용 가능한 입력 형식입니다.'
        if self.editor.composition:message = '한글 입력을 완료해 주세요.'
        self.wrapped(message, (field.x, field.bottom+14), field.width, 13,
                     (160, 70, 51) if error or session.message else self.theme.blue, 3)
        self.wrapped('한글·영문·숫자 2~12자 / 공백 불가',
                     (field.x, right.y+150), field.width, 13, self.theme.ink, 3)
        self.wrapped('로컬 저장 · 중복 검사 없음', (field.x, right.y+204), field.width, 13, self.theme.muted, 3)
        self.form_button((right.x+10, right.bottom-44, right.width-20, 32), '캐릭터 생성', 'character:create',
                         not error and not self.editor.composition)
        center_width = max(1, right.left-left.right-16)
        if center_width > 250:
            self.caption(((left.right+right.left)//2-120, top+12, 240, 32), '나의 모험가', 'NEW')
        self.text('외형 미리보기', ((left.right+right.left)//2, int(h*.8)), 14, (255, 244, 210),
                  center=True, width=center_width)
        self.text('헤어 · 얼굴 · 의상 선택 즉시 적용', ((left.right+right.left)//2, int(h*.8)+22),
                  13, (242, 230, 196), center=True, width=center_width)

    def service_panel(self, title, height=400):
        rect = pygame.Rect(0, 0, min(580, self.width-24), min(height, self.height-24))
        rect.center = (self.width//2, self.height//2)
        self.panel(rect)
        self.caption((rect.x+7, rect.y+7, rect.width-14, 34), title, 'NPC')
        self.panel((rect.x+10, rect.y+48, rect.width-20, rect.height-106),
                   top=(255, 255, 247, 255), bottom=(246, 242, 224, 255), radius=3)
        return rect

    def draw_service(self, session):
        screen = session.progress.screen
        if screen == Screen.RANKING:
            rect = self.service_panel('숲의 기록판')
            self.wrapped(session.ranking_provider.source, (rect.x+20, rect.y+56), rect.width-40, 13, self.theme.muted, 2)
            y = rect.y+100
            for label, x in (('순위', rect.x+20), ('닉네임', rect.x+80), ('기록', rect.right-110)):
                self.text(label, (x, y), 14, bold=True)
            entries = session.ranking_provider.entries(session.profile)
            if not entries:
                self.wrapped('아직 등록된 기록이 없습니다.', (rect.x+20, y+42), rect.width-40, 16)
            for i, entry in enumerate(entries[:max(1, (rect.height-180)//34)]):
                row = pygame.Rect(rect.x+14, y+27+i*34, rect.width-28, 30)
                if entry.current_player:self.panel(row, top=(197, 228, 237, 255), bottom=(174, 211, 224, 255))
                self.text(str(entry.rank), (row.x+8, row.y+7), 14)
                self.text(entry.nickname+(' · 나' if entry.current_player else ''), (rect.x+80, row.y+7), 14, width=rect.width-210)
                self.text(f'{entry.seconds:.2f}초', (rect.right-110, row.y+7), 14, width=95)
            self.button((rect.right-150, rect.bottom-48, 130, 32), '닫기', 'back', small=True)
        elif screen == Screen.RENAME:
            self.sync_form(session)
            rect = self.service_panel('이름지기와 이야기')
            self.text('현재 닉네임  '+display_name(session.profile), (rect.x+20, rect.y+56), 16, width=rect.width-40)
            self.text(f'보유 {session.profile["meso"]:,} 메소 / 비용 1,500 메소', (rect.x+20, rect.y+84), 14, width=rect.width-40)
            self.name_field((rect.x+20, rect.y+114, rect.width-40, 34))
            name, error = nickname(self.editor.text)
            if not error and name == display_name(session.profile):error = '현재 닉네임과 같습니다.'
            if not error and session.profile['meso'] < RENAME_COST:error = '메소가 부족합니다.'
            self.wrapped(session.message or error or '한글·영문·숫자 2~12자 · 로컬 전용, 중복 검사 없음',
                         (rect.x+20, rect.y+166), rect.width-40, 14, (155, 72, 51) if error or session.message else self.theme.blue, 3)
            self.form_button((rect.right-240, rect.bottom-48, 220, 32), '변경 내용 확인', 'rename:request', not error and not self.editor.composition)
            self.button((rect.x+20, rect.bottom-48, 100, 32), '닫기', 'back', small=True)
        elif screen == Screen.RENAME_CONFIRM:
            rect = self.service_panel('닉네임 변경 최종 확인')
            pending = session.pending_rename
            if pending:
                self.text(pending['new'], (rect.x+24, rect.y+82), 24, self.theme.blue, bold=True, width=rect.width-48)
                self.wrapped('새 닉네임으로 변경하고 1,500 메소를 사용합니다. 저장 성공 시에만 차감됩니다.',
                             (rect.x+24, rect.y+132), rect.width-48, 16, limit=4)
                self.button((rect.right-260, rect.bottom-48, 240, 32), '1,500 메소 사용 · 변경',
                            'rename:confirm:'+pending['token'], small=True)
            self.button((rect.x+20, rect.bottom-48, 100, 32), '취소', 'back', small=True)
        elif screen == Screen.DIALOGUE:
            rect = self.service_panel(session.dialogue[0], height=250)
            self.panel((rect.x+20, rect.y+68, 82, 108), top=(215, 229, 225, 255), bottom=(175, 200, 189, 255))
            self.art('portrait:fairy', (rect.x+25, rect.y+74, 72, 90), '#9ebd89')
            self.wrapped(session.dialogue[1],
                         (rect.x+120, rect.y+76), rect.width-144, 16, limit=5)
            self.button((rect.right-160, rect.bottom-48, 140, 32), '대화 마치기', 'back', small=True)
        else:
            return False
        return True
