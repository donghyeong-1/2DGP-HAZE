"""H5 쌍권총 궁극기 마지막 한 방(기탄포)을 일자 빛줄기로 + 빛줄기 위아래 블러 (2026-11-29). 창 없이: python tests/test_pistol_h5.py

사용자: "권총 궁극기 마지막에 강력한 한방을 발사할 때 빛줄기 1자로 나가게 하며, 해당 빛줄기 위 아래로 블러 효과 해줘."
지휘 쪽 해석: 굵기가 일정한 곧은 직선이 총구에서 화면 끝까지 한 번에 뻗는다(끝이 가늘어지거나 휘지 않는다). 방향은 조준 그대로,
수평에 가까우면 완전히 수평으로 맞춘다(PISTOL_ULT_LANCE_SNAP). 블러는 빔과 수직(위아래)으로 번지고, 빔 위의 적도 위아래로 번진다.
흰 가는 속도선은 없다. 판정 규칙(관통·피해 합)은 그대로(test_pistol_x3).
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402
from test_ui_skin import _Recorder  # noqa: E402

ROOT = os.path.join(HERE, '..')


def _effects(name):
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == name]


def _until_beam(aim, gaps=(400,)):
    """궁극기를 쓰고 기탄포 빛줄기(KiBeam)가 나온 프레임까지 돌린다. 마지막 모으기 동안 마우스를 aim 쪽으로 둔다."""
    room, p, foes = tu.stacked(90, 3, list(gaps), player_x=1300.0)
    tu.give(p, 'pistol')
    p.mouse_x, p.mouse_y = p.x + aim[0], p.center[1] + aim[1]
    assert p.request_attack() and tu.ultimates()
    u = tu.ultimates()[0]
    for _ in range(400):
        mx, my = p.pistol_muzzle()                                           # 조준은 총구 기준 (총구는 몸 가운데보다 위·앞에 있다)
        p.mouse_x, p.mouse_y = mx + aim[0], my + aim[1]
        effects.hit_stop_left = 0.0
        tc.step(1)
        if _effects('KiBeam'):
            return room, p, foes, u, _effects('KiBeam')[0]
    raise AssertionError('기탄포 빛줄기가 나오지 않았다')


def _beam_draws(beam):
    with _Recorder() as r:
        beam.draw()
    clips = [row for row in r.log if row[0] == 'draw_clip' and row[1] == 'effects/ki-beam.png']
    rects = [row for row in r.log if row[0] == 'draw_rect_color']
    return clips, rects


def _straight_even(clips):
    """타일 그리기 줄들: 모두 같은 칸(같은 굵기의 같은 프레임)이고, 한 직선 위에 같은 간격으로 놓였는가."""
    cells = {row[2:6] for row in clips}
    assert len(cells) == 1, cells                                            # 길이 방향 어디서나 같은 굵기의 같은 그림
    pos = [(row[6], row[7]) for row in clips]
    steps = {(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(pos, pos[1:])}
    assert len(steps) == 1, steps                                            # 같은 간격, 한 직선 (휘거나 흩어지지 않는다)
    return pos, steps.pop()


def test_lance_is_one_straight_beam_of_even_width_drawn_from_baked_tiles():
    room, p, foes, u, beam = _until_beam((400, 300))
    for t in (0.0, 0.1, 0.25, 0.4):                                          # 터짐 -> 머무름 -> 가늘어짐: 언제든 굵기가 길이 방향으로 같다
        beam.t = t
        clips, rects = _beam_draws(beam)
        assert clips and not rects, (t, len(clips), len(rects))              # 실행 중 사각형 없이 구운 타일만
        pos, (sx, sy) = _straight_even(clips)
        assert abs(math.atan2(sy, sx) - math.atan2(beam.dy, beam.dx)) < 1e-6
        assert len(clips) * math.hypot(sx, sy) >= beam.length - 1e-6       # 총구에서 끝까지 한 번에
    a = math.atan2(300, 400)
    assert abs(math.atan2(beam.dy, beam.dx) - a) < math.radians(3)          # 대각 조준은 그 방향 그대로 (스냅하지 않는다)
    assert beam.length > 600
    beam.t = beam.LIFE + 0.01
    assert _beam_draws(beam)[0] == []                                        # 다 가늘어지면 그리지 않는다


def test_lance_hit_matches_the_beam_and_lands_at_once():
    """빛줄기가 한 번에 끝까지 뻗으니 판정도 한두 프레임 안에 끝까지 간다 (빛줄기와 탄의 방향이 같다)."""
    room, p, foes, u, beam = _until_beam((400, 0), gaps=(400, 900))
    lance = u.lance
    assert (lance.dx, lance.dy) == (beam.dx, beam.dy)
    tc.step(2)
    assert lance.gone
    for e in foes:
        assert id(e) in u.seeds and u.seeds[id(e)].lanced                    # 빛줄기 위의 적은 모두 꿰뚫었다


def test_near_horizontal_aim_snaps_to_an_exact_horizontal_line():
    for aim, snapped in (((400, 50), True), ((-400, -40), True), ((400, 140), False)):
        room, p, foes, u, beam = _until_beam(aim)
        if snapped:
            assert beam.dy == 0 and beam.dx == (1 if aim[0] > 0 else -1), (aim, beam.dx, beam.dy)
            clips, _ = _beam_draws(beam)
            assert {row[7] for row in clips} == {clips[0][7]}                # 화면에서도 한 줄 (y가 모두 같다)
        else:
            assert abs(beam.dy) > 0.2, (aim, beam.dy)


def test_blur_spreads_up_and_down_across_the_beam_and_smears_struck_enemies_that_way():
    import sprites
    room, p, foes, u, beam = _until_beam((400, 0), gaps=(400, 900))
    tc.step(2)                                                               # 기탄포가 적을 꿰뚫는다
    blurs = [b for b in _effects('BlurSmear') if getattr(b, 'axis', None) is not None]
    assert len(blurs) == 1, [getattr(b, 'axis', None) for b in _effects('BlurSmear')]
    b = blurs[0]
    assert b.axis == (beam.dx, beam.dy) and b.length >= beam.length - 1e-6  # 빔 축을 따라, 빔 길이만큼
    assert not b.lines and not b.vlines and b.player is None                # 흰 가는 속도선·주인공 잔상 없음
    assert len(b.victims) == len(foes)                                       # 빔 위의 적이 번진다
    sil = []
    real = sprites.draw_silhouette
    sprites.draw_silhouette = lambda frame_set, idx, x, y, *a, **k: sil.append((x, y))
    try:
        b.time = b.life * 0.2
        with _Recorder() as r:
            b.draw()
    finally:
        sprites.draw_silhouette = real
    assert sil
    for frame, vx, vy, face in b.victims:                                   # 수평 빔: 적 그림자는 x 그대로, 위아래로만 벌어진다
        mine = [(x, y) for x, y in sil if abs(x - vx) < 1e-6]
        assert len({y for _, y in mine}) >= 5, mine
        assert min(y for _, y in mine) < vy - 20 and max(y for _, y in mine) > vy + 20
    glows = [row for row in r.log if row[0] == 'draw_image_added']
    ys = {row[3] for row in glows}
    assert max(ys) - min(ys) > 120                                           # 빛 띠도 빔 위아래로 벌어진다
    assert not [row for row in r.log if row[0] == 'draw_rect_color']        # 흰 속도선(사각형) 없음


def test_common_blur_keeps_its_old_horizontal_default():
    game_world.clear()
    b = effects.BlurSmear(100, 100, (255, 0, 0))
    assert b.axis is None and b.lines                                        # 다른 무기의 블러는 예전 그대로 (가로, 속도선 있음)


def _sheet():
    import json
    info = json.load(open(os.path.join(ROOT, 'assets', 'effects', 'ki-beam.json'), encoding='utf-8'))
    img = np.array(Image.open(os.path.join(ROOT, 'assets', 'effects', 'ki-beam.png')))
    return info, img


def test_baked_beam_tiles_have_even_thickness_and_join_without_gaps_or_overlap():
    info, img = _sheet()
    fw, fh = info['frameSize']
    px, py = info['pivot']
    full = info['beam_frames'].index('full0')
    tile = img[0:fh, full * fw:(full + 1) * fw, 3] > 0                       # 0번 방향 = 오른쪽 (수평)
    cols = [tuple(np.nonzero(tile[:, c])[0]) for c in range(fw) if tile[:, c].any()]
    assert len(set(cols)) == 1 and len(cols[0]) >= 20, set(cols)             # 어느 세로줄이나 같은 굵기 (일정한 일자)
    n = info['variants']
    for v in (3, n // 8, 5 * n // 16, n // 2 + 7):                           # 대각선: 타일 셋을 이어 붙이면 틈도 겹침도 없다
        a, b = info['steps'][v]
        cell = img[v * fh:(v + 1) * fh, full * fw:(full + 1) * fw, 3] > 0
        canvas = np.zeros((fh + 4 * abs(b) + 8, fw + 4 * abs(a) + 8), np.int32)
        ox, oy = 4 + 2 * abs(a), 4 + 2 * abs(b)
        for i in (-1, 0, 1):
            x0, y0 = ox + i * a, oy + i * b
            canvas[y0:y0 + fh, x0:x0 + fw] += cell
        assert canvas.max() == 1, v                                          # 겹치지 않는다
        L = math.hypot(a, b)
        dx, dy = a / L, b / L
        for s in np.linspace(-L * 0.9, L * 0.9, 40):                         # 가운데 타일 둘레의 심지 줄은 빈틈없이 칠해져 있다
            x, y = ox + px + dx * s, oy + py + dy * s
            assert canvas[int(y), int(x)] == 1, (v, s)


if __name__ == '__main__':
    import inspect
    names = [n for n, f in sorted(globals().items()) if n.startswith('test_') and inspect.isfunction(f)]
    failed = 0
    for n in names:
        try:
            globals()[n]()
            print('ok  ', n)
        except Exception as ex:                                              # noqa: BLE001
            failed += 1
            print('FAIL', n, type(ex).__name__, ex)
    print(f'{len(names) - failed}/{len(names)} 통과')
    sys.exit(1 if failed else 0)
