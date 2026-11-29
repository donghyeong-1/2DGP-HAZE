"""H1 대시 3타(표식 처형) 바로잡기 (2026-11-29). 창 없이: python tests/test_h1_dash3.py

사용자의 말:
- "이거 지금 롤백해 내가 삭제하라는 건 긴 파랑 줄이 아니라. [사진] 이 주변에 나오는 흰색 줄 여러개랑 주인공 잔상들임."
- "그리고 사슬, 건틀릿 3타에도 만약에 있어야하는데 지운거라면 추가해."
- "그리고 3타 공격시 나오는 처형 문구는 안나오도록 하고, 대시 공격으로 위에 나오는 x 표시 대신에 다른 거 생각해봐"
1. 철파이프·사슬·건틀릿 처형: 화면을 가르는 긴 가로 빛줄기(FinisherCut의 band)는 다시 그린다(X1·Y2·Y3 전으로).
   블러의 흰 가로 속도선(BlurSmear.lines·vlines)과 주인공 잔상(대시 잔상, 블러의 주인공 번짐)은 없다.
   철파이프는 그 대시의 궤적(DashStreak)도 X1 전처럼 남는다.
2. '처형!' 글자는 네 무기 모두 뜨지 않는다.
3. 표식은 X가 아닌 구운 그림(assets/ui/mark_<모양>_<n>.png)으로, 실행 중 사각형으로 그리지 않는다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import weapon as weapon_mod  # noqa: E402
import test_combat as tc  # noqa: E402
import test_pipe_wd as wd  # noqa: E402

CLEAN = ('pipe', 'chain', 'gauntlet')


def _alive(cls):
    return [o for layer in game_world.world for o in layer if isinstance(o, cls)]


def _execution(wid):
    """세 번째 대시 공격으로 처형이 나가게 하고, 처형이 시작된 뒤 매 프레임 이펙트를 모은다. 뜬 글자도 모은다."""
    room, p = tc.make_world(player_x=200.0)
    if wid != 'pipe':
        p.give_weapon(wid)
    tc.set_gauge(p, 50)
    e = tc.freeze(tc.add_enemy('slum', p.x + {'pipe': 120, 'chain': 280, 'pistol': 280, 'gauntlet': 160}[wid], room, p))
    e.hp = e.max_hp = 10 ** 5
    texts = []
    real = effects.float_text
    effects.float_text = lambda x, y, text, *a, **k: (texts.append(text), real(x, y, text, *a, **k))
    try:
        wd._dash_attack(p, 1)
        wd._dash_attack(p, -1 if wid != 'gauntlet' else 1)
        during = wd.Watch()
        ghosts = []

        def each():
            if _alive(weapon_mod.DashExecution) or during.of('DashExecution'):
                during()
                ghosts.append(len(p.afterimages))
        for _ in range(4):                                             # 건틀릿은 돌진이라 지나치지 않을 수 있어 몇 번 더
            if during.of('DashExecution'):
                break
            wd._dash_attack(p, 1 if p.x < e.x else -1, frames=120, each=each)
            wd.run(40, watch=during if during.of('DashExecution') else None, each=each)
    finally:
        effects.float_text = real
    return p, during, ghosts, texts


def test_clean_executions_keep_the_long_band_but_no_white_speed_lines_or_ghosts():
    for wid in CLEAN:
        p, w, ghosts, _ = _execution(wid)
        cuts = w.of('DashExecution')
        assert cuts, (wid, '처형이 나가지 않았다')
        assert all(c.lines for c in cuts), (wid, '화면을 가르는 긴 가로 빛줄기(band)는 다시 그린다')
        assert all(not c.speed_lines for c in cuts), (wid, '블러의 흰 가로 속도선은 없다')
        blurs = w.of('BlurSmear')
        assert blurs, (wid, '블러는 남는다')
        for b in blurs:
            assert b.lines == [] and b.vlines == [], (wid, '흰 가로 속도선(짧고 가는 흰 줄 여러 개) 없음')
            assert b.player is None, (wid, '블러의 주인공 번짐(잔상) 없음')
        assert ghosts and max(ghosts) == 0, (wid, '주인공 대시 잔상 없음', ghosts)


def test_pipe_dash_streak_is_back():
    """X1이 지운 그 대시의 궤적(DashStreak, 대시 길을 따라 긴 빛줄기)도 되돌린다."""
    p, w, ghosts, _ = _execution('pipe')
    wd.run(60, watch=w)
    assert w.of('DashStreak'), '처형이 난 대시에도 궤적이 남는다 (X1 전처럼)'


def test_pistol_execution_is_unchanged():
    """쌍권총은 이번 범위 밖: 블러의 속도선·주인공 번짐 그대로 (글자만 꺼진다)."""
    p, w, ghosts, _ = _execution('pistol')
    assert any(b.lines for b in w.of('BlurSmear'))


def test_execution_text_is_gone_for_every_weapon():
    for wid in ('pipe', 'pistol', 'gauntlet', 'chain'):
        p, w, ghosts, texts = _execution(wid)
        assert w.of('DashExecution'), wid
        assert not any('처형' in t for t in texts), (wid, texts)


def test_band_is_drawn_by_every_clean_execution():
    """건틀릿(Y3)·사슬(Y2)도 처형 그림 위에 긴 가로 빛줄기를 그린다 (첫 일격 순간 rt 0.15)."""
    import sprites
    from test_ui_skin import _Recorder
    for wid in CLEAN:
        p, w, ghosts, _ = _execution(wid)
        ex = w.of('DashExecution')[0]
        ex.rt = 0.15
        bands = []
        real_sil = sprites.draw_silhouette
        sprites.draw_silhouette = lambda *a, **k: None
        try:
            with _Recorder():
                ex._band = lambda y, h, color, alpha=1.0: bands.append((y, h))
                ex.draw()
        finally:
            sprites.draw_silhouette = real_sil
        assert bands, (wid, '가로 빛줄기를 그리지 않았다')


def test_marks_are_baked_images_not_rects():
    from test_ui_skin import _Recorder
    room, p = tc.make_world(player_x=200.0)
    e = tc.freeze(tc.add_enemy('slum', p.x + 200, room, p))
    for style in config.MARK_STYLES:
        config.MARK_STYLE = style
        for n in (1, 2, 3):
            e.dash_marks, e.dash_mark_left = n, 5.0
            tag = weapon_mod.MarkTag(e)
            for pop in (0.0, 0.1):
                tag.pop = pop
                with _Recorder() as r:
                    tag.draw()
                rects = [row for row in r.log if row[0] == 'draw_rect_color']
                assert not rects, (style, n, '실행 중 사각형으로 그리면 안 된다')
                want = f'ui/mark_{style}_{n}{"_pop" if pop else ""}.png'
                assert want in r.paths(), (style, n, pop, r.paths())
    config.MARK_STYLE = 'diamond'


def test_mark_images_exist_on_two_pixel_grid():
    import numpy as np
    from PIL import Image
    ui = os.path.join(HERE, '..', 'assets', 'ui')
    for style in config.MARK_STYLES:
        for n in (1, 2, 3):
            for pop in ('', '_pop'):
                a = np.asarray(Image.open(os.path.join(ui, f'mark_{style}_{n}{pop}.png')).convert('RGBA'))
                b = a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, 4)
                assert (b == b[:, :1, :, :1]).all(), (style, n, pop, '2px 격자가 아니다')
    assert config.MARK_STYLE in config.MARK_STYLES and config.MARK_STYLE != 'x'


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
