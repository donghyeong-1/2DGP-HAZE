"""드럼이 묻히는지 대역별로 잰다 (Z1-fix, 2026-12-15). 사용자: "약한 곳 모두 수정".

곡을 다시 그려(굽지 않고) 페이즈마다 '드럼만 굽은 소리'와 '전체'를 같은 크기 비율로 꺼낸 뒤(마스터 EQ·리미터 앞),
킥·스네어가 칠 때마다 그 대역의 에너지를 비교한다.
- 킥 대역 50~100Hz, 친 뒤 80ms: 킥 역할 = 1페이즈 낮은 박동(pulse), 2페이즈 철문 북(drum)+박동, 3페이즈 킥
- 스네어 대역 180~250Hz와 2~5kHz, 친 뒤 60ms: 2·4박 역할 = 2페이즈 모루(anvil), 3페이즈 스네어. 1페이즈는 2·4박이 없다.
값: 드럼/나머지 dB (나머지 = 전체 - 드럼, 잔향·메아리 포함). 친 순간들의 중앙값과 아래 10%.
  클수록 드럼이 그 대역을 차지한다. 기준: 킥 +6dB, 스네어 +3dB 이상이면 묻히지 않는다고 본다.

사용: python tools/music_origin/drums_check.py [--v1] [--who] [--json OUT.json]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'music_v3'))
sys.path.insert(0, HERE)
import dsp  # noqa: E402
import materials  # noqa: E402
import origin_song  # noqa: E402

CHECKS = (('킥 50-100Hz', 'kick', 50, 100, 0.08, 6.0), ('스네어 180-250Hz', 'snare', 180, 250, 0.06, 3.0),
          ('스네어 2-5kHz', 'snare', 2000, 5000, 0.06, 3.0))


def ratios(drum, full, times, lo, hi, win):
    d = origin_song.band_split(drum.astype(np.float64), lo, hi)
    f = origin_song.band_split(full.astype(np.float64), lo, hi)
    r = f - d
    L = d.shape[1]
    n = int(win * dsp.SR)
    out = []
    for t in times:
        i = int(round(t * dsp.SR))
        idx = (np.arange(n) + i) % L
        ed = (d[:, idx] ** 2).sum()
        er = (r[:, idx] ** 2).sum()
        out.append(10 * np.log10((ed + 1e-12) / (er + 1e-12)))
    return np.array(out)


def run(v1, who=False):
    materials.ensure_all()
    contrib = {}
    if who:
        def probe(ph, name, y, _s=[None]):
            sng = _s[0]
            for label, key, lo, hi, win, goal in CHECKS:
                times = sng.sc_times(key, ph)
                if not times or name in origin_song.DRUM_TRACKS:
                    continue
                b = origin_song.band_split(y, lo, hi)
                n = int(win * dsp.SR)
                e = 0.0
                for t in times:
                    idx = (np.arange(n) + int(round(t * dsp.SR))) % y.shape[1]
                    e += (b[:, idx] ** 2).sum()
                contrib.setdefault(f'{ph}|{label}', {})[name] = e
        orig_build = origin_song.build

        def build(v1=False):
            sng = orig_build(v1)
            probe.__defaults__[0][0] = sng
            sng.probe = probe
            return sng
        origin_song.build = build
    s, _ = origin_song.render(v1, keep_buses=True)
    res = {}
    for ph in (1, 2, 3):
        b = s.buses[ph]
        for label, key, lo, hi, win, goal in CHECKS:
            times = s.sc_times(key, ph)
            if not times:
                continue
            r = ratios(b['drum'], b['full'], times, lo, hi, win)
            if ph == 2 and lo == 180:
                continue                       # 2페이즈의 2·4박은 모루(1.5kHz 위): 이 대역에 소리가 없어 잴 것이 없다
            res[f'{ph}|{label}'] = dict(phase=ph, label=label, hits=len(r), median=float(np.median(r)),
                                        p10=float(np.percentile(r, 10)), goal=goal)
            c = contrib.get(f'{ph}|{label}')
            if c:
                tot = sum(c.values()) + 1e-20
                res[f'{ph}|{label}']['who'] = [(k, round(100 * v / tot, 1)) for k, v in sorted(c.items(), key=lambda kv: -kv[1])[:4]]
    return res


def table(res):
    lines = ['| 페이즈 | 대역 | 친 수 | 드럼/나머지 중앙값 dB | 아래 10% dB | 기준 | 겹치는 악기 (마른 소리 몫) |',
             '|---|---|---|---|---|---|---|']
    for k, v in res.items():
        ok = '묻히지 않음' if v['p10'] >= v['goal'] else ('중앙값만 넘음' if v['median'] >= v['goal'] else '묻힘')
        who = ', '.join(f'{k} {p:.0f}%' for k, p in v.get('who', []))
        lines.append(f"| {v['phase']} | {v['label']} | {v['hits']} | {v['median']:+.1f} | {v['p10']:+.1f} | +{v['goal']:.0f} ({ok}) | {who} |")
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--v1', action='store_true')
    ap.add_argument('--json')
    ap.add_argument('--who', action='store_true', help='드럼이 아닌 트랙 중 그 대역을 덮는 것 (느리다)')
    a = ap.parse_args()
    res = run(a.v1, a.who)
    print(table(res))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
