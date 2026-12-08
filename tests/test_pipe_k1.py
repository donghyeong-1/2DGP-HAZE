"""K1 철파이프 궁극기 마무리를 대시 3타(H1)와 같은 기준으로 (2026-11-29). 창 없이: python tests/test_pipe_k1.py

사용자의 말: "현재 철파이프 궁극기 마무리 대시 3타처럼 해주고"
H1 기준(사용자가 "맞아"로 확인): 화면을 가르는 긴 파란 가로 빛줄기(FinisherCut band)는 나온다.
짧고 가는 흰 가로줄 여러 개(BlurSmear.lines·vlines)와 주인공 잔상(순간이동 잔상, 블러의 주인공 번짐)은 나오지 않는다.
블러와 맞은 적의 번짐, X1의 경로 빛줄기(PipeUltPath)는 그대로.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import game_world  # noqa: E402
import weapon as weapon_mod  # noqa: E402
import test_combat as tc  # noqa: E402
import test_pipe_x1 as x1  # noqa: E402

SPEED_LINES = ('DashStreak', 'PathSlash', 'ScreenLine')
# K3 (2026-12-09): 지금 철파이프 궁극기의 마무리는 거대한 파이프 내려찍기(tests/test_k3_ults.py). 이 파일은 K1 마무리(FinisherCut)를
# 되돌림 값 PIPE_ULT_FINALE = 'cut'으로 계속 지킨다 (run_all은 파일마다 따로 돌므로 다른 파일에 번지지 않는다).
config.PIPE_ULT_FINALE = 'cut'


def _finale_cuts(w):
    """궁극기 마무리의 FinisherCut (처형 DashExecution은 아니다)."""
    return [c for c in w.of('FinisherCut') if not isinstance(c, weapon_mod.DashExecution)]


def test_pipe_ult_finale_has_the_long_band():
    p, foes, u, w, ghosts, start, blinks, home = x1._pipe_ult()
    cuts = _finale_cuts(w)
    assert len(cuts) == 1, '마무리 연출이 한 번 나와야 한다'
    assert cuts[0].lines, '화면을 가르는 긴 가로 빛줄기(band)를 그린다 (대시 3타와 같이)'
    assert not cuts[0].speed_lines, '블러의 흰 가로 속도선은 없다'
    assert not cuts[0].ghosts, '블러의 주인공 번짐은 없다'


def test_pipe_ult_finale_band_is_actually_drawn():
    """첫 일격 순간(rt 0.15)에 긴 가로 빛줄기를 실제로 긋는다."""
    import sprites
    from test_ui_skin import _Recorder
    p, foes, u, w, ghosts, start, blinks, home = x1._pipe_ult()
    cut = _finale_cuts(w)[0]
    cut.rt = 0.15
    bands = []
    real_sil = sprites.draw_silhouette
    sprites.draw_silhouette = lambda *a, **k: None
    try:
        with _Recorder():
            cut._band = lambda y, h, color, alpha=1.0: bands.append((y, h))
            cut.draw()
    finally:
        sprites.draw_silhouette = real_sil
    assert bands, '가로 빛줄기를 그리지 않았다'


def test_pipe_ult_still_has_no_white_speed_lines_or_ghosts():
    p, foes, u, w, ghosts, start, blinks, home = x1._pipe_ult()
    assert ghosts and max(ghosts) == 0, '순간이동 잔상 없음'
    for name in SPEED_LINES:
        assert w.of(name) == [], name
    blurs = w.of('BlurSmear')
    assert len(blurs) >= 2, '시전·마무리 블러는 남는다'
    for b in blurs:
        assert b.lines == [] and b.vlines == [], '짧고 가는 흰 가로줄(속도선) 없음'
        assert b.player is None, '블러의 주인공 번짐 없음'
    assert any(b.victims for b in blurs), '맞은 적의 번짐은 남는다'
    assert len(w.of('PipeUltPath')) == 1, 'X1 경로 빛줄기는 그대로'


def test_other_ultimates_finale_unchanged():
    """다른 무기의 공통 마무리는 예전처럼 band·속도선 모두 (lines=True, speed_lines=True)."""
    import test_ultimate as tu
    import test_pipe_wd as wd
    room, p, foes, u = tu.cast('chain', [300])                      # 공통 마무리(Ultimate._finale)를 쓰는 사슬로 본다
    w = wd.Watch()
    tu.run_out_ultimate(each=w)
    for _ in range(60):
        tc.step(1)
        w()
    cuts = _finale_cuts(w)
    assert cuts, '사슬 궁극기 마무리가 나오지 않았다'
    for c in cuts:
        assert c.lines and c.speed_lines
    for o in list(game_world.world[game_world.LAYER_EFFECT]):
        game_world.remove_object(o)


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
