"""X1 철파이프 다시 (2026-11-29 사용자 두 번째 지적). 창 없이: python tests/test_pipe_x1.py

사용자의 말:
- "대시 3타시 파랑색 줄 가는 선 여러개 나오는 거 삭제하라고 햇는데 그대로 존재함."
- "파이프 궁극기 사용시 범위 내 적으로 순간이동하면서 공격할 때 원래 있던 위치로부터 적들 위치로 이동할 때 경로를
   파랑색 빛으로 다 연결해서 더 화려하게 하라고 했는데 적용 안됨."
대시 3타(표식 처형): 블러는 두고, 화면을 가르는 가로 빛줄기·블러의 가로 속도선·대시 궤적(DashStreak)과 주인공 잔상을 없앤다.
궁극기: 처음 자리 -> 순간이동한 모든 자리 -> 처음 자리를 파란 빛줄기로 잇고, 마무리에 전체가 한꺼번에 강하게 빛난다.
바뀌는 것은 철파이프뿐이다.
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
import test_combat as tc  # noqa: E402
import test_pipe_wd as wd  # noqa: E402
import test_ultimate as tu  # noqa: E402

SPEED_LINES = ('DashStreak', 'PathSlash', 'ScreenLine')


def _named(o, name):
    """이름이 같은 객체. 'DashExecution'은 무기마다 다른 처형(Y3 PipeExecution 등, 하위 클래스)도 포함한다."""
    return type(o).__name__ == name or (name == 'DashExecution' and isinstance(o, weapon_mod.DashExecution))


def _alive(name):
    return [o for layer in game_world.world for o in layer if _named(o, name)]


# ----- 1. 대시 3타(표식 처형) -----
def _execution(wid):
    """세 번째 대시 공격으로 처형이 나가게 하고, 처형이 시작된 뒤 매 프레임 살아 있는 이펙트를 모은다."""
    room, p = tc.make_world(player_x=200.0)
    if wid != 'pipe':
        p.give_weapon(wid)
    tc.set_gauge(p, 50)
    e = tc.freeze(tc.add_enemy('slum', p.x + {'pipe': 120, 'chain': 280, 'pistol': 280}[wid], room, p))
    e.hp = e.max_hp = 10 ** 5
    wd._dash_attack(p, 1)
    wd._dash_attack(p, -1)
    during = wd.Watch()
    ghosts = []

    def each():
        if _alive('DashExecution') or during.of('DashExecution'):
            during()
            ghosts.append(len(p.afterimages))
    wd._dash_attack(p, 1, frames=120, each=each)
    return p, during, ghosts


def test_pipe_execution_has_no_horizontal_lines():
    """H1 (11/29 사용자 "내가 삭제하라는 건 긴 파랑 줄이 아니라 ... 흰색 줄 여러개랑 주인공 잔상들임"): 화면을 가르는 긴 가로 빛줄기와
    대시 궤적은 되돌렸다(tests/test_h1_dash3.py). 여기서는 블러의 짧은 흰 속도선과 잔상이 없는 것만 본다."""
    p, w, ghosts = _execution('pipe')
    cuts = w.of('DashExecution')
    assert cuts, '처형이 나가지 않았다'
    assert all(not c.speed_lines for c in cuts), '블러의 흰 가로 속도선을 그리면 안 된다'
    blurs = w.of('BlurSmear')
    assert blurs, '블러는 남는다'
    for b in blurs:
        assert b.lines == [] and b.vlines == [], '블러의 가로 속도선(가는 선 여러 개)은 없다'
        assert b.player is None
    assert any(b.victims for b in blurs), '맞은 적의 번짐은 남는다'
    assert ghosts and max(ghosts) == 0, '주인공 잔상도 없다'


def test_other_weapon_execution_keeps_its_lines():
    p, w, ghosts = _execution('pistol')                                   # Y2: 사슬은 자기 처형(ChainExecution)이라 쌍권총으로 본다
    assert all(c.lines for c in w.of('DashExecution'))
    assert any(b.lines for b in w.of('BlurSmear'))


# ----- 2. 궁극기: 처음 자리부터 모든 순간이동 자리를 파란 빛으로 잇는다 -----
def _pipe_ult(gaps=(220, -380, 460)):
    # K4 (12/10): 이 빛 경로는 예전 마무리('cut')에만 남는다. 내려찍기('slam')에는 없다 (tests/test_k4_ults.py)
    old = config.PIPE_ULT_FINALE
    config.PIPE_ULT_FINALE = 'cut'
    try:
        return _pipe_ult_cut(gaps)
    finally:
        config.PIPE_ULT_FINALE = old


def _pipe_ult_cut(gaps):
    room, p, foes, u = tu.cast('pipe', list(gaps))
    start = p.center
    blinks = []
    orig = u._blink

    def blink():
        orig()
        blinks.append(p.center)
    u._blink = blink
    w = wd.Watch()
    w()
    ghosts = []
    tu.run_out_ultimate(each=lambda: (w(), ghosts.append(len(p.afterimages))))
    home = p.center
    for _ in range(120):
        effects.hit_stop_left = 0.0
        tc.step(1)
        w()
    return p, foes, u, w, ghosts, start, blinks, home


def test_pipe_ult_light_path_joins_start_and_every_blink():
    p, foes, u, w, ghosts, start, blinks, home = _pipe_ult()
    paths = w.of('PipeUltPath')
    assert len(paths) == 1
    pts = [xy for xy, _ in paths[0].points]
    assert len(blinks) == config.ULT_HITS
    assert pts == [start] + blinks + [home], (pts, start, blinks, home)   # 처음 자리 -> 순간이동 자리마다 -> 처음 자리
    assert abs(home[0] - start[0]) < 6 and abs(home[1] - start[1]) < 6


def test_pipe_ult_path_is_a_bright_beam_that_surges_at_the_end():
    p, foes, u, w, ghosts, start, blinks, home = _pipe_ult()
    path = w.of('PipeUltPath')[0]
    assert path.surge_at is not None, '마무리에 경로 전체가 한꺼번에 빛나야 한다'
    assert path.done_at is not None and path not in game_world.world[game_world.LAYER_EFFECT]
    assert path.width_at(0.0, False) >= 10, '갓 그은 구간은 굵은 빛줄기다 (W-D의 가는 점선보다 굵게)'
    assert path.width_at(0.3, False) >= 4, '지나간 길도 빛으로 남는다'
    assert path.width_at(0.0, True) > path.width_at(0.0, False), '마무리 번쩍임이 가장 굵다'


def test_pipe_ult_blinks_zigzag_through_the_air():
    p, foes, u, w, ghosts, start, blinks, home = _pipe_ult()
    floor = start[1]
    assert any(y - floor > 80 for _, y in blinks), '같은 바닥의 적이라도 경로가 한 줄로 겹치지 않게 공중으로도 꺾인다'
    assert any(abs(y - floor) < 20 for _, y in blinks)


def test_pipe_ult_has_no_ghosts_or_speed_lines():
    p, foes, u, w, ghosts, start, blinks, home = _pipe_ult()
    assert max(ghosts) == 0
    for name in SPEED_LINES:
        assert w.of(name) == [], name
    blurs = w.of('BlurSmear')
    assert blurs and all(b.lines == [] and b.vlines == [] and b.player is None for b in blurs)
    # K1 (11/29 사용자 "철파이프 궁극기 마무리 대시 3타처럼"): 긴 가로 빛줄기(band)는 되돌리고 흰 속도선만 없다 (tests/test_pipe_k1.py)
    assert all(not c.speed_lines for c in w.of('FinisherCut'))


def test_pipe_ult_damage_total_is_unchanged():
    p, foes, u, w, ghosts, start, blinks, home = _pipe_ult()
    want = tu.budget(p)
    for e in foes:
        dealt = e.max_hp - e.hp
        assert abs(dealt - want) < 1e-6 * max(1.0, want), (dealt, want)


def test_other_ultimates_keep_their_lines():
    room, p, foes, u = tu.cast('gauntlet', [300])
    assert any(b.lines for b in _alive('BlurSmear'))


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
