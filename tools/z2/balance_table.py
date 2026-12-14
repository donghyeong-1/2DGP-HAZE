"""Z2-fix (2026-12-15) 넘침을 막은 뒤 소리끼리의 상대 크기 표 (전: 여유 맞추기 없음 / 후: assets.Headroom).

지휘(12/15): "줄인 뒤 주인공 타격 소리와 적 소리의 상대 크기 표를 전·후로 낸다. 음악과의 균형(설정 기본값 8/8)도 같은 표에."
- 소리 크기 = 파일의 가장 큰 50ms RMS(dBFS) x 게임 크기(options.volume(SFX_VOLUME x sfx_gain x 덕킹, 8)/128) x 시작할 때 채널 배율.
  종류마다 낸 횟수 전체의 가운데값. '주인공 명중과의 차이'는 그 가운데값끼리의 차.
- 음악 = 곡의 400ms RMS 가운데값 x 음악 크기(options.volume(MUSIC_VOLUME, 8)/128). 효과음과 같은 단위(dBFS)로 견준다.
- 판 전체 최대: tools/z2/mixdown.py와 같은 섞음(전/후).

  python tools/z2/balance_table.py shots/review/Z2_timeline_after.json shots/review/Z2fix_rooms_before.json --md shots/review/Z2fix_balance.md
  (--n00-music <폴더>: N-00 곡이 아직 이 브랜치에 없을 때 Z1 판을 꺼내 둔 곳)
"""
import argparse
import collections
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import mixdown as MX  # noqa: E402
import assets  # noqa: E402
import config  # noqa: E402
import options  # noqa: E402

CATS = [('주인공 명중', ('impact_', 'chain_crack', 'chain_latch', 'punch_', 'exec_', 'ult_hit')),
        ('주인공 휘두름·발사', ('swing', 'shot', 'chain_swing', 'chain_sweep', 'chain_cinch', 'pistol_', 'throw', 'gauntlet_', 'b1_')),
        ('맞는 쪽 재질', ('hit_', 'hit', 'z2_hurt', 'origin_guard_block')),
        ('강조·구슬·처치', ('accent_', 'mark_', 'kill_streak_', 'orb_', 'absorb_', 'zone_', 'overload', 'stun_end', 'enemy_die')),
        ('적 예고·공격', ('windup_', 'warn_', 'ark_', 'drone_')),
        ('N-00', ('origin_', 'n1_', 'n2_', 'z2_')),
        ('발소리·움직임', ('step', 'land', 'jump', 'dash'))]
MUSIC = ('combat', 'origin_p1', 'origin_p3', 'ark')


def cat_of(b):
    for name, pre in CATS:
        if b.startswith(pre):
            return name
    return '그 밖'


def levels(runs, fix):
    """종류 -> [(시작 크기 dBFS)] 와 판마다 최대."""
    out = collections.defaultdict(list)
    loud = {}
    for r in runs:
        plays = sorted((p[0], p[1]) for p in r['plays'])
        room = assets.Headroom()
        assets._duck.clear()
        for t, f in plays:
            b = MX.base(f)
            x = (MX.load(f, False) * assets.duck(b, t)).astype(np.float32)
            g = room.start(t, x, assets.headroom_low(b), name=b)[0] if fix else 1.0
            if f not in loud:
                w = int(0.05 * 44100)
                y = MX.load(f, False)
                c = np.concatenate(([0.0], np.cumsum(y.astype(float) ** 2)))
                rms = np.sqrt(np.maximum(0, (c[w:] - c[:-w]) / w)) if len(y) > w else np.array([np.sqrt(np.mean(y ** 2))])
                loud[f] = 20 * np.log10(rms.max() + 1e-9)
            out[cat_of(b)].append(loud[f] + 20 * np.log10(max(g, 1e-4)))
    return out


def music_levels():
    import soundfile as sf
    vol = options.volume(config.MUSIC_VOLUME, options.VOLUME_DEFAULT) / 128.0
    res = {}
    for m in MUSIC:
        p = os.path.join(ROOT, 'assets', config.MUSIC_DIRS[config.MUSIC_SET], m + '.ogg')
        if not os.path.exists(p):
            continue
        x, _ = sf.read(p)
        x = x.mean(axis=1) if x.ndim > 1 else x
        w = int(0.4 * 44100)
        k = len(x) // w
        rms = np.sqrt((x[:k * w].reshape(k, w) ** 2).mean(axis=1))
        res[m] = float(20 * np.log10(np.median(rms[rms > 1e-4]) * vol + 1e-9))
    return res


def peaks(runs, fix):
    MX.FIX[0] = fix
    out = []
    for r in runs:
        buf = MX.mix(r)
        out.append((r['seed'], float(20 * np.log10(np.abs(buf).max() + 1e-9)), int((np.abs(buf) > 1.0).sum())))
    MX.FIX[0] = False
    return out


_mus = {}


def _track(path):
    if path not in _mus:
        import soundfile as sf
        x, sr = sf.read(path, always_2d=True, dtype='float32')
        assert sr == 44100, path
        _mus[path] = x.T
    return _mus[path]


def music_for_run(r, n, n00_dir):
    """그 판에 깔리는 음악(2채널, 게임 크기 8/8). N-00 판은 Z1 도구(tools/music_origin/with_sfx.py)처럼 1페이즈 0초부터, 2·3페이즈는
    바뀐 시각에 같은 자리에서, 쓰러지면 끝 곡. 일반 방: 큰 방은 combat, 문지기·보스 방은 boss, 아크는 ark (0초부터 되풀이).
    음악 낮추기(music_dip)는 넣지 않는다 (더 엄격하게)."""
    vol = options.volume(config.MUSIC_VOLUME, options.VOLUME_DEFAULT) / 128.0
    out = np.zeros((2, n), np.float32)
    seed = str(r['seed'])
    if '/' not in seed:                                             # N-00 판
        pt = r['phase_t']
        t2, t3 = (float(pt.get(k, pt.get(int(k)))) for k in ('2', '3'))
        for name, a, b in (('origin_p1', 0.0, t2), ('origin_p2', t2, t3), ('origin_p3', t3, float(r['time']))):
            x = _track(os.path.join(n00_dir, name + '.ogg'))
            i, j = int(a * 44100), min(n, int(b * 44100))
            out[:, i:j] = x[:, np.arange(i, j) % x.shape[1]]
        e = _track(os.path.join(n00_dir, 'origin_end.ogg'))
        i = int(float(r['time']) * 44100)
        m = min(e.shape[1], n - i)
        if m > 0:
            out[:, i:i + m] = e[:, :m]
    else:
        kind = seed.split('/')[0]
        name = 'ark' if kind == 'ark' else 'boss' if kind in ('gatekeeper', 'boss') else 'combat'
        x = _track(os.path.join(ROOT, 'assets', 'music_v3', name + '.ogg'))
        out[:] = x[:, np.arange(n) % x.shape[1]]
    return out * vol


def with_music(runs, fix, n00_dir):
    """(판, 효과음만 최대, 음악까지 최대, 음악까지 잘린 표본)."""
    MX.FIX[0] = fix
    out = []
    for r in runs:
        buf = MX.mix(r)
        tot = music_for_run(r, len(buf), n00_dir) + buf[None, :].astype(np.float32)
        out.append((r['seed'], float(20 * np.log10(np.abs(buf).max() + 1e-9)), float(20 * np.log10(np.abs(tot).max() + 1e-9)),
                    int((np.abs(tot) > 1.0).sum())))
    MX.FIX[0] = False
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('timelines', nargs='+')
    ap.add_argument('--md', required=True)
    ap.add_argument('--n00-music', default=os.path.join(ROOT, 'assets', 'music_v3'), help='N-00 곡(origin_p1~p3·end)이 있는 폴더')
    a = ap.parse_args()
    MX.QUANT[0] = 1024                    # 섞음은 SDL_mixer처럼 소리 시작을 1024표본 묶음 경계로 미룬다 (실제 겹침)
    groups = []
    for path in a.timelines:
        with open(path, encoding='utf-8') as fh:
            groups.append((os.path.basename(path), json.load(fh)['runs']))
    runs = [r for _, rs in groups for r in rs]
    before, after = levels(runs, False), levels(runs, True)
    ref_b, ref_a = np.median(before['주인공 명중']), np.median(after['주인공 명중'])
    lines = ['# Z2-fix 소리끼리의 상대 크기 (전: 여유 맞추기 없음 / 후: assets.Headroom)', '',
             f'기록: {", ".join(n for n, _ in groups)} (판 {len(runs)}개, 소리 {sum(len(v) for v in before.values())}번). '
             '설정 기본값 효과음 8/8·음악 8/8. 크기는 소리가 시작할 때의 가장 큰 50ms RMS(dBFS), 종류마다 가운데값.', '',
             '| 종류 | 낸 횟수 | 전 (dBFS) | 후 (dBFS) | 전: 명중과의 차 | 후: 명중과의 차 | 후에 줄어든 비율 | 줄어든 것의 가운데 |',
             '|---|---|---|---|---|---|---|---|']
    for name, _ in CATS + [('그 밖', ())]:
        if name not in before:
            continue
        b, f = np.array(before[name]), np.array(after[name])
        d = f - b
        cut = d[d < -0.1]
        lines.append(f'| {name} | {len(b)} | {np.median(b):+.1f} | {np.median(f):+.1f} | {np.median(b) - ref_b:+.1f} | '
                     f'{np.median(f) - ref_a:+.1f} | {np.mean(d < -0.1) * 100:.0f}% | {np.median(cut) if len(cut) else 0:+.1f} dB |')
    mus = music_levels()
    for m, v in mus.items():
        lines.append(f'| 음악 {m}.ogg (400ms RMS 가운데값) | - | {v:+.1f} | {v:+.1f} | {v - ref_b:+.1f} | {v - ref_a:+.1f} | 바꾸지 않음 | - |')
    lines += ['', '## 판 전체 최대 (tools/z2/mixdown.py와 같은 섞음, 소리 시작은 SDL_mixer처럼 1024표본 묶음 경계로)', '', '| 기록 | 판 | 전 최대 | 후 최대 | 전 잘린 표본 | 후 잘린 표본 |',
              '|---|---|---|---|---|---|']
    for n, rs in groups:
        pb, pa = peaks(rs, False), peaks(rs, True)
        lines.append(f'| {n} | {len(rs)} | {max(p[1] for p in pb):+.2f} dBFS ({sum(p[1] > 0 for p in pb)}판 0 넘음) | '
                     f'{max(p[1] for p in pa):+.2f} dBFS ({sum(p[1] > 0 for p in pa)}판 0 넘음) | {sum(p[2] for p in pb)} | {sum(p[2] for p in pa)} |')
    lines += ['', '## 효과음 + 음악 (설정 8/8, 지휘 12/15 기준: 합쳐 0 dBFS를 넘지 않게)', '',
              f'N-00 곡: {os.path.relpath(a.n00_music, ROOT) if a.n00_music.startswith(ROOT) else a.n00_music} '
              '(Z1-fix 새 판). 일반 방: 큰 방 combat, 문지기·보스 boss, 아크 ark. 음악 낮추기 없이.', '',
              '| 기록 | 판 | 전: 효과음만 | 전: +음악 (0 넘은 판, 잘린 표본) | 후: 효과음만 | 후: +음악 (0 넘은 판, 잘린 표본) |',
              '|---|---|---|---|---|---|']
    for n, rs in groups:
        wb, wa = with_music(rs, False, a.n00_music), with_music(rs, True, a.n00_music)
        lines.append(f'| {n} | {len(rs)} | {max(w[1] for w in wb):+.2f} dBFS | {max(w[2] for w in wb):+.2f} dBFS '
                     f'({sum(w[2] > 0 for w in wb)}판, {sum(w[3] for w in wb)}) | {max(w[1] for w in wa):+.2f} dBFS | '
                     f'{max(w[2] for w in wa):+.2f} dBFS ({sum(w[2] > 0 for w in wa)}판, {sum(w[3] for w in wa)}) |')
    os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
    with open(a.md, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
