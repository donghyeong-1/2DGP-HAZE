"""건틀릿 궁극기 v3 (X4, 2026-11-29). 창 없이: python tests/test_gauntlet_x4.py

사용자(11/29 두 번째): "궁극기 4무기 모두 메이플스토리 모든 캐릭터의 하이퍼스킬, 5차스킬을 참고하여 제작하길 바람."
처음 요청의 흐름(차징 -> 마우스 쪽 돌진 -> 첫 적 강펀치 + 블러 -> 연쇄 추돌로 벽까지)은 그대로 두고, 연출 단계를 참고 기술의
문법으로 다시 짰다 (docs/reference/X4_gauntlet.md):
- 모으기 = 3단 박동 (하이퍼 매그넘 펀치: 3단계 충전, 단계마다 충격파가 하나씩 는다). 마지막 박동에 발밑이 갈라진다
  (파이널 디스트로이어: 바닥이 갈라질 때까지 모은다). 기운이 주먹으로 빨려든다.
- 강펀치 = 흑백 임팩트 프레임 + 긴 정지 + 블러 (질도섬멸·근원의 기억: 섬광으로 화면을 끊고 친다).
- 날아가기 = 추돌마다 '연쇄 N' + 짧은 정지, 날아가는 적 뒤에 궤적 (끝없는 고통·하울링 피스트: 이어지는 타격 수가 쌓인다).
- 벽 = 건틀릿만의 마무리 '벽 붕괴': 벽을 타고 아래에서 위로 터지는 폭발 셋 + 세로 균열 빛 + 흑백 프레임 한 번
  (파이널 디스트로이어의 크레이터, 근원의 기억의 여러 번 터지는 마무리). 철파이프의 공통 마무리(FinisherCut)는 쓰지 않는다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402

# K3 (2026-12-09): 지금 건틀릿 궁극기는 '천 개의 주먹'(tests/test_k3_ults.py). 이 파일은 유성 돌진을 되돌림 값으로 계속 지킨다
# (run_all은 파일마다 따로 돌므로 다른 파일에 번지지 않는다).
config.ULT_GAUNTLET_STYLE = 'meteor'

FPS = 60


def frames(seconds):
    return int(round(seconds * FPS))


def _effects(name):
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == name]


def _ui(name):
    return [o for o in game_world.world[game_world.LAYER_UI] if type(o).__name__ == name]


def _watch(seen):
    def each():
        for layer in (game_world.LAYER_EFFECT, game_world.LAYER_UI):
            for o in game_world.world[layer]:
                seen.setdefault(type(o).__name__, [])
                if o not in seen[type(o).__name__]:
                    seen[type(o).__name__].append(o)
    return each


def _run(n, each=None):
    for _ in range(n):
        effects.hit_stop_left = 0.0
        tc.step(1)
        if each:
            each()


def test_gather_pulses_three_times_like_a_three_stage_charge():
    room, p, foes, u = tu.cast('gauntlet', [], player_x=600.0)
    _run(frames(config.ULT_GAUNTLET_GATHER) - 1)
    assert u.phase == 'gather' and u.gather_ticks == len(config.ULT_GAUNTLET_TICKS) == 3
    assert u.ground_cracked                                            # 마지막 박동에 발밑이 갈라진다
    assert _effects('GauntletGather')                                  # 기운이 주먹으로 빨려든다
    _run(4)
    assert u.phase != 'gather'


def test_punch_freezes_flashes_and_blurs_without_the_shared_finisher():
    room, p, (a, b), u = tu.cast('gauntlet', [260, 560], player_x=500.0)
    seen = {}
    stops = []

    def each():
        _watch(seen)()
        stops.append(effects.hit_stop_left)
    for _ in range(frames(1.0)):
        tc.step(1)
        each()
        if u.phase == 'fly':
            break
    assert u.phase == 'fly'
    assert max(stops) >= config.ULT_GAUNTLET_PUNCH_STOP - 1e-6        # 강펀치 순간의 긴 정지
    assert seen.get('ImpactFrame')                                     # 흑백 섬광 프레임
    assert any(b.victims for b in seen.get('BlurSmear', []))           # 블러 (맞은 적까지 번진다)
    tu.run_out_ultimate(limit=900, each=_watch(seen))
    assert not seen.get('FinisherCut')                                 # 철파이프와 같은 공통 마무리가 아니다


def test_chain_crash_counts_up_and_each_flier_leaves_a_trail():
    room, p, foes, u = tu.cast('gauntlet', [200, 420, 640, 860], player_x=400.0)
    seen = {}
    tu.run_out_ultimate(limit=900, each=_watch(seen))
    assert u.chain == 4                                                # 첫 펀치 + 추돌 셋
    assert len(seen.get('FlyTrail', [])) == 4
    texts = [o.text for o in seen.get('FloatText', []) if '연쇄' in getattr(o, 'text', '')]
    assert any('4' in t for t in texts), texts


def test_wall_finale_happens_once_at_the_wall_with_rising_bursts():
    room, p, foes, u = tu.cast('gauntlet', [200, 420, 640], player_x=400.0)
    seen = {}
    tu.run_out_ultimate(limit=900, each=_watch(seen))
    walls = seen.get('WallBreak', [])
    assert u.wall_finales == 1 and len(walls) == 1
    w = walls[0]
    assert w.x > room.width - 300                                      # 벽 자리
    assert len(w.bursts) == 3 and w.bursts[0][1] < w.bursts[-1][1]     # 아래에서 위로 터진다
    assert u.nova_count >= 2


def test_total_damage_per_enemy_still_matches_the_shared_budget():
    room, p, foes, u = tu.cast('gauntlet', [200, 420, 640], player_x=400.0)
    tu.run_out_ultimate(limit=900)
    for e in foes:
        assert abs((e.max_hp - e.hp) - tu.budget(p)) < 1e-3, (e.max_hp - e.hp, tu.budget(p))


def test_miss_also_uses_the_gauntlet_finale():
    room, p, foes, u = tu.cast('gauntlet', [], player_x=600.0)
    seen = {}
    tu.run_out_ultimate(limit=900, each=_watch(seen))
    assert seen.get('WallBreak') and not seen.get('FinisherCut')


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
