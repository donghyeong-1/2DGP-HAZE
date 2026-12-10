"""N1 (2026-12-11) N-00 궁극기(대검·오버로드) 연출: 시작에 화면이 멈추고 어두워지지만 피할 시간은 줄지 않는다.

지휘 쪽 요구: "피할 시간이 줄면 안 된다(예고를 멈추거나 늘려라), 테스트로 확인".
멈춤은 effects.request_hit_stop (멈춘 동안 세계가 갱신되지 않아 예고 시간이 흐르지 않는다). 실제 게임과 같은 순서로
(멈춤이면 세계를 건너뛴다) 시간을 흘려 대검이 떨어지기까지의 실제 시간이 예고 시간 이상인지 본다.
"""
import os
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


def _real_frames_until(b, done, limit=600):
    """실제 게임처럼: 멈춤이 남았으면 세계를 갱신하지 않는다."""
    n = 0
    while not done() and n < limit:
        if not effects.tick_hit_stop(DT):
            game_world.update(DT)
        n += 1
    return n


def test_greatblade_start_freezes_and_dodge_time_is_not_shorter():
    room, p, b = make(phase=3)
    run(5)
    effects.hit_stop_left = 0.0
    b.start_pattern('greatblade')
    assert effects.hit_stop_left > 0.2                            # 시작에 멈춤 (궁극기 연출)
    warn = O['great_warn'] * b._wm()
    n = _real_frames_until(b, lambda: b.pd.get('dropped'))
    assert b.pd.get('dropped')
    assert n * DT >= warn - 2 * DT                                # 실제로 흐른 시간이 예고 시간보다 짧지 않다
    assert b._windup_time() == warn + 0.25                        # 예고 시간 자체는 그대로


def test_burst_start_freezes_and_dodge_time_is_not_shorter():
    room, p, b = make(phase=1)
    run(5)
    effects.hit_stop_left = 0.0
    b.self_gauge = 100
    b.start_pattern('burst')
    assert effects.hit_stop_left > 0.15
    n = _real_frames_until(b, lambda: b.pd.get('done'))
    assert b.pd.get('done')
    assert n * DT >= O['burst_warn'] - 2 * DT


def test_reduce_flash_shortens_the_freeze():
    import options
    room, p, b = make(phase=3)
    run(5)
    old = options.reduce_flash
    try:
        effects.hit_stop_left = 0.0
        options.reduce_flash = True
        b.start_pattern('greatblade')
        short = effects.hit_stop_left
    finally:
        options.reduce_flash = old
    run(200)
    effects.hit_stop_left = 0.0
    b.start_pattern('greatblade')
    assert 0 < short < effects.hit_stop_left


if __name__ == '__main__':
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_'):
            fn()
            print('통과', name)
            n += 1
    print(f'{n}개 통과')
