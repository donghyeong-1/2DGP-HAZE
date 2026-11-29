"""Y3 (2026-11-29 사용자 "각 무기 별로 찍기( 공중 차징 공격)과 대시 평타 3타효과를 변경하자"):
철파이프·쌍권총·건틀릿의 찍기(점프 차징 내려찍기)와 대시 3타(표식 3개 처형) 그림이 무기마다 다르다. 사슬은 Y2 몫이라 예전 공통 그대로.
피해·판정·시간은 그대로다 (건틀릿 처형만 맞은 적을 띄운다: combo.launch, 보스 제외).
창 없이: python tests/test_y3_plunge_dash3.py (그림은 창이 없어 그리지 않는다: 실제 창 촬영은 tools/y3_shots.py)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_charge_attack as ca  # noqa: E402
import test_combat as tc  # noqa: E402
import test_dash_mark as dm  # noqa: E402
import weapon  # noqa: E402

SHEETS = ('plunge-pipe', 'plunge-pistol', 'plunge-gauntlet', 'exec-uppercut', 'seed-pop')
COMMON_PLUNGE = 'quake-blast'                  # 예전 네 무기 공통 착지 그림
OWN_PLUNGE = {'pipe': 'plunge-pipe', 'pistol': 'plunge-pistol', 'gauntlet': 'plunge-gauntlet'}


class Spawned:
    """effects.spawn으로 띄운 시트 이름을 모은다."""

    def __init__(self):
        self.names = []
        self.real = effects.spawn

    def __enter__(self):
        def spy(name, *a, **k):
            self.names.append(name)
            return self.real(name, *a, **k)
        effects.spawn = spy
        return self

    def __exit__(self, *exc):
        effects.spawn = self.real


def _land(wid):
    """점프 -> 누른 채 공중에서 가득 -> 내려찍어 착지. (착지 동안 띄운 시트 이름, 주인공, 발밑 적)"""
    room, p, e = ca._jump_charge(wid)
    assert p.weapon.last_kind == 'charge_plunge', wid
    with Spawned() as sp:
        for _ in range(90):
            effects.hit_stop_left = 0.0
            tc.step(1)
            if p.on_ground:
                break
        ca._run(4)
    return sp.names, p, e


def test_new_sheets_are_baked():
    for name in SHEETS:
        info = json.load(open(os.path.join(ROOT, 'assets', 'effects', name + '.json'), encoding='utf-8'))
        assert info['scale'] == 2 and info['frames'] >= 12, name
        assert os.path.exists(os.path.join(ROOT, 'assets', 'effects', name + '.png')), name


def test_each_weapon_lands_its_own_plunge_picture():
    seen = {}
    for wid in ('pipe', 'pistol', 'gauntlet'):
        names, p, e = _land(wid)
        assert OWN_PLUNGE[wid] in names, (wid, names)
        assert COMMON_PLUNGE not in names, (wid, names)                 # 공통 바닥 충격 그림은 쓰지 않는다
        others = [OWN_PLUNGE[o] for o in OWN_PLUNGE if o != wid]
        assert not any(n in names for n in others), (wid, names)
        assert e.hp < e.max_hp, wid                                     # 판정은 그대로 (발밑 적을 친다)
        seen[wid] = set(names)
    names, p, e = _land('chain')                                        # 사슬은 Y2 몫(균열 사슬 ChainQuake): 다른 세 무기 그림은 쓰지 않는다
    assert not any(n in names for n in OWN_PLUNGE.values())


def test_plunge_damage_is_unchanged():
    """착지 피해 = 무기 피해 x CHARGE_PLUNGE[무기]['mult'] (그림만 바꿨다)."""
    for wid in ('pipe', 'pistol'):
        room, p = ca._world(wid)
        e = ca._enemy(room, p, 40)
        w = p.weapon
        expect = w._damage(config.CHARGE_PLUNGE[wid]['mult'])
        before = e.hp
        w.charge_land(p.x, p.y)
        lost = before - e.hp
        assert lost >= expect * 0.999, (wid, lost, expect)
        if wid == 'pipe':
            assert abs(lost - expect) < 1e-6, (lost, expect)            # 철파이프는 착지 일격 하나뿐


def test_pistol_dive_fires_tracers_down_without_damage():
    room, p, e = ca._jump_charge('pistol')
    tracers = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, weapon.Tracer)]
    assert len(tracers) >= config.Y3_PISTOL_DIVE_VOLLEY, len(tracers)  # 떨어지기 시작하는 순간 한 묶음
    assert all(t.vy < 0 for t in tracers)                              # 아래로
    assert not any(type(o) is weapon.Bullet and o.dy < -0.9 for o in game_world.world[game_world.LAYER_EFFECT])   # 판정 있는 탄은 없다


def _execute(wid):
    """대시 공격 표식 3개 -> 처형 (dash_mark를 그대로 부른다: 무기마다 대시 공격 거리가 달라 맞히기 대신 표식 규칙만 쓴다)."""
    room, p = dm._world(wid)
    e = dm._enemy(room, p, 120)
    for _ in range(config.DASH_MARKS):
        p.dash_attack_left = 0.5
        p.dash_marked = set()
        weapon.dash_mark(p.weapon, e, False)
    ex = [o for o in game_world.world[game_world.LAYER_EFFECT] if isinstance(o, weapon.DashExecution)]
    return room, p, e, ex


def test_each_weapon_has_its_own_execution():
    kinds = {'pipe': weapon.PipeExecution, 'pistol': weapon.PistolExecution, 'gauntlet': weapon.GauntletExecution,
             'chain': weapon.ChainExecution}                       # Y2: 사슬은 감아 조이는 자기 처형
    for wid, cls in kinds.items():
        room, p, e, ex = _execute(wid)
        assert len(ex) == 1 and type(ex[0]) is cls, (wid, [type(o).__name__ for o in ex])
    colors = {wid: config.Y3_EXEC_COLORS[wid] for wid in ('pipe', 'pistol', 'gauntlet')}
    assert len(set(colors.values())) == 3                              # 색도 무기마다


def test_execution_damage_and_timing_are_unchanged():
    """처형 피해·시각(둘째 일격 0.24초)은 무기와 상관없이 같다."""
    lost = {}
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        room, p, e, ex = _execute(wid)
        x = ex[0]
        assert (x.T1, x.T2) == (weapon.FinisherCut.T1, weapon.FinisherCut.T2)
        before = e.hp
        x.on_hit()
        lost[wid] = before - e.hp
    assert max(lost.values()) - min(lost.values()) < 1e-6, lost


def test_pipe_execution_rings_metal_and_stops_briefly():
    room, p, e, ex = _execute('pipe')
    effects.hit_stop_left = 0.0
    ex[0].on_hit()
    assert effects.hit_stop_left >= config.Y3_PIPE_EXEC_STOP - 1e-9
    assert ex[0].clang is not None and not ex[0].speed_lines           # 흰 속도선 없음 (H1: 긴 가로 빛줄기 lines는 되돌림)


def test_pistol_execution_plants_seeds_that_pop_together():
    room, p, e, ex = _execute('pistol')
    x = ex[0]
    assert len(x.seeds) == config.Y3_PISTOL_EXEC_SEEDS
    spots = [x._spot(i) for i in range(len(x.seeds))]
    left, bottom, right, top = e.rect()
    assert len(set(spots)) == len(spots)                               # 자리가 겹치지 않는다
    assert all(left - 30 <= sx <= right + 30 and bottom - 10 <= sy <= top + 10 for sx, sy in spots)   # 적 몸 위
    assert x.END > weapon.FinisherCut.END                              # 마무리 폭발이 끝까지 보이게 조금 더 남는다


def test_gauntlet_execution_launches_the_enemy():
    room, p, e, ex = _execute('gauntlet')
    x = ex[0]
    x.on_hit()
    assert getattr(e, 'launched', False) and e.vy > 0


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
