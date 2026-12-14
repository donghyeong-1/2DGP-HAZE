"""연습장 (v7, 2026-11-24, docs/plan_v7.md 5-F). 은신처의 '연습장' 표지판에서 들어가 콤보·증강 조합을 시험한다.

- 방 하나(data/stages/practice.py). 들어가면 쓰러지지 않는 허수아비 둘이 선다 (맞아도 체력이 다시 차고 공격하지 않는다).
- 허수아비가 받은 피해로 최근 DPS_WINDOW초의 초당 피해를 잰다 (PracticeHud가 머리 위에 띄운다).
- 연습 메뉴(practice_mode, 연습장에서 F): 아래 함수들로 적 불러내기·증강 넣고 빼기·게이지·무기·정리.
pico2d와 무관한 로직 (그리기는 PracticeHud.draw만).
"""
import assets
import config
import game_world

DUMMY_KIND = 'guard'          # 허수아비 모습 (간수 그림, 움직이지 않는다)
DUMMY_COLS = (21, 27)         # 허수아비가 서는 열 (data/rooms/practice_room.txt, 40열)
DPS_WINDOW = 5.0              # 초당 피해를 재는 시간(초)
ENEMY_KINDS = ('slum', 'thrower', 'hound', 'guard', 'rat', 'shaman', 'drone', 'cart', 'eye', 'knight', 'wraith')
WEAPONS = ('pipe', 'pistol', 'gauntlet', 'chain', 'blades')   # W3 (12/11): 다섯 무기 모두. 원형의 검은 얻지 않았어도 받는다 (저장은 그대로)
_log = []                     # (시각, 피해)
hits = 0                      # T4: 허수아비가 맞은 횟수 (늘기만 한다. 조작 익히기 '세 번 치기'가 센다)
_time = 0.0



def menu_prompt():
    """연습장 아래 안내. 상호작용 키는 키 설정을 따른다 (U1, 전에는 'F' 고정)."""
    import keybinds
    return f"{keybinds.label('interact', first=True)} 연습 메뉴: 적 불러내기 · 증강 · 게이지 · 무기 · 은신처로"

def dummies():
    return [e for e in game_world.world[game_world.LAYER_ENEMY] if getattr(e, 'dummy', False)]


def record(damage):
    global hits
    hits += 1
    _log.append((_time, damage))


def tick(dt):
    global _time
    _time += dt
    while _log and _log[0][0] < _time - DPS_WINDOW:
        _log.pop(0)


def dps():
    """최근 DPS_WINDOW초 동안의 초당 피해 (첫 타부터 지난 시간으로 나눈다)."""
    if not _log:
        return 0.0
    span = max(1.0, _time - _log[0][0])
    return sum(d for _t, d in _log) / span


def spawn_dummies(stage):
    import enemy_kinds
    for col in DUMMY_COLS:
        e = enemy_kinds.make(DUMMY_KIND, col * config.TILE, config.TILE * 2, stage.room, stage.player)
        e.dummy = e.immortal = True
        e.stats = dict(e.stats, speed=0.0, sight=0)          # 움직이지도 공격하지도 않는다
        e.face_dir = -1
        e._do_chase = _dummy_stand(e)
        game_world.add_object(e, game_world.LAYER_ENEMY)


def _dummy_stand(e):
    """허수아비의 '쫓기': 서서 대기로 돌아간다. T4 (12/14): 파이프 3타 띄우기로 경직됐다 풀리면 쫓기가 되어
    바로 앞의 주인공을 쳤다(피해 22). sight 0만으로는 막히지 않았다."""
    def stand(_dt):
        e.vx = 0.0
        e.to_IDLE()
    return stand


def spawn_enemy(stage, kind):
    """진짜 적 하나 (공격한다). 주인공 앞쪽에."""
    import enemy_kinds
    p = stage.player
    x = min(stage.room.width - config.TILE * 2, p.x + 360)
    e = enemy_kinds.make(kind, x, config.TILE * 2, stage.room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    return e


def reset(stage):
    """불러낸 적·허수아비를 치우고 허수아비를 다시 세운다. 피해 기록도 비운다."""
    for e in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(e)
    _log.clear()
    spawn_dummies(stage)


def toggle_augment(player, mid):
    import mutations
    if mutations.has(player, mid):
        mutations.remove(player, mid)
    else:
        mutations.give(player, mid)


def clear_augments(player):
    import mutations
    for mid in list(mutations.owned(player)):
        mutations.remove(player, mid)


def set_gauge(player, value):
    g = player.gauge
    g.value = float(max(1, min(g.cap - 1, value)))
    g.zone = g._zone_of(g.value)


def set_weapon(player, weapon_id):
    player.give_weapon(weapon_id)


class PracticeHud:
    """연습장 위쪽 안내와 허수아비 머리 위 초당 피해. UI 레이어(화면 좌표)."""

    def __init__(self, stage):
        self.stage = stage

    def update(self, dt):
        tick(dt)

    def draw(self):
        if getattr(self.stage, 'name', '') != 'practice':
            return
        import game_world
        if game_world.quiet:                       # R1: 연습 메뉴 뒤에 깔린 멈춘 연습장에서는 '초당 피해'·안내 줄을 빼고
            return
        import drill
        if drill.current is not None:              # T4: 조작 익히기 중에는 그쪽 안내만
            return
        import hud_kit as kit
        kit.text(config.SCREEN_W // 2, config.SCREEN_H - 150, f'초당 피해 {dps():.0f}   (최근 {DPS_WINDOW:.0f}초)',
                 (255, 230, 150), center=True)
        kit.text(config.SCREEN_W // 2, config.SCREEN_H - 190, menu_prompt(),
                 (170, 190, 220), small=True, center=True)
        assets.draw_offset = (0, 0)
