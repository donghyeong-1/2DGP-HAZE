"""X1 (2026-12-15) 보스 페이즈 전환 컷인의 앞뒤를 매끄럽게 (창 없이). 실행: python tests/test_x1_cut_in_flow.py

사용자 (12/15) "보스 전 중간에 나오는 씬이 나올때 매끄럽지 못하며, 나오기 직전에 렉도 발생함".
프레임 사진(tools/x1_perf.py --shots, shots/review/X1_strip_before_*.png)에서 본 끊김:
- 들어갈 때: 싸우던 화면이 다음 프레임에 예고 없이 흰 화면(섬광) -> 단색 컷인으로 바뀐다.
- 나올 때: 위아래 띠가 다 닫힌 검은 화면에서 다음 프레임에 싸움 화면이 통째로 튀어나온다.
고친 규칙 (컷인 길이 0.7초, 도는 동안 세계 멈춤, 같은 페이즈는 한 번은 그대로):
- 보스 페이즈 컷인은 LEAD초의 타격 정지(세계가 보이는 채로 멈춤)에서 이어진다. 이 동안은 컷인을 그리지 않는다.
- 컷인이 끝나면 세계는 바로 다시 움직이고, 닫혔던 띠가 OPEN초 동안 가운데에서 위아래로 열리며 화면을 드러낸다.
- 덮고 있는 동안(LEAD 뒤 ~ 끝)은 세계를 그리지 않는다 (보이지 않는 그림에 프레임 시간을 쓰지 않는다).
- 보스 미리 읽기(boss_warm): 보스가 나타나면 쓸 것을 대기열에 넣고, 테두리 판은 그릴 때와 같은 두께로 만든다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import cut_in  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402

DT = 1 / 60
RED = (230, 80, 60)


def fresh():
    game_world.clear()
    effects.reset()
    cut_in.reset()


class FakeBoss:
    kind = 'crasher'
    x, y = 500.0, 128.0

    def __init__(self):
        self._body = ('v6_crasher_idle', 1)

    def _body_frame(self):
        return self._body


def test_boss_phase_cut_in_starts_with_a_short_hit_stop():
    fresh()
    assert 0.05 <= cut_in.LEAD <= 0.15
    assert cut_in.boss_phase(FakeBoss(), 2, '분노')
    c = cut_in.current()
    assert cut_in.running() and c.phase() == 'lead' and not cut_in.covers()
    for _ in range(int(cut_in.LEAD / DT) - 1):
        cut_in.update(DT)
    assert c.phase() == 'lead'
    cut_in.update(DT * 2)
    assert c.phase() == 'in' and cut_in.covers()
    t = 0.0
    while cut_in.running():
        cut_in.update(DT)
        t += DT
    assert abs(t - cut_in.DURATION) < 2.5 * DT, '컷인 길이(0.7초)는 그대로'


def test_plain_play_has_no_lead():
    fresh()
    assert cut_in.play(RED, [], word='각성')
    assert cut_in.current().phase() == 'in' and cut_in.covers()


def test_bars_open_after_the_cut_in_while_the_world_runs():
    fresh()
    ended = []
    cut_in.play(RED, [], word='분노', on_end=lambda: ended.append(1))
    c = cut_in.current()
    while cut_in.running():
        cut_in.update(DT)
    assert ended == [1] and not cut_in.covers()
    assert c in game_world.world[game_world.LAYER_UI], '띠가 열리는 동안 남아 있다'
    h0 = c.open_bar()
    assert h0 >= config.SCREEN_H // 2 - 4, '닫힌 띠에서 시작한다'
    game_world.update(DT * 3)                     # 세계가 돌며 UI 층도 갱신된다
    h1 = c.open_bar()
    assert 0 < h1 < h0
    game_world.update(cut_in.OPEN)
    assert c not in game_world.world[game_world.LAYER_UI] and c.open_bar() == 0
    assert 0.1 <= cut_in.OPEN <= 0.3


def test_play_mode_skips_the_world_while_the_cut_in_covers():
    src = open(os.path.join(HERE, '..', 'src', 'play_mode.py'), encoding='utf-8').read()
    assert 'cut_in.covers()' in src


def test_boss_warm_outline_matches_the_drawn_outline():
    import boss_warm
    import sprites
    jobs = boss_warm.frame_jobs('v6_origin_p2_idle')
    keys = [k for k, _ in jobs if k[0] == 'outline']
    assert keys and all(k[2:] == (0, sprites.OWN_RIM) for k in keys), '그릴 때(draw_outline)와 같은 두께의 판'
    for kind in ('gatekeeper', 'crasher', 'ark', 'origin'):
        assert boss_warm.boss_sets(kind), kind


def test_boss_appearing_queues_its_art_once():
    import assets
    import boss_intro as bi
    import boss_warm
    assets.reset_warm()
    bi.reset_all()

    class St:
        name, room = 'stage2', None

    class B:
        kind, alive, x, y, hb_h, anim_time, phase = 'crasher', True, 3000.0, 128.0, 200, 0.0, 1
        MUSIC = 'boss'
    st = St()
    st.boss = None
    it = bi.BossIntro(st, None, None)
    old = config.BOSS_INTRO
    try:
        config.BOSS_INTRO = False
        it.update(DT)
        assert assets.warm_left() == 0
        st.boss = B()
        it.update(DT)
        n = assets.warm_left()
        assert n >= len(boss_warm.boss_sets('crasher')), '보스가 나타나면 쓸 것을 넣는다'
        it.update(DT)
        assert assets.warm_left() == n, '한 번만'
    finally:
        config.BOSS_INTRO = old
        assets.reset_warm()


def test_tick_warm_respects_the_budget():
    import assets
    assets.reset_warm()
    done = []
    assets.queue_warm([((k,), lambda k=k: done.append(k)) for k in range(5)])
    assert assets.tick_warm(0.0, job_ms=9.0) == 0, '남은 시간이 한 건보다 적으면 읽지 않는다'
    assert assets.tick_warm(0.0) == 1, '세계가 멈춘 동안은 적어도 하나'
    assert assets.queue_warm([((1,), lambda: None)]) == 0, '같은 열쇠는 다시 넣지 않는다'
    assets.warm_all()
    assert done == [0, 1, 2, 3, 4] and assets.warm_left() == 0
    assets.reset_warm()


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
