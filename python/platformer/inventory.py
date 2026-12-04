"""Cosmetic catalogue and validated transactions; no graphics dependencies."""
from dataclasses import dataclass
import json
from pathlib import Path
from .economy import debit


@dataclass(frozen=True)
class Item:
    id: str
    name: str
    slot: str
    price: int
    color: str
    shape: str
    model: str | None = None

    @property
    def shop(self):
        return 'salon' if self.slot == 'hair' else 'clinic' if self.slot == 'eyes' else 'shop'


ITEMS = (
    Item("hat_leaf", "새싹 모자", "hat", 100, "#6acc74", "leaf"),
    Item("hat_crown", "황금 왕관", "hat", 240, "#ffcc52", "crown"),
    Item("color_sky", "하늘색", "color", 80, "#79c9ed", "color"),
    Item("color_rose", "장미색", "color", 80, "#ee8cad", "color"),
    Item("color_mint", "민트색", "color", 80, "#7ed6b3", "color"),
    Item("back_wings", "숲의 날개", "back", 180, "#bedfa1", "wings"),
    Item("cape_mist", "안개빛 망토", "cape", 360, "#9db9da", "pending"),
    Item("hair_ribbon", "새벽 리본", "hair", 220, "#dba6c9", "pending"),
)
PACK=Path(__file__).resolve().parents[2]/'assets/models/character_items/reference_voxel_01/manifest.json'
if PACK.exists():
    wardrobe=json.loads(PACK.read_text(encoding='utf-8'))
    slots={'hats':'hat','hair':'hair','outfits':'outfit','eyes':'eyes'}
    prices={'hats':180,'hair':160,'outfits':260,'eyes':140}
    colors={'hats':'#c9b06b','hair':'#9b7655','outfits':'#85a998','eyes':'#9e87bf'}
    ITEMS+=tuple(Item('style_'+entry['id'],entry['label'],slots[entry['category']],
                      prices[entry['category']]+(i%4)*40,colors[entry['category']],entry['category'],
                      'character_items/reference_voxel_01/'+entry['model']) for i,entry in enumerate(wardrobe['items']))
CATALOG = {item.id: item for item in ITEMS}
SERVICE_SLOTS={'hair','eyes'}
SLOT_NAMES={'hat':'모자','outfit':'의상','back':'등 장식','cape':'망토','color':'색상','hair':'헤어','eyes':'눈'}


def inventory_items(profile):
    equipped=set(profile['equipped'].values())
    return [CATALOG[id] for id in profile['owned'] if id in CATALOG and id not in equipped
            and CATALOG[id].slot not in SERVICE_SLOTS]


def equipment_items(profile):
    return [CATALOG[id] for slot,id in profile['equipped'].items() if id in CATALOG and slot not in SERVICE_SLOTS]


def shop_items(shop):
    return sorted((item for item in ITEMS if item.shop==shop),key=lambda item:item.shape=='pending')


def equip_item(profile,item_id):
    if item_id not in CATALOG or item_id not in profile['owned']:
        return False,'먼저 구매해 주세요.'
    profile['equipped'][CATALOG[item_id].slot]=item_id
    return True,'적용했습니다.'


def unequip_item(profile,item_id):
    item=CATALOG.get(item_id)
    if item is None or item.slot in SERVICE_SLOTS:return False,'장비를 선택해 주세요.'
    if profile['equipped'].get(item.slot)!=item_id:return False,'장착 중인 아이템이 아닙니다.'
    profile['equipped'].pop(item.slot)
    return True,'장비를 해제했습니다. 인벤토리로 이동했습니다.'


def purchase(profile, item_id):
    item = CATALOG.get(item_id)
    if item is None:
        return False, "없는 아이템입니다."
    if item_id in profile["owned"]:
        return False, "이미 보유하고 있습니다."
    success, message = debit(profile, item.price)
    if not success:
        return False, message
    profile["owned"].append(item_id)
    return True, f"{item.name} 구매 완료!"


def toggle_equip(profile, item_id):
    if item_id not in CATALOG or item_id not in profile["owned"]:
        return False, "먼저 구매해 주세요."
    item = CATALOG[item_id]
    if profile["equipped"].get(item.slot) == item_id:
        profile["equipped"].pop(item.slot)
        return True, "장착을 해제했습니다."
    profile["equipped"][item.slot] = item_id
    return True, f"{item.name} 장착 완료!"
