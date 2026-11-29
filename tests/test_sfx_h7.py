"""사슬 펼침·끌어옴 소리를 공중 사슬(H7)에 맞게 (2026-11-29, 지휘 쪽 지시). 창 없이: python tests/test_sfx_h7.py

H7에서 사슬 지상 차징(spread)의 두 줄이 땅을 기지 않고 손(가슴 높이)에서 양옆 공중으로 날아가게 됐다. 그런데 펼침 소리
chain_spread는 H4 때 '바닥에 내리꽂는 쿵 + 두 줄이 바닥을 긁음'으로 만든 소리라 화면과 맞지 않는다.
- chain_spread: 바닥 쿵·긁힘이 없고(저음 비율이 작다) 공중을 가르는 밝은 소리(밝기가 채찍 휘두르기 근처)이며,
  처음 0.12초 안에 가장 크고(빠른 휙) 날아가 멀어질수록 작아진다. 0.31초(사거리 끝까지 날아간 때) 근처에 두 끝이 멈추는 작은 소리.
- chain_reel_in: 바닥 긁힘 대신 감겨 오는 공기 소리 - 다가올수록(0.02 -> 0.26초) 밝아진다.
- 둘 다 v5에만 있고(예전 묶음은 예전 소리), 생성기 목록의 설계 설명에 '긁'이 없다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'src'))

import numpy as np  # noqa: E402

import sfx_metrics as M  # noqa: E402

V5 = os.path.join(ROOT, 'assets', 'sfx_v5')


def _wav(name):
    return M.read_wav(os.path.join(V5, name + '.wav'))[0]


def _window(x, a, b):
    return x[int(a * M.RATE):int(b * M.RATE)]


def _rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-12)


def _centroid(x):
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    f = np.fft.rfftfreq(len(x), 1 / M.RATE)
    return float((spec * f).sum() / (spec.sum() + 1e-12))


def test_spread_has_no_ground_thump_or_scrape():
    m = M.measure_file(os.path.join(V5, 'chain_spread.wav'))
    assert m['low'] < 0.06, m                                             # 땅 길(H4)은 0.27 (내리꽂는 쿵 + 바닥 긁힘의 낮은 웅)
    assert m['centroid'] > 2600, m                                        # 공중을 가르는 밝은 소리 (H4 1697Hz, 채찍 휘두르기 3287Hz)


def test_spread_is_a_fast_whoosh_that_flies_away():
    x = _wav('chain_spread')
    early, late = _rms(_window(x, 0.0, 0.12)), _rms(_window(x, 0.20, 0.30))
    assert early > late * 1.8, (early, late)                              # 빠른 휙 -> 멀어지며 작아진다
    stop, before = _rms(_window(x, 0.30, 0.345)), _rms(_window(x, 0.26, 0.30))
    assert stop > before, (stop, before)                                  # 0.31초 두 끝이 다 뻗어 멈추는 작은 소리


def test_reel_in_brightens_as_it_comes_close():
    x = _wav('chain_reel_in')
    far, near = _centroid(_window(x, 0.03, 0.11)), _centroid(_window(x, 0.17, 0.25))
    assert near > far * 1.1, (far, near)                                  # 공중으로 감겨 다가오는 소리
    m = M.measure_file(os.path.join(V5, 'chain_reel_in.wav'))
    assert m['low'] < 0.08, m


def test_design_notes_say_air_not_ground():
    import sfx_v5
    for name in ('chain_spread', 'chain_reel_in'):
        s = sfx_v5.SOUNDS[name]
        assert '긁' not in s['technique'] and '바닥' not in s['technique'], (name, s['technique'])
        assert '공중' in s['technique'] or '공기' in s['technique'], name


def test_old_sets_keep_old_sounds():
    for folder in ('sfx_v1', 'sfx_v2', 'sfx_v3', 'sfx_v4'):
        for name in ('chain_spread', 'chain_reel_in'):
            assert not os.path.exists(os.path.join(ROOT, 'assets', folder, name + '.wav')), (folder, name)


if __name__ == '__main__':
    import inspect
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and inspect.isfunction(fn):
            try:
                fn()
                print('ok  ', name)
            except Exception as ex:                                       # noqa: BLE001
                fails += 1
                print('FAIL', name, type(ex).__name__, ex)
    print('fail', fails)
    sys.exit(1 if fails else 0)
