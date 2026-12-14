"""영구 성장(로그라이트): 판이 끝나도 남는 것. pico2d와 무관한 순수 로직이다. (2026-11-19, docs/plan_v4.md 4절)

- 헤이즈 결정: 판이 끝날 때(죽든 이기든) 받는 영구 재화. 판 안의 헤이즈 조각과는 따로다.
  클리어한 방 META_PER_ROOM, 보스·관문 META_PER_END, 탈출 META_ESCAPE.
- 정비사: 결정으로 기본 스탯을 영구 강화한다 (최대 체력, 공격력, 시작 게이지, 대시 충전). 단계마다 값이 오른다.
- 보관인: 결정으로 보관 칸을 열면, 판이 끝날 때 들고 있던 것 하나를 맡겨 다음 판 시작 때 받는다
  (업그레이드는 1단계로만, 무기는 그대로). 한 번 받으면 사라진다.
- 무기 걸이(2026-11-23): 판을 시작할 두 번째 칸 무기를 고른다 (식칼·건틀릿·사슬 중 하나 또는 없음). 고른 것은 저장되어
  다음 판에도 그대로다. 맡겨 둔 무기가 있으면 그 판은 맡긴 무기가 이긴다.
저장은 사용자 홈 폴더의 ~/.haze_save.json (설정 파일과 같은 방식). 읽기·쓰기는 safe_io(임시 파일 후 바꿔 끼우기,
깨지면 .bak에서 되살리고 깨진 파일은 .broken으로 남김). 값의 종류가 이상하면 그 값만 기본값이다.
"""
import os

import config
import items
import safe_io

PATH = os.path.join(os.path.expanduser('~'), '.haze_save.json')

# key -> 이름, 설명, 최대 단계, 단계별 값(결정)
UPGRADES = {
    'hp':     dict(name='단련된 몸', desc=f'최대 체력 +{config.META_HP}', max=5, prices=(8, 12, 18, 26, 36)),
    'attack': dict(name='날 선 손', desc=f'공격력 +{int(config.META_ATTACK * 100)}%', max=5, prices=(10, 15, 22, 30, 40)),
    'gauge':  dict(name='헤이즈 적응', desc=f'시작 게이지 +{config.META_GAUGE}%', max=3, prices=(8, 14, 22)),
    'dash':   dict(name='발놀림', desc=f'대시 충전 시간 -{config.META_DASH:g}초', max=3, prices=(10, 16, 24)),
}
ORDER = ('hp', 'attack', 'gauge', 'dash')
START_WEAPONS = ('pistol', 'gauntlet', 'chain')
ALL_WEAPONS = ('pipe', 'pistol', 'gauntlet', 'chain')      # v8 두 칸 자유: 두 칸 모두 이 넷 중에서 (서로 달라야 한다)
RELIC = 'blades'                                 # W1 (2026-12-10) 원형의 검: N-00을 쓰러뜨리고 가져가면 걸이에 걸린다 (판 안 보상에는 없다)
KNOWN_WEAPONS = ALL_WEAPONS + (RELIC,)            # 저장에 적힐 수 있는 무기 (원형의 검은 가지고 있을 때만 칸에 둘 수 있다)
LEGACY_WEAPONS = {'knife': 'pistol'}             # v7 (2026-11-24): 식칼이 쌍권총으로 바뀌었다 (예전 저장을 그대로 읽는다)


def migrate_weapon(weapon_id):
    return LEGACY_WEAPONS.get(weapon_id, weapon_id)   # 무기 걸이에서 고를 수 있는 두 번째 칸 무기 (철파이프는 늘 첫 칸)

state = {}


def _default():
    return {'crystals': 0, 'levels': {k: 0 for k in UPGRADES}, 'keeper': False, 'keepsake': None, 'start_weapon': None,
            'start_first': 'pipe',
            'runs': 0, 'escapes': 0, 'best': '', 'hints': [], 'last': None, 'beaten': [],
            'blades': False, 'blades_out': False,     # W1: 원형의 검을 가졌는가 / 그 검을 들고 나간 판이 아직 끝나지 않았는가
            'drill': None}                            # T4 조작 익히기: None(권한 적 없음) / 'offered'(물었다·건너뛰었다) / 'done'(마쳤다)


def reset():
    """기본 상태로 (테스트·새 저장)."""
    state.clear()
    state.update(_default())


def _int(value, default=0):
    """정수로 읽는다. 이상한 값(글자, None, 목록)은 기본값."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def load():
    reset()
    data = safe_io.read_json(PATH)
    if not isinstance(data, dict):
        return
    state['crystals'] = max(0, _int(data.get('crystals', 0)))
    levels = data.get('levels', {})
    if not isinstance(levels, dict):
        levels = {}
    for k, info in UPGRADES.items():
        state['levels'][k] = max(0, min(info['max'], _int(levels.get(k, 0))))
    state['keeper'] = bool(data.get('keeper', False))
    keep = data.get('keepsake')
    state['keepsake'] = keep if isinstance(keep, str) and keep in items.ITEMS and keep != 'w_' + RELIC else None
    state['blades'] = data.get('blades') is True                      # W1: 옛 저장에는 없다 (없거나 이상한 값이면 갖지 않은 것)
    state['blades_out'] = data.get('blades_out') is True
    usable = ALL_WEAPONS + ((RELIC,) if state['blades'] else ())   # T4: 디버그 모드로 빌린 검은 저장된 칸으로 읽지 않는다
    first = migrate_weapon(data.get('start_first'))                 # v8 두 칸 자유: 첫 칸도 고른다 (기본 철파이프)
    state['start_first'] = first if isinstance(first, str) and first in usable else 'pipe'
    start = migrate_weapon(data.get('start_weapon'))
    state['start_weapon'] = start if isinstance(start, str) and start in usable and start != state['start_first'] else None
    state['runs'] = max(0, _int(data.get('runs', 0)))
    state['escapes'] = max(0, _int(data.get('escapes', 0)))
    state['best'] = str(data.get('best', '') or '')
    hints = data.get('hints', [])
    state['hints'] = [str(h) for h in hints] if isinstance(hints, list) else []   # 이미 본 처음 안내
    beaten = data.get('beaten', [])
    state['beaten'] = _bosses(beaten)                                # 한 번이라도 쓰러뜨린 보스 (v8 NPC 대사)
    state['last'] = _read_last(data.get('last'))
    drill = data.get('drill')
    state['drill'] = drill if drill in ('offered', 'done') else None       # T4: 옛 저장에는 없다
    if state['blades_out']:                       # W1: 들고 나간 판이 끝나지 않은 채 게임이 꺼졌다 = 포기한 판 (잃는다)
        settle_abandoned()


def save():
    return safe_io.write_json(PATH, state)


def ensure_loaded():
    if not state:
        load()


# ----- 직전 판 기록 (v8 6일 차 NPC 대사, src/talk.py가 읽는다) -----
BOSSES = ('gate', 'crasher', 'ark', 'origin')                    # 구역 순서대로 쓰러뜨리는 것 (관문은 구역 1 끝의 정예 전투)
OLD_BOSSES = {'heart': 'origin'}     # O3 2026-12-09: 옛 최종 보스(헤이즈 심장) 기록은 새 최종 보스(N-00 원형) 기록으로 읽는다


def _bosses(value):
    """저장된 보스 목록 -> BOSSES 순서의 목록 (옛 이름은 새 이름으로, 모르는 것·목록이 아닌 것은 버린다)."""
    if not isinstance(value, list):
        return []
    got = {OLD_BOSSES.get(b, b) for b in value if isinstance(b, str)}
    return [b for b in BOSSES if b in got]
ZONE_ORDER = ('stage1', 'stage2', 'stage3')
PASSED = {'stage1': (), 'stage2': ('gate',), 'stage3': ('gate', 'crasher')}   # 그 구역에 있었다 = 앞 구역 끝을 넘었다


def _read_last(data):
    """저장된 직전 판 기록을 읽는다. 사전이 아니면 None, 값의 종류가 이상하면 그 값만 기본값."""
    if not isinstance(data, dict):
        return None
    zone = data.get('zone')
    weapon = migrate_weapon(data.get('weapon'))
    weapons = data.get('weapons')
    first = data.get('first')
    return {'escaped': bool(data.get('escaped', False)),
            'zone': zone if isinstance(zone, str) and zone in ZONE_ORDER else '',
            'cause': str(data.get('cause', '') or ''),
            'weapon': weapon if isinstance(weapon, str) and weapon in KNOWN_WEAPONS else None,
            'weapons': [w for w in (migrate_weapon(w) for w in weapons) if w in KNOWN_WEAPONS] if isinstance(weapons, list) else [],
            'first': _bosses(first),
            'rooms': max(0, _int(data.get('rooms', 0))), 'kills': max(0, _int(data.get('kills', 0))),
            'streak': max(0, _int(data.get('streak', 0))), 'escapes': max(0, _int(data.get('escapes', 0)))}


def beaten_in_run(zone, escaped, ark_down=False):
    """이 판에 쓰러뜨린 보스: 도달한 구역 앞의 것들 + 탑에서 아크를 눕혔으면 아크, 탈출했으면 전부."""
    if escaped:
        return list(BOSSES)
    out = list(PASSED.get(zone, ()))
    if zone == 'stage3' and ark_down:
        out.append('ark')
    return out


def record_run(player, escaped, zone, ark_down=False):
    """판이 끝날 때 직전 판 기록을 남긴다 (저장은 finish_run이 한다). 처음 쓰러뜨린 보스는 first에."""
    beaten = beaten_in_run(zone, escaped, ark_down)
    first = [b for b in beaten if b not in state['beaten']]
    state['beaten'] = [b for b in BOSSES if b in state['beaten'] or b in beaten]
    prev = state.get('last')
    if escaped:
        streak = 0
    elif isinstance(prev, dict) and not prev.get('escaped') and prev.get('zone') == zone:
        streak = prev.get('streak', 0) + 1
    else:
        streak = 1
    known = KNOWN_WEAPONS if state.get('blades') or state.get('blades_out') else ALL_WEAPONS   # W3: 연습장에서 빌린 검은 적지 않는다
    held = getattr(getattr(player, 'weapon', None), 'weapon_id', None)
    state['last'] = {'escaped': bool(escaped), 'zone': zone if zone in ZONE_ORDER else '',
                     'cause': '' if escaped else str(getattr(player, 'death_cause', '') or ''),
                     'weapon': held if held in known else None,
                     'weapons': [w.weapon_id for w in getattr(player, 'weapons', []) if w is not None and w.weapon_id in known],
                     'first': first, 'rooms': int(getattr(player, 'run_rooms', 0)), 'kills': int(getattr(player, 'run_kills', 0)),
                     'streak': streak, 'escapes': state['escapes']}
    return state['last']


# ----- 재화 -----
def run_reward(rooms, ends, escaped):
    return rooms * config.META_PER_ROOM + ends * config.META_PER_END + (config.META_ESCAPE if escaped else 0)


def finish_run(player, escaped, zone=None, ark_down=False):
    """판이 끝났다: 결정을 주고 직전 판 기록을 남겨 저장한다. 같은 판에서 두 번 불러도 한 번만 준다. 받은 결정 수를 돌려준다.
    zone: 끝난 구역 이름(stage1~3), ark_down: 탑에서 아크를 쓰러뜨린 뒤였나 (NPC 대사가 쓴다)."""
    ensure_loaded()
    if getattr(player, 'run_rewarded', False):
        return 0
    player.run_rewarded = True
    got = run_reward(player.run_rooms, player.run_ends, escaped) + getattr(player, 'bonus_crystals', 0)
    state['crystals'] += got
    state['runs'] += 1
    if escaped:
        state['escapes'] += 1
    record_run(player, escaped, zone or ('stage3' if escaped else ''), ark_down)
    if state.get('blades_out'):                   # W1: 원형의 검을 들고 나간 판이 끝났다 (탈출이면 그대로, 사망이면 잃는다)
        state['blades_out'] = False
        if not escaped:
            _lose_relic()
            globals()['lost_in_run'] = True
    save()
    return got


# ----- 정비사 -----
def level(key):
    ensure_loaded()
    return state['levels'][key]


def price(key):
    lv = level(key)
    info = UPGRADES[key]
    return info['prices'][lv] if lv < info['max'] else None


def can_buy(key):
    p = price(key)
    return p is not None and state['crystals'] >= p


def buy(key):
    if not can_buy(key):
        return False
    state['crystals'] -= price(key)
    state['levels'][key] += 1
    save()
    return True


# ----- 보관인 -----
def keeper_open():
    ensure_loaded()
    return state['keeper']


def unlock_keeper():
    ensure_loaded()
    if state['keeper'] or state['crystals'] < config.META_KEEPER_PRICE:
        return False
    state['crystals'] -= config.META_KEEPER_PRICE
    state['keeper'] = True
    save()
    return True


def keepsake_options(player):
    """맡길 수 있는 것: 들고 있던 업그레이드·아이템(겹치지 않게) + 두 번째 칸 무기."""
    out = []
    for item_id in player.items:
        if item_id not in out:
            out.append(item_id)
    second = player.weapons[1]
    if second is not None and second.weapon_id != RELIC:      # W1: 원형의 검은 맡길 수 없다 (이미 영구로 가진 것)
        out.append('w_' + second.weapon_id)
    return out


def set_keepsake(item_id):
    if not keeper_open() or (item_id is not None and item_id not in items.ITEMS):
        return False
    state['keepsake'] = item_id
    save()
    return True


# ----- 무기 걸이 -----
def set_start_weapon(weapon_id):
    """판을 시작할 둘째 칸 무기 (None = 비움). 첫 칸과 같은 무기는 안 된다. 저장한다."""
    ensure_loaded()
    if weapon_id is not None and (weapon_id not in weapons_available() or weapon_id == state['start_first']):
        return False
    state['start_weapon'] = weapon_id
    save()
    return True


def set_start_first(weapon_id):
    """판을 시작할 첫 칸 무기 (v8 두 칸 자유). 둘째 칸의 무기를 고르면 둘이 자리를 바꾼다. 저장한다."""
    ensure_loaded()
    if weapon_id not in weapons_available():
        return False
    if weapon_id == state['start_weapon']:
        state['start_weapon'] = state['start_first']
    state['start_first'] = weapon_id
    save()
    return True


def equip_loadout(player):
    """플레이어의 두 칸을 지금 저장된 시작 무기로 (은신처 무기 걸이에서 고른 즉시)."""
    player.set_loadout(state['start_first'], state['start_weapon'])


def equip_start_weapon(player, weapon_id=None):
    """예전 이름 (무기 걸이): 저장된 두 칸을 그대로 입힌다."""
    equip_loadout(player)


# ----- 새 판에 적용 -----
def apply_to_player(player):
    """새 판을 시작하는 플레이어에게 영구 강화와 맡긴 물건을 준다."""
    ensure_loaded()
    apply_levels(player, state['levels'])
    if (state['start_first'], state['start_weapon']) != ('pipe', None):
        player.set_loadout(state['start_first'], state['start_weapon'])   # 무기 걸이에서 고른 두 칸 (맡겨 둔 무기가 있으면 아래에서 바뀐다)
    keep = state['keepsake']
    if keep and 'weapon' in items.ITEMS[keep]:
        player.give_weapon(items.ITEMS[keep]['weapon'], slot=1)           # 맡겨 둔 무기는 둘째 칸에 (시작 무기를 이긴다)
    elif keep:
        items.apply(player, keep)                  # 업그레이드는 1단계(한 번 적용)
    if keep:
        state['keepsake'] = None                   # 한 번 받으면 사라진다
        save()
    return keep


def apply_levels(player, lv):
    """정비사 강화 단계(lv: key -> 단계)를 플레이어 능력치에 적용한다. 저장과 무관 (balance-sim도 쓴다)."""
    player.max_hp += lv['hp'] * config.META_HP
    player.hp = player.max_hp
    player.attack_bonus += lv['attack'] * config.META_ATTACK
    g = player.gauge
    g.value = float(config.GAUGE_START + lv['gauge'] * config.META_GAUGE)
    g.zone = g._zone_of(g.value)
    player.dash_recharge = config.DASH_RECHARGE - lv['dash'] * config.META_DASH


# ----- W1 (2026-12-10) 원형의 검: 최종 보스 N-00의 검을 들고 가기 (사용자 "최종보스 죽이면 해당 무기 들고 갈 수 있다. 대신에 죽거나 하면 잃음") -----
# 판이 시작될 때(출발 문을 지나는 순간) 들고 있으면 blades_out을 적어 저장한다. 판이 끝날 때(finish_run) 탈출이면 지우고 사망이면 잃는다.
# 끝나지 않은 채 새 판이 열리거나(판 포기 -> play_mode.enter) 게임이 다시 켜지면(load) 포기한 판으로 보고 잃는다.
lost_in_run = False      # 이번 판이 끝나며 잃었다 (사망 결과 화면이 읽는다, ending_mode)
lost_notice = False      # 포기한 판에서 잃었다 (은신처에서 한 번 알린다, play_mode.enter)


def owns_relic():
    ensure_loaded()
    return bool(state.get('blades'))


def weapons_available():
    """무기 걸이에서 고를 수 있는 무기: 기본 넷 + 가지고 있거나 디버그 모드로 빌려 쓰면 원형의 검."""
    return ALL_WEAPONS + ((RELIC,) if state.get('blades') or relic_lent() else ())


# ----- T4 (2026-12-14) 디버그 모드로 원형의 검 빌려 쓰기 (사용자 "설정창에서 바로 디버그 모드 통해서 보스 무기 사용이 가능하도록") -----
# 연습장의 빌린 검(W3)과 같다: 가진 적이 없으니 저장에 '가짐'·'들고 나감'을 적지 않고(begin_run), 직전 판 기록에도 남지 않고(record_run),
# 죽거나 포기해도 잃지 않는다. 무기 걸이에서 골라도 시작 무기 칸(start_first·start_weapon)은 바뀌지 않는다.
def relic_lent():
    """원형의 검을 빌려 쓰는 중인가: 설정의 디버그 모드가 켜졌고 실제로는 가지지 않았다."""
    import options
    return bool(options.test_mode) and not state.get('blades')


def lend_relic(player, slot):
    """원형의 검을 slot(0·1) 칸에 들려 준다 (저장하지 않는다). 다른 칸에 이미 있으면 두 칸을 맞바꾼다.
    첫 칸이 비면 안 되므로, 빈 둘째 칸으로 옮길 때는 첫 칸에 저장된 첫 칸 무기를 둔다. 든 칸 번호를 돌려준다."""
    from weapon import WEAPONS
    slot = 1 if slot else 0
    ws = player.weapons
    if hasattr(player.weapon, 'on_put_away'):
        player.weapon.on_put_away()                # 들고 있던 무기의 충전·돌진을 끊는다
    where = next((i for i, w in enumerate(ws) if w is not None and w.weapon_id == RELIC), None)
    if where is not None and where != slot:
        if ws[slot] is None:                       # 첫 칸의 검을 빈 둘째 칸으로: 첫 칸에는 저장된 첫 칸 무기(없으면 철파이프)
            first = state.get('start_first', 'pipe')
            ws[slot], ws[where] = ws[where], WEAPONS[first if first != RELIC else 'pipe'](player)
        else:
            ws[0], ws[1] = ws[1], ws[0]
    elif where is None:
        if slot == 1 and ws[0] is None:
            slot = 0
        ws[slot] = WEAPONS[RELIC](player)
    player.slot, player.weapon = slot, ws[slot]
    player.dash_strike_queued = False
    return slot


def take_relic():
    """N-00이 남긴 검을 가져간다. 이미 가졌으면 False."""
    ensure_loaded()
    if state['blades']:
        return False
    state['blades'] = True
    save()
    return True


def begin_run(player):
    """판이 시작된다 (은신처 출발 문, 테스트 모드 바로가기): 원형의 검을 들고 있으면 '들고 나감'을 적어 둔다."""
    ensure_loaded()
    held = any(w is not None and w.weapon_id == RELIC for w in getattr(player, 'weapons', ()))
    if held and not state['blades']:              # W3: 연습장에서 빌린 검 (가진 적이 없으니 적지도 잃지도 않는다)
        return False
    if held and not state['blades_out']:
        state['blades_out'] = True
        save()
    return held


def _lose_relic():
    state['blades'] = False
    if state['start_first'] == RELIC:              # 첫 칸은 철파이프로 (둘째 칸이 철파이프였으면 둘째 칸을 비운다)
        state['start_first'] = 'pipe'
        if state['start_weapon'] == 'pipe':
            state['start_weapon'] = None
    if state['start_weapon'] == RELIC:
        state['start_weapon'] = None


def settle_abandoned():
    """들고 나간 판이 끝나지 않았다(포기·게임 끔): 잃는다. 잃었으면 True (lost_notice를 켠다)."""
    global lost_notice
    if not state.get('blades_out'):
        return False
    state['blades_out'] = False
    _lose_relic()
    lost_notice = True
    save()
    return True
