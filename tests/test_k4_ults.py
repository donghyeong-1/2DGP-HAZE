"""K4 철파이프·건틀릿 궁극기 이펙트 다시 + 건틀릿 평타 이펙트 (2026-12-10). 창 없이: python tests/test_k4_ults.py

사용자(12/9): "파이프 건틀릿 하이퍼 다시 수정 파이썬 코드로 쭈욱 이은듯한 이펙트 효과 너무 별로임.", "건틀릿 평타 이펙트 추가".
- 철파이프 내려찍기 마무리('slam')에서는 순간이동 자리들을 잇는 빛 경로(PipeUltPath)를 그리지 않는다. 이동은 주인공 잔상(BodyGhost)과
  짧은 궤적(DashStreak, 길이 상한)으로, 타격은 구운 베기 시트(k4-slash, 같은 변형이 잇달아 나오지 않게)로 읽힌다.
- 마무리: 거대한 호(k4-pipe-arc)와 바닥 분출(k4-pipe-erupt) 한 장. 기둥 시트(k3-pillar)를 줄지어 띄우지 않는다. 피해 시각·몫은 그대로.
- 건틀릿 '천 개의 주먹': 주인공에서 적으로 뻗는 팔 줄기(k3-fist-arms)와 화면을 가로질러 날아가는 주먹(k3-fist)이 없다.
  주먹은 맞는 자리에서 구운 시트(k4-fist) 안에서만 날아든다. 거대한 주먹은 k4-giant-fist.
- 되돌림 값('cut', 'meteor')은 그대로 돈다 (tests/test_k3_ults.py).
- 건틀릿 평타: 주먹마다 두 겹 시트 k4-punch(단계 = 연타 단계, 방향 16개)를 구간 색(config.ZONE_GLOW)으로 띄운다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import weapon  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402
import test_k3_ults as k3  # noqa: E402


class SpawnSpy:
    """effects.spawn(시트 이름, 변형)과 effects.draw_sheet_frame(이름) 호출을 모은다."""

    def __enter__(self):
        self.spawned, self.drawn = [], []
        self._spawn, self._frame = effects.spawn, effects.draw_sheet_frame

        def spawn(name, x, y, flip=False, duration=0.35, variant=0):
            self.spawned.append((name, variant, x, y))
            return self._spawn(name, x, y, flip, duration, variant)

        def frame(name, x, y, t, flip=False, variant=0, glow=1.0, color=None):
            self.drawn.append((name, variant, t))
        effects.spawn, effects.draw_sheet_frame = spawn, frame
        return self

    def __exit__(self, *exc):
        effects.spawn, effects.draw_sheet_frame = self._spawn, self._frame

    def names(self):
        return [n for n, *_ in self.spawned]

    def drawn_names(self):
        return set(n for n, *_ in self.drawn)


def _draw_ult(u):
    def each():
        if u.started:
            u.draw()
            g = getattr(u, 'giant', None)
            if g is not None and g in game_world.world[game_world.LAYER_EFFECT]:
                g.draw()
            for m in getattr(u, 'marks', {}).values():
                m.draw()
    return each


# ===== 철파이프 =====
def test_pipe_slam_draws_no_light_path_between_blinks():
    room, p, foes, u = tu.cast('pipe', [220, -300], player_x=900.0)
    seen = {}
    k3._run_out(each=k3._watch(seen))
    assert not seen.get('PipeUltPath'), '내려찍기 마무리에서는 순간이동 자리를 잇는 빛 경로를 그리지 않는다'
    assert seen.get('BodyGhost') and len(seen['BodyGhost']) >= config.ULT_HITS - 1, '순간이동한 자리에 주인공 잔상'
    assert all(g.color == weapon.ULT_COLORS['pipe'] for g in seen['BodyGhost'])
    streaks = seen.get('DashStreak') or []
    assert streaks, '짧은 궤적은 남는다'
    for s in streaks:
        x0, y0, x1, y1 = s.path
        assert ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 <= config.PIPE_ULT_STREAK_MAX + 1, s.path


def test_pipe_each_slash_is_a_baked_sheet_and_never_repeats_back_to_back():
    with SpawnSpy() as spy:
        room, p, foes, u = tu.cast('pipe', [220, -300], player_x=900.0)
        k3._run_out()
    slashes = [v for n, v, *_ in spy.spawned if n == 'k4-slash']
    assert len(slashes) == config.ULT_HITS * 2, slashes                     # 벨 때마다 맞은 적마다 하나
    assert all(a != b for a, b in zip(slashes, slashes[1:])), slashes       # 같은 그림이 잇달아 나오지 않는다
    assert len(set(slashes)) >= 3


def test_pipe_finale_is_one_arc_and_one_eruption_not_a_row_of_pillars():
    with SpawnSpy() as spy:
        room, p, (a,), u = tu.cast('pipe', [260], player_x=1000.0)
        k3._run_out(each=_draw_ult(u))
    names = spy.names()
    assert names.count('k4-pipe-erupt') == 1
    assert 'k3-pillar' not in names and 'k3-pipe-slam' not in names
    drawn = spy.drawn_names()
    assert 'k4-pipe-arc' in drawn and 'k3-pipe-giant' not in drawn
    assert 'k4-cut-mark' in drawn and 'k3-cut-mark' not in drawn
    assert u.pillars, '기둥 물결의 피해 시각표는 그대로 (그림만 바뀐다)'
    assert abs((a.max_hp - a.hp) - tu.budget(p)) < 1e-3


def test_pipe_cut_finale_keeps_its_path():
    old = config.PIPE_ULT_FINALE
    try:
        config.PIPE_ULT_FINALE = 'cut'
        room, p, (a,), u = tu.cast('pipe', [260], player_x=900.0)
        seen = {}
        k3._run_out(each=k3._watch(seen))
        assert seen.get('PipeUltPath') and seen.get('FinisherCut')
    finally:
        config.PIPE_ULT_FINALE = old


def test_finale_impact_frames_have_no_white_slash_line():
    """마무리의 흑백 장면은 실루엣만: 맞은 자리를 가로지르는 흰 가로 선(코드로 그은 줄)은 그리지 않는다."""
    import options
    old = options.reduce_flash
    options.reduce_flash = False
    try:
        for wid in ('pipe', 'gauntlet'):
            room, p, foes, u = tu.cast(wid, [260, -300], player_x=900.0)
            seen = {}
            k3._run_out(each=k3._watch(seen))
            frames = seen.get('ImpactFrame') or []
            assert frames and all(not f.slash for f in frames), wid
    finally:
        options.reduce_flash = old


# ===== 건틀릿 =====
def test_fists_draw_no_arm_lines_and_no_fists_flying_across_the_screen():
    with SpawnSpy() as spy:
        room, p, foes, u = tu.cast('gauntlet', [300, -260], player_x=900.0)
        k3._run_out(each=_draw_ult(u))
    drawn = spy.drawn_names()
    assert 'k3-fist-arms' not in drawn and 'k3-fist' not in drawn
    assert 'k4-fist' in drawn and 'k4-giant-fist' in drawn and 'k3-giant-fist' not in drawn
    fists = [(v, t) for n, v, t in spy.drawn if n == 'k4-fist']
    assert all(0 <= v < 16 for v, _ in fists)                                # K4-fix: 방향 8 x 크기 2


def test_fists_hero_throws_baked_punch_bursts_not_lines():
    seen = {}
    room, p, foes, u = tu.cast('gauntlet', [300], player_x=900.0)
    k3._run_out(each=k3._watch(seen))
    bursts = [o for o in seen.get('TintFx', []) if o.name == 'k4-punch']
    assert len(bursts) >= config.ULT_FISTS_VOLLEYS // 2, len(bursts)
    assert all(o.color == weapon.ULT_COLORS['gauntlet'] for o in bursts)


def test_fists_meteor_style_still_runs():
    old = config.ULT_GAUNTLET_STYLE
    try:
        config.ULT_GAUNTLET_STYLE = 'meteor'
        room, p, (a,), u = tu.cast('gauntlet', [260], player_x=900.0)
        k3._run_out()
        assert abs((a.max_hp - a.hp) - tu.budget(p)) < 1e-3
    finally:
        config.ULT_GAUNTLET_STYLE = old


# ===== 건틀릿 평타 =====
def _punches(gauge, n=3, aim=(1.0, 0.0)):
    room, p = tc.make_world()
    p.give_weapon('gauntlet')
    tc.set_gauge(p, gauge)
    p.mouse_x, p.mouse_y = p.x + aim[0] * 400, p.center[1] + aim[1] * 400
    out = []
    for _ in range(n):
        p.weapon.cooldown = 0.0
        p.attack_buffer_left = 0.0
        before = set(id(o) for o in game_world.world[game_world.LAYER_EFFECT])
        assert p.request_attack()
        new = [o for o in game_world.world[game_world.LAYER_EFFECT] if id(o) not in before]
        out.append([o for o in new if type(o).__name__ == 'TintFx' and o.name == 'k4-punch'])
        tc.step(1)
    return p, out


def test_every_basic_punch_has_a_pressure_burst_that_grows_with_the_combo():
    p, out = _punches(30)
    assert [len(o) for o in out] == [1, 1, 1], out
    levels = [o[0].variant // 16 for o in out]
    assert levels == [0, 1, 2], levels                                      # 1타 -> 2타 -> 3타(무겁게)
    assert all(o[0].variant % 16 == 0 for o in out)                         # 오른쪽으로
    assert all(o[0].color == config.ZONE_GLOW['NORMAL'] for o in out)


def test_punch_burst_follows_aim_direction_and_zone_color():
    p, out = _punches(70, n=1, aim=(0.0, 1.0))
    o = out[0][0]
    assert o.variant % 16 == 4, o.variant                                   # 위 (반시계 90도 = 16방향의 4)
    assert o.color == config.ZONE_GLOW['AWAKE']
    p, out = _punches(10, n=1)
    assert out[0][0].color == config.ZONE_GLOW['FADE']


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
