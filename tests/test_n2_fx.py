"""N2 (2026-12-11) N-00 원형의 검 세 번째 손질: 연출만 늘었고 규칙은 그대로인지 본다.

지휘 쪽 요구: "판정·피해·예고 시간·패턴 고르는 규칙은 그대로", 궁극기 눈 띠는 지금의 멈춤(0.45·0.36초) 안에서만.
- 연출을 켜든 끄든(origin.BLADE_FX) 같은 싸움이 같은 패턴 순서·같은 피해로 흘러간다 (연출 난수는 n2_fx.RNG만 쓴다).
- 눈 띠는 멈춤을 늘리지 않고, 멈춤이 끝나면 사라진다.
- 방에 남는 자국은 상한이 있다(오래 싸워도 그리는 양이 늘지 않는다).
- 3페이즈에는 방 반응(재·배경 쪽 빛)이 하나만 깔린다.
- (N2-fix) 보스의 큰 공격은 화면 가장자리를 붉히지 않는다: 붉은 가장자리는 주인공의 체력 낮음·기절 신호다.
  큰 공격의 빛은 내려친 자리에서 번지고 짧다.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
from test_o3_origin import make, run  # noqa: E402

O = config.ORIGIN
DT = 1 / 60


PATTERNS = ('thrust', 'rain', 'fan', 'prison', 'volley', 'pillar', 'chunk', 'greatblade', 'meteor', 'burst', 'qi')


def _fight(fx_on, phase):
    """연출을 켜거나 끄고 같은 싸움을 흘린다: 패턴 열한 개를 차례로 (저절로 고르는 것도 한 번), 잃은 HP·보스 rng·자리."""
    import origin
    old = origin.BLADE_FX
    origin.BLADE_FX = fx_on
    try:
        random.seed(7)
        room, p, b = make(phase=phase, seed=11)
        hp0 = p.hp
        trace = []
        for name in PATTERNS:
            if name == 'burst':
                b.self_gauge = 100.0
            b.start_pattern(name)
            for _ in range(60 * 8):
                run(1, p)
                if b.state != 'ATTACK' and all(bl.home for bl in b.blades):
                    break
            trace.append((name, hp0 - p.hp, round(b.x, 3), round(b.y, 3),
                          tuple((bl.mode, round(bl.x, 2), round(bl.y, 2)) for bl in b.blades)))
        b.cooldown = 0.0                                           # 저절로 고르기도 한 번
        run(60 * 6, p)
        trace.append(('auto', b.pattern, hp0 - p.hp))
        return trace, b.rng.getstate()
    finally:
        origin.BLADE_FX = old


def test_fx_do_not_change_the_fight():
    for phase in (2, 3):
        on = _fight(True, phase)
        off = _fight(False, phase)
        assert on[0] == off[0], [(x, y) for x, y in zip(on[0], off[0]) if x != y][:2]   # 같은 피해·같은 자리·같은 검
        assert on[1] == off[1]                                     # 보스 rng를 연출이 쓰지 않는다
        assert on[0][-2][1] > 0                                    # 실제로 맞았다 (피해를 비교한 것)


def test_cutin_rides_inside_the_existing_freeze():
    import origin
    import n2_fx
    freezes = {}
    for fx_on in (False, True):
        old = origin.BLADE_FX
        origin.BLADE_FX = fx_on
        try:
            room, p, b = make(phase=3)
            run(5)
            effects.hit_stop_left = 0.0
            b.start_pattern('greatblade')
            freezes[fx_on] = effects.hit_stop_left
            cuts = [o for o in game_world.world[game_world.LAYER_UI] if isinstance(o, n2_fx.UltCutIn)]
            assert len(cuts) == (1 if fx_on else 0)
        finally:
            origin.BLADE_FX = old
    assert freezes[True] == freezes[False] > 0.2                   # 눈 띠가 멈춤을 늘리지 않는다
    while effects.tick_hit_stop(DT):                                # 실제 게임처럼 멈춤이 끝날 때까지 세계를 건너뛴다
        pass
    game_world.update(DT)
    assert not [o for o in game_world.world[game_world.LAYER_UI] if isinstance(o, n2_fx.UltCutIn)]


def test_cutin_is_full_once_then_short():
    import n2_fx
    room, p, b = make(phase=3)
    assert n2_fx.ult_cutin(b, 0.45) is True
    assert n2_fx.ult_cutin(b, 0.45) is False


def test_room_scars_are_capped_and_reheat_in_place():
    import n2_fx
    make(phase=1)
    for i in range(n2_fx.SCAR_CAP + 25):
        n2_fx.scar(100 + i * 40, 200)
    s = n2_fx._scars()
    assert len(s.items) == n2_fx.SCAR_CAP
    n = len(s.items)
    x, y = s.items[-1][0], s.items[-1][1]
    s.items[-1][3] = 2.5
    n2_fx.scar(x + 6, y)                                           # 같은 자리: 새로 쓰지 않고 다시 달군다
    assert len(s.items) == n and s.items[-1][3] == 0.0
    scars = [o for o in game_world.world[game_world.LAYER_TILES] if isinstance(o, n2_fx.Scars)]
    assert len(scars) == 1                                         # 타일 층(주인공·예고 아래)에 하나


def test_phase3_lays_one_screen_edge():
    import n2_fx
    room, p, b = make(phase=3)
    run(30)
    edges = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, n2_fx.Edge)]
    assert len(edges) == 1 and edges[0].base() > 0.2
    room, p, b = make(phase=1)
    run(30)
    assert not [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, n2_fx.Edge)]


def test_boss_never_reddens_the_screen_edge():
    """N2-fix 4: 주인공의 위험 신호(ui/vignette_red: 체력 낮음·기절)와 헷갈리지 않게, 보스 쪽은 화면 가장자리 빛을 쓰지 않는다."""
    import inspect
    import n2_fx
    src = inspect.getsource(n2_fx)
    assert 'n2-vignette' not in src and 'vignette_red' not in src


def test_big_hit_light_spreads_from_the_hit_and_is_short():
    import n2_fx
    room, p, b = make(phase=3)
    run(5)
    n2_fx.room_hit(b, 'ult', (0.0, -1.0), x=b.x - 200, y=b.y - 100)
    e = n2_fx.edge(b)
    assert len(e.flares) == 1 and abs(e.flares[0][0] - (b.x - 200)) < 1
    run(int(60 * (n2_fx.FLARE_LIFE + 0.05)))
    assert not e.flares and n2_fx.FLARE_LIFE <= 0.4


def test_n2_sheets_are_baked_not_runtime_rects():
    import inspect
    import n2_fx
    src = inspect.getsource(n2_fx)
    assert 'draw_rectangle' not in src and 'draw_line' not in src   # 실행 중 사각형·선으로 이펙트를 그리지 않는다
    assert src.count('draw_rect_color') == 1                       # 눈 띠의 UI 띠(cut_in과 같은 검은 띠)만 (N2-fix: 위아래 테두리는 구운 찢긴 빛)
    for name in origin_fx_names():
        assert os.path.exists(os.path.join(HERE, '..', 'assets', 'effects', name + '.png')), name


def origin_fx_names():
    import origin
    return [n for n in origin.FX if n.startswith('n2-')]


if __name__ == '__main__':
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('통과', name)
            n += 1
    print(f'{n}개 통과')
