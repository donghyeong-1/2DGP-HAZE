"""H6 쌍권총 궁극기 마지막 발사(기탄포): 총구 블러 + 빛줄기 위아래로 공간이 찢어짐 + 효과음 (2026-11-29). 창 없이: python tests/test_pistol_h6.py

사용자: "권총 궁극기 마지막 발사시 총구에서 블러효과 나오고, 빛줄기 위 아래로 공간이 찢어지는 블러효과적용 + 효과음"
- 총구 블러: 쏘는 순간 총구에서 큰 블러(BlurSmear, 쌍권총 다른 발사의 총구 블러보다 크게, 쏜 방향으로). 흰 가는 속도선 없음.
- 찢기: postfx.tear가 빔 축을 따라 화면을 위아래로 벌린다(빔 위쪽은 위로, 아래쪽은 아래로, 대각 빔이면 축에 수직으로).
  틈 가장자리는 색이 갈라진다(빨강이 더, 파랑이 덜 벌어진다). 짧게 벌어졌다가 닫힌다. 번쩍임 줄이기면 없다.
- 소리: v5의 ult_ki_lance를 다시 설계(총구 폭발 + 낮게 찢어지는 굉음 + 고역 지직, 0.85~0.98초). 예전 묶음은 shot_critical 그대로.
"""
import math
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_combat as tc  # noqa: E402
import test_ultimate as tu  # noqa: E402
from test_pistol_h5 import _effects, _until_beam  # noqa: E402
from test_ui_skin import _Recorder  # noqa: E402

ROOT = os.path.join(HERE, '..')


def _fire(aim, gaps=(400,)):
    import postfx
    postfx.clear()
    return _until_beam(aim, gaps)


def _muzzle_blurs():
    return [b for b in _effects('BlurSmear') if getattr(b, 'along', None) is not None]


def test_lance_fires_a_big_muzzle_blur_along_the_shot():
    for aim in ((400, 0), (400, 300)):
        room, p, foes, u, beam = _fire(aim)
        blurs = _muzzle_blurs()
        assert len(blurs) == 1, [type(b).__name__ for b in _effects('BlurSmear')]
        b = blurs[0]
        assert math.hypot(b.x - beam.x, b.y - beam.y) < 1e-6                     # 총구에서
        assert b.along == (beam.dx, beam.dy)                                    # 쏜 방향으로 번진다
        life, reach = config.PISTOL_ULT_LANCE_MUZZLE_BLUR
        assert (b.life, b.reach) == (life, reach)
        assert reach > config.PISTOL_RAIL_BLUR[1] and reach > config.PISTOL_ULT_BLUR[1]   # 다른 발사의 총구 블러보다 크게
        assert life >= config.PISTOL_RAIL_BLUR[0]
        assert b.axis is None and not b.lines and not b.vlines and b.player is None  # 흰 속도선·주인공 잔상 없음
        assert len(_effects('MuzzleFlash')) >= 2                                # 총구 섬광과 함께
        with _Recorder() as r:
            b.time = b.life * 0.3
            b.draw()
        glows = [row for row in r.log if row[0] == 'draw_image_added']
        assert glows and not [row for row in r.log if row[0] == 'draw_rect_color']
        pts = np.array([(row[2] - b.x, row[3] + 128 - b.y) for row in glows], float)   # 빛 조각의 가운데 (bloom_256)
        along = pts @ np.array([beam.dx, beam.dy])
        assert along.max() > reach * 0.6 and along.max() > -along.min() * 1.5    # 총구에서 앞쪽으로 더 길게 나온다


def _tear_case(aim):
    import camera
    import postfx
    room, p, foes, u, beam = _fire(aim)
    st = postfx.tear_state()
    assert st is not None, '기탄포를 쏘는 순간 공간 찢기가 걸려야 한다'
    sx, sy = camera.to_screen(beam.x, beam.y)
    ox, oy = effects.shake_offset()
    assert math.hypot(st['x'] - (sx + ox), st['y'] - (sy + oy)) < 1e-6            # 빔이 화면에 그려지는 자리에서
    assert abs(st['dx'] - beam.dx) < 1e-9 and abs(st['dy'] - beam.dy) < 1e-9     # 빔 축 방향으로
    assert st['length'] >= beam.length - 1e-6
    return beam, st


def test_tear_pushes_the_screen_away_from_the_beam_axis_on_both_sides():
    import postfx
    for aim in ((400, 0), (400, 300), (-400, 250)):
        beam, st = _tear_case(aim)
        x0, y0, dx, dy = st['x'], st['y'], st['dx'], st['dy']
        nx, ny = -dy, dx
        t0 = st['start']
        peak = t0 + 0.06
        for side in (1, -1):
            for r_ in (60.0, 140.0):
                px, py = x0 + dx * 300 + nx * side * r_, y0 + dy * 300 + ny * side * r_
                tx, ty = postfx.tear_sample(px, py, 1, now=peak)
                ox_, oy_ = tx - px, ty - py
                shift = math.hypot(ox_, oy_)
                assert shift > 4.0, (aim, side, r_, shift)                         # 벌어진다
                assert abs(ox_ * dx + oy_ * dy) < 1e-6 * max(1.0, shift)            # 축에 수직으로만
                s_new = (tx - x0) * nx + (ty - y0) * ny
                assert side * s_new < r_ - 4.0 and side * s_new >= 0.0             # 축 쪽 그림을 가져온다 = 그림이 축에서 멀어진다
        near = postfx.tear_sample(x0 + dx * 300 + nx * 60, y0 + dy * 300 + ny * 60, 1, now=peak)
        far = postfx.tear_sample(x0 + dx * 300 + nx * 700, y0 + dy * 300 + ny * 700, 1, now=peak)
        d_near = math.hypot(near[0] - (x0 + dx * 300 + nx * 60), near[1] - (y0 + dy * 300 + ny * 60))
        d_far = math.hypot(far[0] - (x0 + dx * 300 + nx * 700), far[1] - (y0 + dy * 300 + ny * 700))
        assert d_far < d_near * 0.3                                                # 축에서 멀어질수록 약하다
        back = (x0 - dx * 200 + nx * 60, y0 - dy * 200 + ny * 60)                   # 총구 뒤(주인공 쪽)는 찢지 않는다
        assert postfx.tear_sample(*back, 1, now=peak) == back
        edge = (x0 + dx * 300 + nx * 34, y0 + dy * 300 + ny * 34)                   # 틈 가장자리: 빨강이 더, 파랑이 덜 벌어진다
        r_s = postfx.tear_sample(*edge, 0, now=peak)
        b_s = postfx.tear_sample(*edge, 2, now=peak)
        sr = (r_s[0] - x0) * nx + (r_s[1] - y0) * ny
        sb = (b_s[0] - x0) * nx + (b_s[1] - y0) * ny
        assert sb - sr > 3.0, (sr, sb)


def test_tear_opens_fast_then_closes_soon():
    import postfx
    beam, st = _tear_case((400, 0))
    t0 = st['start']
    life = config.PISTOL_ULT_TEAR[0]
    assert 0.15 <= life <= 0.3
    pt = (st['x'] + 300, st['y'] + 80)

    def shift(t):
        tx, ty = postfx.tear_sample(*pt, 1, now=t0 + t)
        return math.hypot(tx - pt[0], ty - pt[1])
    s = [shift(t) for t in (0.0, 0.02, 0.05, life * 0.5, life * 0.85, life + 0.01)]
    assert s[2] > s[0] and s[2] >= max(s) * 0.9, s                                # 빠르게 벌어진다
    assert s[3] < s[2] and s[4] < s[3] and s[5] == 0.0, s                         # 그리고 닫힌다
    assert postfx.tear_state(now=t0 + life + 0.01) is None


def test_reduce_flash_and_other_effects_do_not_tear():
    import options
    import postfx
    postfx.clear()
    postfx.pulse(500, 500)                                                        # 다른 무기의 굴절은 찢지 않는다 (기본값 그대로)
    assert postfx.tear_state() is None
    postfx.clear()
    old = options.reduce_flash
    options.reduce_flash = True
    try:
        room, p, foes, u, beam = _until_beam((400, 0))
        assert postfx.tear_state() is None and not _muzzle_blurs()               # 번쩍임 줄이기: 찢기·총구 블러 없음
    finally:
        options.reduce_flash = old
        postfx.clear()
    b = effects.BlurSmear(100, 100, (255, 0, 0))
    assert b.along is None and b.axis is None and b.lines                         # 공통 블러 기본값 그대로


def _wav(name):
    with wave.open(os.path.join(ROOT, 'assets', 'sfx_v5', name + '.wav')) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768.0
    return x, sr


def _band(x, sr, lo, hi):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1.0 / sr)
    f[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(f, len(x))


def test_lance_sound_is_redesigned_with_a_low_rip_and_high_crackle():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from sfx_v5 import SOUNDS
    spec = SOUNDS['ult_ki_lance']
    assert 0.85 <= spec['sec'] <= 0.98, spec['sec']
    assert '찢' in spec['note']
    x, sr = _wav('ult_ki_lance')
    assert 0.85 <= len(x) / sr <= 0.98 + 0.01
    for old in ('v1', 'v4'):                                                      # 예전 묶음에는 없다 (shot_critical 그대로)
        assert not os.path.exists(os.path.join(ROOT, 'assets', 'sfx_' + old, 'ult_ki_lance.wav'))
    a, b = int(0.15 * sr), int(0.55 * sr)
    low = _band(x, sr, 25, 160)
    hi = _band(x, sr, 4000, 16000)
    peak = np.abs(x).max()
    assert np.sqrt(np.mean(low[a:b] ** 2)) > 0.12 * peak                           # 낮게 찢어지는 굉음이 이어진다
    h = hi[a:b]
    kurt = np.mean(h ** 4) / (np.mean(h ** 2) ** 2 + 1e-12)
    assert np.sqrt(np.mean(h ** 2)) > 0.03 * peak and kurt > 6.0, kurt            # 고역 지직 (튀는 알갱이)
    tail = x[int(0.6 * sr):]
    assert np.abs(tail).max() > 0.02 * peak                                       # 0.6초 넘어서도 찢긴 틈이 닫히는 꼬리


def test_lance_sound_plays_on_the_fire_frame():
    import assets
    from test_sfx_k2 import Heard
    with Heard('v5') as h:
        room, p, foes, u, beam = _fire((400, 0))
        assert 'ult_ki_lance' in h.names[-3:], h.names[-6:]                      # 빔이 나온 그 프레임에
    with Heard('v1') as h:
        room, p, foes, u, beam = _fire((400, 0))
        assert 'shot_critical' in h.names[-3:] and 'ult_ki_lance' not in h.names, h.names[-6:]
    assert assets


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
