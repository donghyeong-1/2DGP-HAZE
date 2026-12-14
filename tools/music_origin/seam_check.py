"""반복 이음매(끝 -> 처음)와 끝 곡의 시작·끝을 파형으로 잰다 (Z1-fix, 2026-12-15).

구운 ogg를 풀어서(게임이 듣는 그대로):
- 딸깍: 이음매에서 이웃 표본 차이, 그리고 8kHz 위 5ms 에너지가 곡 안의 다른 자리들과 비교해 몇 번째로 큰지(백분위).
- 음량 턱: 이음매 앞 25ms와 뒤 25ms(첫 박 앞)의 RMS 차(dB), 곡 안 모든 자리의 같은 값 분포와 비교(백분위).
- 끝 곡: 첫 표본, 첫 2ms, 마지막 1초의 최고값.
그림: 이음매 앞뒤 ±150ms 파형과 끝 곡의 처음 0.2초·마지막 7초 (PNG).

사용: python tools/music_origin/seam_check.py [--dir assets/music_v3] [--png shots/review/Z1fix_seam.png]
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'music_v3'))
import dsp  # noqa: E402
from measure import load  # noqa: E402


def _rms_db(x):
    return 10 * np.log10((x ** 2).mean() + 1e-20)


def seam(x):
    """x: (2, L) 한 바퀴. 이음매 값과 곡 안의 분포에서의 백분위."""
    L = x.shape[1]
    y = np.concatenate([x[:, -int(0.3 * dsp.SR):], x[:, :int(0.3 * dsp.SR)]], axis=1)
    j = int(0.3 * dsp.SR)
    jump = float(np.abs(y[:, j] - y[:, j - 1]).max())
    diffs = np.abs(np.diff(x, axis=1)).max(axis=0)
    jump_pct = float((diffs < jump).mean() * 100)
    hi = dsp.hp(x.mean(axis=0), 8000)
    hi_w = np.concatenate([hi[-int(0.3 * dsp.SR):], hi[:int(0.3 * dsp.SR)]])
    w = int(0.005 * dsp.SR)
    e_seam = _rms_db(hi_w[j - w // 2:j + w // 2])
    k = L // w
    e_all = 10 * np.log10((hi[:k * w].reshape(k, w) ** 2).mean(axis=1) + 1e-20)
    hi_pct = float((e_all < e_seam).mean() * 100)
    n = int(0.025 * dsp.SR)                       # 파일은 첫 박 30ms 앞에서 시작한다: 첫 박의 때림을 빼고 이음매 앞뒤만
    step = _rms_db(y[:, j:j + n]) - _rms_db(y[:, j - n:j])
    m = x.mean(axis=0)
    pos = np.arange(n, L - n, int(0.05 * dsp.SR))
    cs = np.concatenate([[0], np.cumsum(m ** 2)])
    after = 10 * np.log10((cs[pos + n] - cs[pos]) / n + 1e-20)
    before = 10 * np.log10((cs[pos] - cs[pos - n]) / n + 1e-20)
    steps = np.abs(after - before)
    step_pct = float((steps < abs(step)).mean() * 100)
    return dict(jump=jump, jump_pct=jump_pct, hi_db=e_seam, hi_pct=hi_pct, step=step, step_pct=step_pct), y, j


def end_check(x):
    n = x.shape[1]
    return dict(first=float(np.abs(x[:, 0]).max()), first2ms=float(np.abs(x[:, :int(0.002 * dsp.SR)]).max()),
                last1s=float(dsp.peak_db(x[:, -int(dsp.SR):])), dur=n / dsp.SR)


def draw(panels, path, w=1400, ph=150):
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 13)
    except OSError:
        font = None
    img = Image.new('RGB', (w, ph * len(panels) + 10), (16, 14, 20))
    d = ImageDraw.Draw(img)
    for i, (title, y, mark) in enumerate(panels):
        top = i * ph + 5
        m = y.mean(axis=0) if y.ndim == 2 else y
        k = len(m)
        mid = top + ph // 2 + 8
        amp = (ph - 30) / 2
        d.line([(0, mid), (w, mid)], fill=(60, 60, 70))
        cols = np.array_split(np.arange(k), w)
        for xx, c in enumerate(cols):
            if len(c) == 0:
                continue
            lo, hi = m[c].min(), m[c].max()
            d.line([(xx, mid - int(hi * amp)), (xx, mid - int(lo * amp))], fill=(240, 170, 60))
        if mark is not None:
            xm = int(w * mark / k)
            d.line([(xm, top + 16), (xm, top + ph - 4)], fill=(120, 200, 255))
        d.text((6, top + 1), title, fill=(230, 230, 230), font=font)
    img.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'music_v3'))
    ap.add_argument('--png')
    a = ap.parse_args()
    panels = []
    print('| 파일 | 이음매 표본 뜀 (곡 안 백분위) | 8kHz 위 5ms (곡 안 백분위) | 앞뒤 25ms 음량 차 dB (곡 안 백분위) |')
    print('|---|---|---|---|')
    for name in ('origin_p1', 'origin_p2', 'origin_p3'):
        x = load(os.path.join(a.dir, name + '.ogg'))
        r, y, j = seam(x)
        print(f"| {name} | {r['jump']:.4f} ({r['jump_pct']:.0f}%) | {r['hi_db']:.1f}dB ({r['hi_pct']:.0f}%) | "
              f"{r['step']:+.2f} ({r['step_pct']:.0f}%) |")
        k = int(0.15 * dsp.SR)
        panels.append((f"{name} 이음매 (끝 150ms | 처음 150ms), 파란 선 = 이음매", y[:, j - k:j + k], k))
    x = load(os.path.join(a.dir, 'origin_end.ogg'))
    e = end_check(x)
    print(f"\norigin_end: {e['dur']:.2f}초, 첫 표본 {e['first']:.4f}, 첫 2ms 최고 {e['first2ms']:.4f}, 마지막 1초 최고 {e['last1s']:.1f}dBFS")
    panels.append(('origin_end 처음 0.2초 (첫 일격이 바로)', x[:, :int(0.2 * dsp.SR)], None))
    panels.append(('origin_end 마지막 7초 (잦아들어 무음)', x[:, -int(7 * dsp.SR):], None))
    if a.png:
        draw(panels, a.png)
        print('그림', a.png)


if __name__ == '__main__':
    main()
