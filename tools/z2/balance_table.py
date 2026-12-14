"""Z2-fix (2026-12-15) 넘침을 막은 뒤 소리끼리의 상대 크기 표: 전(여유 맞추기 없음, 12/14) / e9ad5530(첫 판) / 지금.

지휘(12/15): "줄인 뒤 주인공 타격 소리와 적 소리의 상대 크기 표를 전·후로 낸다. 음악과의 균형(설정 기본값 8/8)도 같은 표에."
지휘(12/15 둘째): 타격 묶음은 지키고 한도를 둔다. 남는 넘침은 받아들이고 판 최대·잘린 표본·이어서 잘린 가장 긴 길이(ms)를 적는다.
- 소리 크기 = 파일의 가장 큰 50ms RMS(dBFS) x 게임 크기(options.volume(SFX_VOLUME x sfx_gain x 덕킹, 8)/128) x 시작할 때 채널 배율.
  종류마다 낸 횟수 전체의 가운데값. '명중과의 차'는 그 가운데값끼리의 차. 줄어든 양은 시작 배율과 뒤에 줄인 배율 중 가장 작은 것.
- 음악 = 곡의 400ms RMS 가운데값 x 음악 크기(options.volume(MUSIC_VOLUME, 8)/128). 효과음과 같은 단위(dBFS)로 견준다.
- 판 전체 최대: tools/z2/mixdown.py와 같은 섞음(소리 시작은 SDL_mixer처럼 1024표본 묶음 경계로), 효과음만 / 음악까지.
- e9ad5530 판은 그 커밋의 src/assets.py를 따로 불러 그 Headroom으로 섞는다 (git show).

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


OLD_LOW = ('swing', 'accent_', 'hit_', 'z2_hurt', 'z2_hero_cut', 'mark_', 'orb_', 'step', 'land', 'jump', 'dash',
           'origin_guard_block', 'enemy_hit', 'kill_streak_', 'z2_blade_', 'z2_scorch', 'origin_blade_hit')   # e9ad5530의 SFX_HEADROOM_LOW


def old_room(rev='e9ad5530'):
    """그 커밋의 assets.Headroom (따로 불러 쓴다)."""
    import importlib.util
    import subprocess
    import tempfile
    src = subprocess.run(['git', 'show', f'{rev}:src/assets.py'], cwd=ROOT, capture_output=True, check=True).stdout
    path = os.path.join(tempfile.mkdtemp(), f'assets_{rev}.py')
    with open(path, 'wb') as fh:
        fh.write(src)
    spec = importlib.util.spec_from_file_location(f'assets_{rev}', path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.Headroom, lambda n: n.startswith(OLD_LOW)


def levels(runs, mode):
    """종류 -> [(파일 크기 dBFS, 몸통에서 가장 많이 줄어든 dB)]. mode None이면 줄이지 않음."""
    out = collections.defaultdict(list)
    loud = {}
    for r in runs:
        plays = sorted((p[0], p[1]) for p in r['plays'])
        room = mode[0]() if mode else None
        assets._duck.clear()
        ents = []
        for t, f in plays:
            b = MX.base(f)
            x = (MX.load(f, False) * assets.duck(b, t)).astype(np.float32)
            if mode:
                g, ch = room.start(t, x, mode[1](b), name=b)
                e = room.live[-1]
                e['least'] = g
                for le, ng in ch:                    # 소리의 몸통(시작 0.06초 안)에서 줄어든 것만 센다 (그 뒤 꼬리를 누른 것은 빼고)
                    if t - le['t'] <= assets.HEADROOM_SAME:
                        le['least'] = min(le.get('least', 1.0), ng)
            else:
                e = dict(least=1.0)
            if f not in loud:
                w = int(0.05 * 44100)
                y = MX.load(f, False)
                c = np.concatenate(([0.0], np.cumsum(y.astype(float) ** 2)))
                rms = np.sqrt(np.maximum(0, (c[w:] - c[:-w]) / w)) if len(y) > w else np.array([np.sqrt(np.mean(y ** 2))])
                loud[f] = 20 * np.log10(rms.max() + 1e-9)
            ents.append((b, f, e))
        for b, f, e in ents:
            out[cat_of(b)].append((loud[f], 20 * np.log10(max(e['least'], 1e-4))))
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


def longest_run(mask):
    """이어서 True인 가장 긴 길이(표본)."""
    if not mask.any():
        return 0
    d = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    return int((np.flatnonzero(d == -1) - np.flatnonzero(d == 1)).max())


def clip_stats(runs, mode, n00_dir):
    """판마다 (판, 효과음만 최대 dB, 잘린 표본, 이어서 잘린 가장 긴 ms, 음악까지 최대 dB, 잘린 표본, 가장 긴 ms, 가장 긴 곳의 시각)."""
    MX.ROOM[0], MX.FIX[0] = (mode if mode else None), bool(mode)
    out = []
    for r in runs:
        buf = MX.mix(r)
        tot = np.abs(music_for_run(r, len(buf), n00_dir) + buf[None, :].astype(np.float32)).max(axis=0)
        a = np.abs(buf)
        lb, lt = longest_run(a > 1.0), longest_run(tot > 1.0)
        where = None
        if lt:
            m = (tot > 1.0).astype(np.int8)
            d = np.diff(np.concatenate(([0], m, [0])))
            st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
            where = float(st[int(np.argmax(en - st))] / 44100)
        out.append((r['seed'], 20 * np.log10(a.max() + 1e-9), int((a > 1.0).sum()), lb / 44.1,
                    20 * np.log10(tot.max() + 1e-9), int((tot > 1.0).sum()), lt / 44.1, where))
    MX.ROOM[0], MX.FIX[0] = None, False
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
    modes = [('전 (12/14)', None), ('e9ad5530', old_room()), ('지금', (assets.Headroom, assets.headroom_low))]
    lv = [levels(runs, m) for _, m in modes]
    med = [{k: np.median([l + c for l, c in v]) for k, v in L.items()} for L in lv]
    ref = [m['주인공 명중'] for m in med]
    lines = ['# Z2-fix 소리끼리의 상대 크기 (전: 여유 맞추기 없음 / e9ad5530: 첫 판 / 지금: 타격 묶음을 지키고 한도를 둔 판)', '',
             f'기록: {", ".join(n for n, _ in groups)} (판 {len(runs)}개, 소리 {sum(len(v) for v in lv[0].values())}번). '
             '설정 기본값 효과음 8/8·음악 8/8. 크기는 소리의 가장 큰 50ms RMS(dBFS) x 몸통(시작 0.06초 안)에서 가장 많이 줄어든 배율, 종류마다 가운데값. '
             '그 뒤 꼬리를 누른 것은 세지 않는다.', '',
             '| 종류 | 낸 횟수 | ' + ' | '.join(f'{n} (dBFS)' for n, _ in modes) + ' | ' + ' | '.join(f'{n}: 명중과의 차' for n, _ in modes)
             + ' | ' + ' | '.join(f'{n}: 줄어든 비율·가운데·가장 큰' for n, _ in modes[1:]) + ' |',
             '|---|---|' + '---|' * (len(modes) * 2 + len(modes) - 1)]
    for name, _ in CATS + [('그 밖', ())]:
        if name not in lv[0]:
            continue
        cuts = []
        for L in lv[1:]:
            c = np.array([c for _, c in L[name]])
            cut = c[c < -0.1]
            cuts.append(f'{np.mean(c < -0.1) * 100:.0f}% · {np.median(cut) if len(cut) else 0:+.1f} · {c.min():+.1f} dB')
        lines.append(f'| {name} | {len(lv[0][name])} | ' + ' | '.join(f'{m[name]:+.1f}' for m in med) + ' | '
                     + ' | '.join(f'{m[name] - r:+.1f}' for m, r in zip(med, ref)) + ' | ' + ' | '.join(cuts) + ' |')
    mus = music_levels()
    for m, v in mus.items():
        lines.append(f'| 음악 {m}.ogg (400ms RMS 가운데값) | - | ' + ' | '.join(f'{v:+.1f}' for _ in modes) + ' | '
                     + ' | '.join(f'{v - r:+.1f}' for r in ref) + ' | ' + ' | '.join('바꾸지 않음' for _ in modes[1:]) + ' |')
    lines += ['', '## 판 전체 최대와 남는 넘침 (mixdown 섞음, 소리 시작은 SDL_mixer처럼 1024표본 묶음 경계로)', '',
              f'음악: N-00 판은 {os.path.relpath(a.n00_music, ROOT) if a.n00_music.startswith(ROOT) else a.n00_music}의 '
              'origin_p1~p3·end(Z1-fix 새 판, 페이즈 바뀐 시각에 같은 자리), 일반 방은 큰 방 combat·문지기·보스 boss·아크 ark. 음악 낮추기 없이. '
              '"이어서"는 한 번에 이어서 잘린 가장 긴 길이.', '',
              '| 기록 | 판 | 판 | 효과음만 최대 | 0 넘은 판 | 잘린 표본 | 이어서 (ms) | +음악 최대 | 0 넘은 판 | 잘린 표본 | 이어서 (ms) |',
              '|---|---|---|---|---|---|---|---|---|---|---|']
    worst = []
    for n, rs in groups:
        for mn, mode in modes:
            st = clip_stats(rs, mode, a.n00_music)
            lines.append(f'| {n} | {len(rs)} | {mn} | {max(x[1] for x in st):+.2f} dBFS | {sum(x[1] > 0 for x in st)} | {sum(x[2] for x in st)} | '
                         f'{max(x[3] for x in st):.2f} | {max(x[4] for x in st):+.2f} dBFS | {sum(x[4] > 0 for x in st)} | {sum(x[5] for x in st)} | '
                         f'{max(x[6] for x in st):.2f} |')
            if mn == '지금':
                worst += [(x[6], x[0], x[7], x[4]) for x in st if x[6] > 0]
    worst.sort(key=lambda w: -w[0])
    lines += ['', '## 지금 판에서 음악까지 더해 이어서 가장 길게 잘린 곳 (위 다섯)', '',
              '| 판 | 시각(초) | 이어서 (ms) | 판 최대 | 그 앞 0.3초에 난 소리 |', '|---|---|---|---|---|']
    byseed = {str(r['seed']): r for r in runs}
    for ms, seed, t, pk in worst[:5]:
        r = byseed[str(seed)]
        near = sorted({MX.base(p[1]) for p in r['plays'] if t - 0.3 <= p[0] <= t + 0.02})
        lines.append(f'| {seed} | {t:.2f} | {ms:.2f} | {pk:+.2f} dBFS | {", ".join(near)} |')
    os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
    with open(a.md, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
