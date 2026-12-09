"""W-D 철파이프 연출 정리 + 대시 슬롯 UI 크기 (2026-11-29 사용자 요청). 창 없이: python tests/test_pipe_wd.py

사용자의 말:
- "대시 공격 3타시 블러효과와 함께 주인공 잔상이 나오는데 잔상을 없애서 깔끔하게 보여주자"
- "강화 공격 2타로 공격시 블러 효과 나오도록 수정한다.(점프공격, 기본공격, 대시공격에도 적용)"
- "궁극기 사용시 공격 이동 경로를 파랑색 선으로 쭉 연결해주고, 잔상효과랑 파랑색 -(짝대기?) 속도감을 표현한 얇은 선? 그것을 삭제한다."
- "대시 슬롯 UI 크기가 너무 작음 수정 바람."
바뀌는 것은 철파이프뿐이다: 다른 무기의 처형·궁극기는 그대로 주인공 잔상이 있다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import weapon as weapon_mod  # noqa: E402
import game_world  # noqa: E402
import options  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402


def _named(o, name):
    """이름이 같은 객체. 'DashExecution'은 무기마다 다른 처형(Y3 PipeExecution 등, 하위 클래스)도 포함한다."""
    return type(o).__name__ == name or (name == 'DashExecution' and isinstance(o, weapon_mod.DashExecution))


def _effects(name):
    return [o for layer in game_world.world for o in layer if _named(o, name)]


class Watch:
    """매 프레임 새로 생긴 이펙트를 모은다 (금방 사라지는 것도 놓치지 않게)."""

    def __init__(self):
        self.seen = {}

    def __call__(self):
        for layer in game_world.world:
            for o in layer:
                self.seen.setdefault(id(o), o)

    def of(self, name):
        return [o for o in self.seen.values() if _named(o, name)]


def run(n, watch=None, each=None):
    for _ in range(n):
        effects.hit_stop_left = 0.0
        tc.run_frames(1)
        if watch:
            watch()
        if each:
            each()


# ----- 1. 대시 공격 3타(표식 처형): 블러는 남기고 주인공 잔상만 없앤다 -----
def _dash_attack(p, toward, frames=40, watch=None, each=None):
    p.mouse_x = p.x + 600 * toward
    p.dash_slots = max(p.dash_slots, 1)
    p.weapon.cooldown = 0.0
    p.request_dash()
    run(1, watch, each)
    p.attack_held = True
    assert p.request_attack()
    p.attack_held = False
    run(frames, watch, each)


def _execute(wid):
    room, p = tc.make_world(player_x=200.0)
    if wid != 'pipe':
        p.give_weapon(wid)
    tc.set_gauge(p, 50)
    e = tc.freeze(tc.add_enemy('slum', p.x + {'pipe': 120, 'chain': 280, 'pistol': 280}[wid], room, p))
    e.hp = e.max_hp = 10 ** 5
    _dash_attack(p, 1)
    _dash_attack(p, -1)
    w = Watch()
    ghosts = []

    def check():
        if _effects('DashExecution'):
            ghosts.append(len(p.afterimages))
    _dash_attack(p, 1, frames=90, watch=w, each=check)
    return p, w, ghosts


def test_pipe_execution_keeps_blur_but_no_player_afterimage():
    p, w, ghosts = _execute('pipe')
    assert w.of('DashExecution'), '처형이 나가지 않았다'
    blurs = w.of('BlurSmear')
    assert blurs, '블러는 남는다'
    assert all(b.player is None for b in blurs), '블러가 주인공 잔상을 번지게 하면 안 된다'
    assert any(b.victims for b in blurs), '맞은 적은 그대로 번진다'
    assert ghosts and max(ghosts) == 0, ghosts                               # 처형 동안 대시 잔상(청록 실루엣)도 없다


def test_other_weapons_execution_is_unchanged():
    p, w, ghosts = _execute('pistol')                                     # Y2: 사슬은 자기 처형(ChainExecution)이라 쌍권총으로 본다
    assert w.of('DashExecution')
    assert any(b.player is p for b in w.of('BlurSmear'))                    # 철파이프만 바뀐다


# ----- 2. E 강화 2단계 철파이프 공격이 맞으면 블러 (평타·점프·대시). 헛스윙은 없다 -----
def _stacked(level, dx, gauge=90):
    room, p = tc.make_world(player_x=400.0)
    tc.set_gauge(p, gauge)
    e = None
    if dx is not None:
        e = tc.freeze(tc.add_enemy('slum', p.x + dx, room, p))
        e.hp = e.max_hp = 10 ** 5
    for _ in range(level):
        assert p.request_enhance()
    return room, p, e


def _blurs_after(p, attack, frames=60):
    w = Watch()
    w()
    before = set(id(o) for o in w.of('BlurSmear'))
    attack(p)
    run(frames, w)
    return [b for b in w.of('BlurSmear') if id(b) not in before]


def _basic(p):
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    assert p.request_attack()


def _jump_then(kind):
    def go(p):
        p.request_jump()
        run(12 if kind == 'spin' else 20)
        if kind == 'spin':
            p.mouse_x, p.mouse_y = p.x + 300, p.center[1] + 30
        else:
            p.mouse_x, p.mouse_y = p.x + 5, p.center[1] - 400
        p.weapon.cooldown = 0.0
        assert p.request_attack()
        assert p.weapon.last_kind == kind, p.weapon.last_kind
    return go


def _dash(p):
    p.mouse_x, p.mouse_y = p.x + 600, p.center[1]
    p.request_dash()
    run(1)
    assert p.request_attack()


CASES = (('basic', _basic, 100), ('spin', _jump_then('spin'), 80), ('plunge', _jump_then('plunge'), 20), ('dash', _dash, 200))


def test_stage2_pipe_hit_makes_one_blur_without_player_ghosts():
    for name, attack, dx in CASES:
        room, p, e = _stacked(2, dx)
        blurs = _blurs_after(p, attack)
        assert e.hp < e.max_hp, f'{name}: 맞지 않았다'
        assert len(blurs) == 1, (name, len(blurs))                          # 한 공격에 한 번 (2단계 평타는 두 타지만 블러는 한 번)
        assert blurs[0].player is None, name                                # 주인공 잔상은 넣지 않는다 (자주 나는 공격, 깔끔하게)
        assert blurs[0].life <= 0.3, name                                   # 큰 마무리 블러보다 짧다


def test_stage2_whiff_makes_no_blur():
    for name, attack, _dx in CASES:
        room, p, _e = _stacked(2, None)
        assert _blurs_after(p, attack) == [], name


def test_stage1_and_plain_hits_make_no_blur():
    for name, attack, dx in CASES:
        room, p, e = _stacked(1, dx, gauge=65)
        assert _blurs_after(p, attack) == [], ('1단계', name)
        room, p, e = _stacked(0, dx, gauge=50)
        assert _blurs_after(p, attack) == [], ('보통', name)


def test_stage2_blur_is_off_with_reduce_flash():
    old = options.reduce_flash
    options.reduce_flash = True
    try:
        name, attack, dx = CASES[0]
        room, p, e = _stacked(2, dx)
        assert _blurs_after(p, attack) == [] and e.hp < e.max_hp
    finally:
        options.reduce_flash = old


def test_stage2_blur_only_for_pipe():
    room, p, e = _stacked(2, 280)
    p.give_weapon('chain')
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    blurs = _blurs_after(p, lambda q: q.request_attack())
    assert e.hp < e.max_hp and blurs == []


# ----- 3. 철파이프 궁극기: 경로를 파란 선 하나로 잇고, 잔상·속도선(DashStreak)은 없다 -----
def _pipe_ult(gaps=(220, -380, 900)):
    # K4 (12/10): 빛 경로·잔상 없음은 예전 마무리('cut')의 규칙이다. 내려찍기('slam')는 tests/test_k4_ults.py
    old = config.PIPE_ULT_FINALE
    config.PIPE_ULT_FINALE = 'cut'
    try:
        room, p, foes, u = tu.cast('pipe', list(gaps))
        w = Watch()
        ghosts = []
        w()
        tu.run_out_ultimate(each=lambda: (w(), ghosts.append(len(p.afterimages))))
        for _ in range(90):
            effects.hit_stop_left = 0.0
            tc.step(1)
            w()
    finally:
        config.PIPE_ULT_FINALE = old
    return p, foes, u, w, ghosts


def test_pipe_ult_has_no_afterimages_or_speed_streaks():
    p, foes, u, w, ghosts = _pipe_ult()
    assert max(ghosts) == 0, '순간이동 자리에 주인공 잔상이 남으면 안 된다'
    assert w.of('DashStreak') == [], '파란 짧은 속도선(DashStreak)은 철파이프 궁극기에서 뺀다'
    blurs = w.of('BlurSmear')
    assert blurs and all(b.player is None for b in blurs), '시전·마무리 블러도 주인공을 번지게 하지 않는다'


def test_pipe_ult_draws_one_path_line_through_every_blink():
    p, foes, u, w, ghosts = _pipe_ult()
    paths = w.of('PipeUltPath')
    assert len(paths) == 1, paths
    path = paths[0]
    assert len(path.points) == config.ULT_HITS + 2                           # 시전 자리 + 순간이동 다섯 + 제자리로
    assert path.color == tuple(config.PIPE_ULT_PATH_COLOR)
    (x0, y0), _ = path.points[0]
    (x1, y1), _ = path.points[-1]
    assert abs(x0 - x1) < 6 and abs(y0 - y1) < 6                             # 제자리로 돌아와 닫힌다
    assert path not in game_world.world[game_world.LAYER_TILES]              # 다 그리고 나면 사라진다


def test_pipe_ult_path_line_can_be_turned_off():
    old = config.PIPE_ULT_PATH
    config.PIPE_ULT_PATH = False
    try:
        p, foes, u, w, ghosts = _pipe_ult()
        assert w.of('PipeUltPath') == [] and w.of('DashStreak') == []
    finally:
        config.PIPE_ULT_PATH = old


def test_other_ultimates_keep_their_ghost_blur():
    room, p, foes, u = tu.cast('gauntlet', [300])
    assert any(b.player is p for b in _effects('BlurSmear'))


# ----- 4. 대시 슬롯 UI: 더 크게, 주변 HUD와 겹치지 않게 (mist 스킨) -----
def test_dash_slot_is_bigger_and_fits_the_hud_row():
    from PIL import Image
    import ui
    ui_dir = os.path.join(HERE, '..', 'assets', 'ui')
    on = Image.open(os.path.join(ui_dir, 'um_dash_on.png'))
    off = Image.open(os.path.join(ui_dir, 'um_dash_off.png'))
    assert on.size == off.size
    w, h = on.size
    assert w >= 40 and h >= 24, on.size                                      # 예전 28x18보다 확실히 크다 (넓이 약 2배)
    assert w % 2 == 0 and h % 2 == 0                                         # 도트 2px 격자
    step, bottom = ui.dash_slot_layout(mist=True)
    assert step >= w + 4                                                     # 칸끼리 붙지 않는다
    last_right = ui.HP_X + (config.DASH_SLOTS_MAX - 1) * step + w
    potion_left = ui.HP_X + ui.HP_W - config.POTION_MAX * 24
    assert last_right <= potion_left - 8, (last_right, potion_left)          # 다섯 칸이어도 물약과 겹치지 않는다
    assert bottom + h <= ui.HP_Y - 4 - 4                                     # 체력 막대 틀 아래
    assert bottom - 4 - 2 >= ui.ITEM_Y + 56 + 4                              # 충전 줄까지 아이템 줄 판 위
    assert ui.dash_slot_layout(mist=False) == (34, ui.DASH_Y)                # 옛 스킨은 그대로


if __name__ == '__main__':
    import inspect
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and inspect.isfunction(fn):
            try:
                fn()
                print('ok  ', name)
            except Exception as ex:  # noqa: BLE001
                fails += 1
                print('FAIL', name, repr(ex)[:300])
    sys.exit(1 if fails else 0)
