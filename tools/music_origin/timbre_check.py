"""선율·화음 악기의 음색이 몇 마디째 그대로 가는지 잰다 (Z1-fix, 2026-12-15).

make_music_origin.py --stems DIR로 꺼낸 트랙별 wav에서, 4마디 덩어리마다
- 밝기: 스펙트럼 무게중심(Hz)
- 거칢: 1~6kHz의 스펙트럼 평탄도(0 = 맑은 배음만, 1 = 잡음) — 활 긁힘·쇠 울림이 얹히면 오른다
를 구하고, 이웃 덩어리와 둘 다 5% 넘게 다르지 않은 '같은 음색' 구간이 가장 길게 몇 마디 이어지는지 센다.
(선율이 바뀌어도 무게중심은 움직이니 밝기만으로는 '같은 음색'을 다 가리지 못한다: 거칢을 함께 본다.)

사용: python tools/music_origin/timbre_check.py DIR [이름 ...]
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'music_v3'))
import dsp  # noqa: E402

BAR = 60 / 128 * 4


def blocks(x, bars=4):
    m = x.mean(axis=1) if x.ndim == 2 else x
    n = int(bars * BAR * dsp.SR)
    out = []
    for i in range(len(m) // n):
        seg = m[i * n:(i + 1) * n]
        if np.sqrt((seg ** 2).mean()) < 1e-4:
            out.append(None)
            continue
        win = 8192
        S = np.zeros(win // 2 + 1)
        for j in range(0, len(seg) - win, win // 2):
            S += np.abs(np.fft.rfft(seg[j:j + win] * np.hanning(win))) ** 2
        f = np.fft.rfftfreq(win, 1 / dsp.SR)
        cen = float((S * f).sum() / (S.sum() + 1e-20))
        band = S[(f >= 1000) & (f <= 6000)] + 1e-20
        flat = float(np.exp(np.log(band).mean()) / band.mean())
        out.append((cen, flat))
    return out


def longest_same(bl, tol=0.05, bars=4):
    best = run = 0
    prev = None
    for b in bl:
        if b is None:
            prev, run = None, 0
            continue
        if prev is not None and abs(b[0] / prev[0] - 1) < tol and abs(b[1] / max(prev[1], 1e-9) - 1) < tol:
            run += bars
        else:
            run = bars
        best = max(best, run)
        prev = b
    return best


def main():
    import soundfile as sf
    d = sys.argv[1]
    names = sys.argv[2:] or ('cello', 'brass', 'choir', 'bowl', 'choir_hi', 'lead', 'strings')
    print('| 트랙 | 소리 나는 4마디 덩어리 | 밝기 Hz (최소~최대) | 거칢 (최소~최대) | 같은 음색이 가장 길게 |')
    print('|---|---|---|---|---|')
    for nm in names:
        p = os.path.join(d, nm + '.wav')
        if not os.path.exists(p):
            continue
        x, _ = sf.read(p)
        bl = blocks(x)
        on = [b for b in bl if b]
        if not on:
            continue
        c = [b[0] for b in on]
        fl = [b[1] for b in on]
        print(f'| {nm} | {len(on)} | {min(c):.0f}~{max(c):.0f} | {min(fl):.3f}~{max(fl):.3f} | {longest_same(bl)}마디 |')


if __name__ == '__main__':
    main()
