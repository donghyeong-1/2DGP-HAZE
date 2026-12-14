"""N-00 곡을 효과음과 함께 섞어 넘치는지 본다 (Z1-fix, 2026-12-15).

Z2의 봇 대결 기록(shots/review/Z2_timeline_after.json: 소리마다 (시각, 파일), 페이즈가 바뀐 시각)을 tools/z2/mixdown.py로
게임처럼 섞고(효과음 크기·덕킹 같음), 그 위에 배경음악을 게임 크기(MUSIC_VOLUME)로 더한다:
1페이즈 0초부터, 2·3페이즈는 바뀐 시각에 같은 자리에서, 쓰러지면 끝 곡. 음악 낮추기(music_dip)는 넣지 않았다(더 엄격하게).
음량 단계는 기본(8)과 최대(10) 둘 다. 값: 최대(dBFS), ±1을 넘어 잘리는 표본 수, 가장 큰 0.5초 RMS.

사용: python tools/music_origin/with_sfx.py [--dir assets/music_v3] [--timeline shots/review/Z2_timeline_after.json]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'z2'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'music_v3'))
import mixdown  # noqa: E402  (src·tools 경로도 이것이 넣는다)
import config  # noqa: E402
import options  # noqa: E402
from measure import load  # noqa: E402

R = mixdown.R


def music_track(d, run, n):
    x = {k: load(os.path.join(d, k + '.ogg')) for k in ('origin_p1', 'origin_p2', 'origin_p3', 'origin_end')}
    L = x['origin_p1'].shape[1]
    t2, t3 = (float(run['phase_t'][k]) for k in ('2', '3'))
    out = np.zeros((2, n))
    for name, a, b in (('origin_p1', 0.0, t2), ('origin_p2', t2, t3), ('origin_p3', t3, float(run['time']))):
        i, j = int(a * R), min(n, int(b * R))
        idx = np.arange(i, j) % L                                   # 같은 자리 (곡은 0초에 처음부터)
        out[:, i:j] = x[name][:, idx]
    e = x['origin_end']
    i = int(float(run['time']) * R)
    m = min(e.shape[1], n - i)
    if m > 0:
        out[:, i:i + m] = e[:, :m]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=os.path.join(ROOT, 'assets', 'music_v3'))
    ap.add_argument('--timeline', default=os.path.join(ROOT, 'shots', 'review', 'Z2_timeline_after.json'))
    a = ap.parse_args()
    with open(a.timeline, encoding='utf-8') as fh:
        runs = json.load(fh)['runs']
    print('| 시드 | 음량 단계 | 효과음만 최대 dBFS | 효과음만 잘린 표본 | + 음악 최대 dBFS | 잘린 표본 | 가장 큰 0.5초 RMS dB | 음악만 최대 |')
    print('|---|---|---|---|---|---|---|---|')
    for lvl in (options.VOLUME_DEFAULT, options.VOLUME_MAX):
        for r in runs:
            mixdown._wav.clear()
            real = options.VOLUME_DEFAULT
            sfx = mixdown.mix(r) * (options.volume(config.SFX_VOLUME, lvl) / max(1, options.volume(config.SFX_VOLUME, real)))
            n = len(sfx) + int(25 * R)
            sfx = np.concatenate([sfx, np.zeros(n - len(sfx))])
            mus = music_track(a.dir, r, n) * options.volume(config.MUSIC_VOLUME, lvl) / 128.0
            tot = mus + sfx[None, :]
            w = int(0.5 * R)
            m = (tot ** 2).mean(axis=0)
            c = np.concatenate([[0.0], np.cumsum(m)])
            rms = np.sqrt((c[w:] - c[:-w]) / w).max()
            print(f"| {r['seed']} | {lvl} | {mixdown.db(np.abs(sfx).max()):+.2f} | {int((np.abs(sfx) > 1.0).sum())} | {mixdown.db(np.abs(tot).max()):+.2f} | "
                  f"{int((np.abs(tot) > 1.0).sum())} | {mixdown.db(rms):+.2f} | {mixdown.db(np.abs(mus).max()):+.2f} |", flush=True)


if __name__ == '__main__':
    main()
