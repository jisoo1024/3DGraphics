"""Character lifecycle, local atomic transactions and modal village services."""
from copy import deepcopy
from uuid import uuid4

from .character import make_character, nickname
from .economy import debit
from .inventory import purchase, toggle_equip
from .progress import Progress, Screen
from .ranking import LocalRanking
from .stages import STAGES
from .village import VILLAGE, FACILITIES, nearest_interaction
from .world import StageWorld


RENAME_COST = 1500
WORLD_SCREENS = (Screen.PLAYING, Screen.TOWN)
MODALS = (Screen.SHOP, Screen.HELP, Screen.SETTINGS, Screen.RANKING, Screen.RENAME, Screen.DIALOGUE)


class Session:
    def __init__(self, store, ranking_provider=None):
        self.store = store
        self.profile = store.load()
        self.progress = Progress(self.profile)
        self.world = None
        self.message = store.notice
        self.revision = 0
        self.pending_rename = None
        self.dialogue = ('마을 주민', '')
        self.ranking_provider = ranking_provider or LocalRanking()
        self._transaction_busy = False
        if self.profile.get('character'):
            self.enter_town()

    def save(self):
        success = self.store.write(self.profile)
        if not success:
            self.message = self.store.notice
        return success

    def _transaction(self, operation):
        """Write the complete candidate first; publish in memory only on success."""
        if self._transaction_busy:
            return False
        self._transaction_busy = True
        try:
            candidate = deepcopy(self.profile)
            success, message = operation(candidate)
            if not success:
                self.message = message
                return False
            try:
                written = self.store.write(candidate)
            except (OSError, ValueError):
                written = False
            if not written:
                self.message = self.store.notice or '저장하지 못했습니다. 변경하지 않았습니다.'
                return False
            for key, value in candidate.items():
                if isinstance(value, dict) and isinstance(self.profile.get(key), dict):
                    self.profile[key].clear()
                    self.profile[key].update(value)
                else:
                    self.profile[key] = value
            self.message = message
            self.revision += 1
            return True
        finally:
            self._transaction_busy = False

    def create_character(self, name, appearance=None):
        if self.profile.get('character'):
            self.message = '이미 생성된 캐릭터가 있습니다.'
            return False
        try:
            character = make_character(name, appearance)
        except ValueError as error:
            self.message = str(error)
            return False
        def create(candidate):
            candidate['character'] = character
            return True, '캐릭터를 생성했습니다. 별빛나무 마을에 오신 것을 환영합니다.'
        if not self._transaction(create):
            return False
        self.enter_town()
        return True

    def enter_town(self):
        if self.world:
            self.world.dispose()
        self.pending_rename = None
        self.progress.active = False
        if not self.profile.get('character'):
            self.world = None
            self.progress.screen = Screen.CREATE
        else:
            self.world = StageWorld(VILLAGE)
            self.progress.screen = Screen.TOWN
        self.progress.return_screen = self.progress.screen
        self.revision += 1

    def load_stage(self):
        if self.world:
            self.world.dispose()
        self.world = StageWorld(STAGES[self.progress.stage_index])
        self.revision += 1

    def start(self):
        if not self.profile.get('character'):
            self.progress.screen = Screen.CREATE
            self.message = '먼저 무료로 캐릭터를 생성해 주세요.'
            return False
        self.progress.start()
        self.load_stage()
        return True

    def lobby(self):
        self.enter_town()
        self.save()

    def interaction_target(self):
        return nearest_interaction(self.world) if self.world and self.progress.screen in WORLD_SCREENS else None

    def interact(self):
        target = self.interaction_target()
        if target is None:
            return False
        if target.action == 'rope':
            return self.world.grab_rope()
        if target.action == 'dialogue':
            facility = next(f for f in FACILITIES if f.id == target.id)
            self.dialogue = (facility.name, facility.dialogue)
        self.action(target.action)
        return True

    def prepare_rename(self, value):
        if self.progress.screen != Screen.RENAME:
            return False
        name, error = nickname(value)
        if not error and name == self.profile['character']['nickname']:
            error = '현재 닉네임과 같습니다.'
        if not error and self.profile['meso'] < RENAME_COST:
            error = '메소가 부족합니다. 변경 비용은 1,500 메소입니다.'
        if error:
            self.message = error
            return False
        self.pending_rename = {'token': uuid4().hex, 'old': self.profile['character']['nickname'], 'new': name}
        self.progress.screen = Screen.RENAME_CONFIRM
        self.message = ''
        return True

    def confirm_rename(self, token):
        pending = self.pending_rename
        if (self.progress.screen != Screen.RENAME_CONFIRM or not pending or pending['token'] != token):
            return False
        self.pending_rename = None  # consume once, even if a save fails
        def rename(candidate):
            name, error = nickname(pending['new'])
            if error or candidate['character']['nickname'] != pending['old'] or name == pending['old']:
                return False, error or '닉네임 변경 요청이 만료되었습니다.'
            success, error = debit(candidate, RENAME_COST)
            if not success:
                return False, error
            candidate['character']['nickname'] = name
            return True, f'{name}(으)로 변경했습니다. 1,500 메소를 사용했습니다.'
        success = self._transaction(rename)
        self.progress.screen = Screen.TOWN if success else Screen.RENAME
        return success

    def update(self, dt, move=(0, 0), climb=0):
        if self.progress.screen not in WORLD_SCREENS or self.world is None:
            return
        previous = self.world.time
        self.world.update(dt, move, climb)
        if self.progress.screen == Screen.TOWN:
            return
        self.progress.tick(self.world.time-previous)
        if self.world.completed:
            self.progress.finish_stage()
            if self.progress.screen == Screen.PLAYING:
                self.load_stage()
            else:
                self.world.dispose()
                self.save()

    def action(self, action):
        progress = self.progress
        if action == 'start':
            return self.start()
        if action in ('lobby', 'town'):
            self.lobby()
        elif action == 'resume':
            progress.resume()
        elif action in ('shop', 'help', 'settings', 'ranking', 'rename', 'dialogue'):
            if action in ('shop', 'ranking', 'rename', 'dialogue') and not self.profile.get('character'):
                return False
            progress.return_screen = progress.screen
            progress.screen = Screen(action)
            self.message = ''
        elif action == 'back':
            if progress.screen == Screen.RENAME_CONFIRM:
                self.pending_rename = None
                progress.screen = Screen.RENAME
            else:
                self.pending_rename = None
                progress.screen = progress.return_screen
        elif action.startswith('rename:confirm:'):
            return self.confirm_rename(action.split(':', 2)[2])
        elif action.startswith('buy:'):
            if progress.screen != Screen.SHOP:return False
            return self._transaction(lambda p: purchase(p, action.split(':', 1)[1]))
        elif action.startswith('equip:'):
            if progress.screen != Screen.SHOP:return False
            return self._transaction(lambda p: toggle_equip(p, action.split(':', 1)[1]))
        elif action.startswith('option:'):
            _, key, amount = action.split(':')
            if key not in self.profile['options']:
                return False
            def option(candidate):
                if key == 'shadows':
                    candidate['options'][key] = not candidate['options'][key]
                else:
                    low, high = (.2, 3) if key == 'sensitivity' else (0, 1)
                    candidate['options'][key] = round(max(low, min(high, candidate['options'][key]+float(amount))), 2)
                return True, ''
            return self._transaction(option)
        return True
