"""Character lifecycle, local atomic transactions and modal village services."""
from copy import deepcopy
from uuid import uuid4

from .character import make_character, nickname
from .economy import debit
from .inventory import purchase, toggle_equip, equip_item, unequip_item, CATALOG, SERVICE_SLOTS
from .progress import Progress, Screen
from .ranking import LocalRanking
from .stages import STAGES
from .village import VILLAGE, FACILITIES, nearest_interaction
from .world import StageWorld
from .roster import selected_profile, update_profile, add_character, select_character, delete_character


RENAME_COST = 1500
WORLD_SCREENS = (Screen.PLAYING, Screen.TOWN)
MODALS = (Screen.SHOP, Screen.HELP, Screen.SETTINGS, Screen.RANKING, Screen.RENAME, Screen.DIALOGUE)
MODALS += (Screen.SALON,Screen.CLINIC,Screen.INVENTORY,Screen.EQUIPMENT)


class Session:
    def __init__(self, store, ranking_provider=None):
        self.store = store
        self.roster = store.load_roster()
        self.profile = selected_profile(self.roster)
        self.progress = Progress(self.profile)
        self.world = None
        self.message = store.notice
        self.revision = 0
        self.pending_rename = None
        self.dialogue = ('마을 주민', '')
        self.ranking_provider = ranking_provider or LocalRanking()
        self._transaction_busy = False
        self.pending_delete = None
        self.selection_page = next((i//3 for i,c in enumerate(self.roster['characters']) if c['id']==self.roster['selected_id']),0)
        self.progress.screen = Screen.SELECT
        self.progress.return_screen = Screen.SELECT

    def save(self):
        candidate=update_profile(self.roster,self.profile)
        success = self.store.write_roster(candidate)
        if success:self.roster=candidate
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
                next_roster=update_profile(self.roster,candidate)
                written = self.store.write_roster(next_roster)
            except (OSError, ValueError):
                written = False
            if not written:
                self.message = self.store.notice or '저장하지 못했습니다. 변경하지 않았습니다.'
                return False
            self.roster=next_roster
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
        try:
            next_roster=add_character(self.roster,name,appearance)
        except ValueError as error:
            self.message = str(error)
            return False
        if not self.commit_roster(next_roster):return False
        self.selection_page=(len(self.roster['characters'])-1)//3
        self.progress.screen=Screen.SELECT
        self.progress.return_screen=Screen.SELECT
        return True

    def commit_roster(self,candidate):
        if not self.store.write_roster(candidate):
            self.message=self.store.notice;return False
        self.roster=candidate
        self.profile.clear();self.profile.update(selected_profile(candidate))
        self.revision+=1;self.message=''
        return True

    def character_selection(self):
        if not self.save():return False
        if self.world:self.world.dispose()
        self.world=None;self.progress.active=False
        self.progress.screen=Screen.SELECT;self.progress.return_screen=Screen.SELECT
        self.pending_delete=None;self.revision+=1
        return True

    @property
    def front_screen(self):
        screen=self.progress.screen
        return screen in (Screen.SELECT,Screen.CREATE,Screen.MODE,Screen.DELETE_CONFIRM) or (self.world is None and screen in MODALS)

    @property
    def music_scene(self):
        return 'login' if self.front_screen else f'stage{self.progress.stage_index+1}' if self.progress.active else 'lobby'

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
        if target is None or target.key != 'E':
            return False
        if target.action == 'flowers':
            return self.world.activate_goal('E')
        if target.action == 'dialogue':
            facility = next(f for f in FACILITIES if f.id == target.id)
            self.dialogue = (facility.name, facility.dialogue)
        self.action(target.action)
        return True

    def portal(self):
        target = self.interaction_target()
        if target is None or target.key != 'SHIFT':
            return False
        if target.action == 'rope':
            return self.world.grab_rope()
        if target.action == 'portal':
            return self.world.activate_goal('SHIFT')
        if target.action == 'start':
            return self.start()
        return False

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
        if action in ('inventory','equipment'):
            if not self.world or not self.profile.get('character'):return False
            if progress.screen not in (*WORLD_SCREENS,Screen.SHOP,Screen.SALON,Screen.CLINIC,Screen.INVENTORY,Screen.EQUIPMENT):return False
            if progress.screen==Screen(action):return self.action('back')
            if progress.screen in WORLD_SCREENS:progress.return_screen=progress.screen
            progress.screen=Screen(action);self.message='';return True
        if action.startswith('unequip:'):
            if progress.screen not in (Screen.EQUIPMENT,Screen.INVENTORY):return False
            return self._transaction(lambda p:unequip_item(p,action.split(':',1)[1]))
        if action.startswith('style-reset:'):
            slot=action.split(':',1)[1]
            expected=Screen.SALON if slot=='hair' else Screen.CLINIC if slot=='eyes' else None
            if progress.screen!=expected:return False
            def reset(p):
                p['equipped'].pop(slot,None);return True,'기본 외형으로 돌아왔습니다.'
            return self._transaction(reset)
        if action == 'character-select':return self.character_selection()
        if action == 'create':
            progress.screen=Screen.CREATE;self.message='';return True
        if action.startswith('select-character:'):
            return self.commit_roster(select_character(self.roster,action.split(':',1)[1]))
        if action.startswith('selection-page:'):
            self.selection_page=max(0,min(len(self.roster['characters'])//3,self.selection_page+int(action.rsplit(':',1)[1])));return True
        if action == 'start-selected':
            if not self.profile.get('character'):return False
            progress.screen=Screen.MODE;return True
        if action == 'delete-request':
            if not self.profile.get('character'):return False
            self.pending_delete=dict(id=self.roster['selected_id'],name=self.profile['character']['nickname'],token=uuid4().hex)
            progress.screen=Screen.DELETE_CONFIRM;return True
        if action.startswith('delete-confirm:'):
            p=self.pending_delete
            if progress.screen!=Screen.DELETE_CONFIRM or not p or p['token']!=action.split(':',1)[1]:return False
            if not self.commit_roster(delete_character(self.roster,p['id'])):return False
            self.selection_page=next((i//3 for i,c in enumerate(self.roster['characters']) if c['id']==self.roster['selected_id']),0)
            self.pending_delete=None;progress.screen=Screen.SELECT;return True
        if action == 'delete-cancel':
            self.pending_delete=None;progress.screen=Screen.SELECT;return True
        if action == 'start':
            return self.start()
        if action in ('lobby', 'town'):
            self.lobby()
        elif action == 'resume':
            progress.resume()
        elif action in ('shop', 'salon', 'clinic', 'help', 'settings', 'ranking', 'rename', 'dialogue'):
            if action in ('shop', 'salon', 'clinic', 'ranking', 'rename', 'dialogue') and not self.profile.get('character'):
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
            item=CATALOG.get(action.split(':',1)[1])
            if item is None or progress.screen.value!=item.shop:return False
            return self._transaction(lambda p: purchase(p, action.split(':', 1)[1]))
        elif action.startswith('equip:'):
            id=action.split(':',1)[1];item=CATALOG.get(id)
            if item is None:return False
            if progress.screen in (Screen.INVENTORY,Screen.EQUIPMENT):
                if item.slot in SERVICE_SLOTS:return False
                return self._transaction(lambda p:equip_item(p,id))
            if progress.screen.value!=item.shop:return False
            return self._transaction(lambda p:equip_item(p,id) if item.slot in SERVICE_SLOTS else toggle_equip(p,id))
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
