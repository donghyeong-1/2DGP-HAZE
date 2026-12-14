"""Z2 (2026-12-14) N-00 싸움을 소리로 섞어 본다: 봇 대결 기록(tools/z2_timeline.py의 json, 소리마다 (시각, 파일))을
SDL_mixer처럼 섞는다 = 파일마다 게임의 크기(options.volume(SFX_VOLUME x sfx_gain) / 128)를 곱해 더하고 ±1에서 잘린다.

- '전' 기록(Z2_timeline_before.json)은 그때 부르던 이름 그대로, N-00 소리는 예전 합성판(assets/sfx_v6_s5)으로 섞는다.
- '후' 기록은 지금 assets/sfx_v6로 섞는다. 배경음악은 넣지 않는다(Z1 작업, 음악 크기는 MUSIC_VOLUME 44/128로 효과음보다 작다).
- 후 기록은 게임과 같은 덕킹(assets.duck, config.SFX_DUCK·SFX_DUCKED)을 시각 순서대로 다시 계산해 곱한다.
- 내놓는 것: 판마다 전체 최대(dBFS), 잘린 표본 수, 3페이즈 최대, 가장 큰 0.5초 창(시각과 그때 난 소리), N-00 소리만 섞은 최대.
- Z2-fix(12/15) --fix: 게임의 여유 맞추기(assets.Headroom, config.SFX_HEADROOM)를 시각 순서대로 다시 계산해 채널 배율을 곱한다
  (앞 소리의 채널을 줄인 때부터 그 소리의 남은 부분에). --nofix는 그것을 끈 '전'. 일반 방 기록은 tools/z2/room_timeline.py.

  python tools/z2/mixdown.py shots/review/Z2_timeline_after.json [--old] [--wav <판 하나를 wav로>]
"""
import argparse
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import config  # noqa: E402
import assets  # noqa: E402
import options  # noqa: E402
import sfx_metrics as M  # noqa: E402

R = 44100
OLD = os.path.join(ROOT, 'assets', 'sfx_v6_s5')
N00 = ('origin_', 'n1_', 'n2_', 'z2_')
_wav = {}


def base(f):
    return re.sub(r'_v\d$', '', f)


def load(f, old):
    key = (f, old)
    if key not in _wav:
        p = os.path.join(OLD, f + '.wav') if old and os.path.exists(os.path.join(OLD, f + '.wav')) else None
        if p:
            g = config.SFX_V6_LEVEL                                            # assets.sfx_gain의 v6s5 갈래와 같다
        else:
            p = assets.sfx_path(f, 'v6')
            g = assets.sfx_gain(base(f), 'v6')
        x, rate = M.read_wav(p)
        assert rate == R, (p, rate)
        vol = options.volume(config.SFX_VOLUME * g, options.VOLUME_DEFAULT) / 128.0
        _wav[key] = np.asarray(x, float) * vol
    return _wav[key]


FIX = [False]
ROOM = [None]        # Z2-fix: 다른 여유 맞추기로 섞을 때 (Headroom 클래스, 덜 중요한가 함수). None이면 assets 지금 것
QUANT = [0]          # Z2-fix: SDL_mixer처럼 소리 시작과 채널 크기 바꿈을 이 표본 묶음(1024)의 경계로 미룬다 (0이면 부른 표본 그대로)


def mix(run, old=False, keep=lambda n: True):
    plays = sorted((p[0], p[1]) for p in run['plays'])
    end = max(t for t, _ in plays) + 3.0
    buf = np.zeros(int(end * R) + 1)
    assets._duck.clear()
    room = ROOM[0][0]() if ROOM[0] else assets.Headroom()
    low_of = ROOM[0][1] if ROOM[0] else assets.headroom_low
    entries = []
    for t, f in plays:
        g = 1.0 if old else assets.duck(base(f), t)                           # Z2 덕킹: 게임과 같은 함수 (예전 판에는 없었다)
        x = (load(f, old) * g).astype(np.float32)
        e = dict(t=t, f=f, x=x, hist=[(t, 1.0)])
        if FIX[0]:
            gain, changes = room.start(t, x, low_of(base(f)), name=base(f))
            e['hist'] = [(t, gain)]
            room.live[-1]['ref'] = e
            for le, ng in changes:
                le['ref']['hist'].append((t, ng))
        entries.append(e)
    Q = QUANT[0]
    ph = (sum(map(ord, str(run.get('seed', 0)))) * 389) % max(Q, 1)        # 묶음 경계의 위상(판마다 다르게)

    def at(t):                                     # 부른 시각 -> 믹서가 실제로 내는 표본
        i = int(t * R)
        return ((i + ph) // Q + 1) * Q - ph if Q else i
    for e in entries:
        if not keep(base(e['f'])):
            continue
        i0, x, hist = at(e['t']), e['x'], e['hist'] + [(e['t'] + len(e['x']) / R + 1, None)]
        for (ta, ga), (tb, _) in zip(hist, hist[1:]):
            a, b = max(0, at(ta) - i0), min(len(x), at(tb) - i0)
            if b > a:
                j = i0 + a
                seg = x[a:b] * ga
                buf[j:j + len(seg)] += seg[:len(buf) - j]
    return buf


def db(v):
    return 20 * np.log10(max(v, 1e-9))


def report(run, old=False):
    buf = mix(run, old)
    p3 = run['phase_t'].get('3', run['phase_t'].get(3))
    w = int(0.5 * R)
    k = len(buf) // w
    peaks = np.abs(buf[:k * w]).reshape(k, w).max(axis=1)
    j = int(np.argmax(peaks))
    t0 = j * 0.5
    near = sorted({base(p[1]) for p in run['plays'] if t0 - 1.0 <= p[0] <= t0 + 0.5})
    n00 = mix(run, old, lambda n: n.startswith(N00))
    i3 = int(p3 * R) if p3 is not None else 0
    c = np.concatenate(([0.0], np.cumsum(buf ** 2)))
    rms = np.sqrt(np.maximum(0.0, (c[w:] - c[:-w]) / w)) if len(buf) > w else np.array([0.0])
    return dict(seed=run['seed'], peak_db=round(db(np.abs(buf).max()), 2), clipped=int((np.abs(buf) > 1.0).sum()),
                p3_peak_db=round(db(np.abs(buf[i3:]).max()), 2), n00_peak_db=round(db(np.abs(n00).max()), 2),
                loudest_t=t0, loudest_sounds=near, loud_rms_db=round(db(rms.max()), 2)), buf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('timeline')
    ap.add_argument('--old', action='store_true', help='N-00 소리를 예전 합성판(assets/sfx_v6_s5)으로')
    ap.add_argument('--wav', help='첫 판을 섞은 wav로 남긴다(잘리기 전 값을 -1~1로 자름)')
    ap.add_argument('--json')
    ap.add_argument('--fix', action='store_true', help='Z2-fix 여유 맞추기(assets.Headroom)를 켠 섞음')
    ap.add_argument('--quant', type=int, default=0, help='소리 시작을 이 표본 묶음 경계로 미룬다 (SDL_mixer 1024)')
    a = ap.parse_args()
    FIX[0] = a.fix
    QUANT[0] = a.quant
    with open(a.timeline, encoding='utf-8') as fh:
        runs = json.load(fh)['runs']
    out = []
    for i, r in enumerate(runs):
        rep, buf = report(r, a.old)
        rep['fix'] = a.fix
        rep['quant'] = a.quant
        out.append(rep)
        print(f"시드 {rep['seed']}: 최대 {rep['peak_db']:+.2f}dBFS 잘림 {rep['clipped']}표본, 3페이즈 최대 {rep['p3_peak_db']:+.2f}, "
              f"N-00만 {rep['n00_peak_db']:+.2f}, 가장 큰 0.5초 RMS {rep['loud_rms_db']:+.2f} / 최대 창 {rep['loudest_t']}초 "
              f"{rep['loudest_sounds']}", flush=True)
        if a.wav and i == 0:
            import make_sfx_v6 as G
            G.write_wav(a.wav, np.clip(buf, -1.0, 1.0))
    if a.json:
        with open(a.json, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
