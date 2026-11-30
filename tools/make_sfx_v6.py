"""효과음 v6 (E2, 2026-11-30). 사용자: "ElevenLabs api 키 연결했는데 이걸로 효과음들 제작하고 적용해봐"

ElevenLabs Sound Effects로 만든 원본을 게임 형식으로 다듬기만 한다(API는 부르지 않는다. 원본 만들기는 tools/elevenlabs_gen.py).
- 원본: assets/sfx_src/elevenlabs_api/<이름>__<n>.wav (API, E2), assets/sfx_src/elevenlabs/<이름>__<n>.wav (사용자가 웹에서 만든 15종).
  둘 다 48kHz 16비트 스테레오이고 커밋하지 않는다(크다). 결과 assets/sfx_v6/와 MANIFEST.json만 커밋한다.
- 소리 이름·게임 길이·종류별 목표 크기는 v5(assets/sfx_v5/MANIFEST.json)와 같다. v6에 없는 이름은 게임이 v5 합성을 쓴다
  (config.SFX_CHAIN['v6'] = ('sfx_v6', 'sfx_v5')).
- 다듬기: 모노 -> 44.1kHz -> 종류별 낮은 음 덜기(HIGHPASS) -> 앞 무음 자르기(소리가 시작되는 첫 표본 0.2ms 앞) -> 게임 길이로 자르고 꼬리 페이드
  -> 목표 크기(가장 큰 50ms RMS) + 최대 -1.25dBFS (v4·v5와 같은 마무리 tools/sfx_v4/dsp.master).
- 고르기(소리를 들을 수 없어 수치로): 후보마다 앞 무음, 게임 길이 안에 든 에너지 비율, 사건 수(타격이 여러 번 나는지), 저음 쏠림(200Hz 아래 90% 넘음),
  사람 목소리 높이(100~400Hz, 250Hz 위 성분)의 주기성(목소리·음악 섞임), 잘림을 재서 점수를 매기고, 변주는 서로 스펙트럼이 다른 것을 고른다.
- 음계 사다리(흡수 2~5, 연속 처치 2~6, 표식 2, 박동 2, 연쇄 3~5)는 첫 단계로 고른 원본의 음 높이를 올려 만든다.

사용:
  python tools/make_sfx_v6.py                (assets/sfx_v6 모두 + MANIFEST.json)
  python tools/make_sfx_v6.py --only hit dash
  python tools/make_sfx_v6.py --report       (후보 점수표만 찍는다)
필요: numpy, scipy (게임 실행에는 필요 없다)
"""
import argparse
import glob
import json
import os
import re
import sys
import wave

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sfx_v4 import dsp as D  # noqa: E402
import sfx_metrics as M  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'assets', 'sfx_v6')
API_RAW = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs_api')
USER_RAW = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs')
RATE = 44100
CEILING_DB = -1.25
QUICK = ('impact', 'material', 'shot', 'ui', 'hurt')
# 음 높이가 있어야 하는 소리(종·반짝·메뉴): 목소리 검사를 하지 않는다
TONAL = ('ui_', 'absorb', 'kill_streak', 'mark_', 'combo', 'charge_full', 'zone_awake', 'warn_', 'heartbeat', 'pickup',
         'accent_awake', 'enhance', 'ult_ki_sight', 'orb_', 'stun_end', 'pipe_ult_surge', 'pipe_enh2_blur', 'exec_start',
         'ult_gauntlet_pulse', 'kill_last', 'windup_drone', 'ult_cast', 'potion')
# 여러 번 나는 것이 맞는 소리(연사·연쇄·발소리 묶음 등): 사건 수 검사를 하지 않는다
MULTI = ('volley', 'seeds', 'pop', 'land_pistol', 'quake', 'collapse', 'heartbeat', 'reload', 'shell', 'serpent', 'potion',
         'ark_bullet', 'mark_3', 'ult_final_pistol', 'charge_chain', 'chain_swing_3', 'exec_gauntlet_pulse', 'warn_high',
         'kill_streak', 'cart', 'ult_ki_sight', 'pipe_ult_surge', 'chain_reel', 'exec_chain_wrap', 'chain_spread', 'windup')
# 한 원본에서 음 높이를 올려 만드는 소리: 이름 -> (원본 이름, 반음)
LADDER = {'absorb_2': ('absorb_1', 2), 'absorb_3': ('absorb_1', 4), 'absorb_4': ('absorb_1', 7), 'absorb_5': ('absorb_1', 9),
          'kill_streak_2': ('kill_streak_1', 2), 'kill_streak_3': ('kill_streak_1', 4), 'kill_streak_4': ('kill_streak_1', 5),
          'kill_streak_5': ('kill_streak_1', 7), 'kill_streak_6': ('kill_streak_1', 9),
          'mark_2': ('mark_1', 3), 'ult_gauntlet_pulse_2': ('ult_gauntlet_pulse_1', 2),
          'ult_gauntlet_combo_3': ('ult_gauntlet_combo_2', 3), 'ult_gauntlet_combo_4': ('ult_gauntlet_combo_2', 5),
          'ult_gauntlet_combo_5': ('ult_gauntlet_combo_2', 7),
          'swing_enhanced': ('swing_enh1', 0)}          # 예전 공통 이름: 1단계와 같은 소리 (v5도 같은 설계)
# 종류별로 덜어 내는 낮은 음(Hz). ElevenLabs 원본은 휘두르기·바람에도 200Hz 아래 쿵이 크게 섞여(에너지의 95% 넘게) 크기를 맞추면
# 바람 소리가 묻힌다. 휘두르기·움직임·메뉴 등은 낮은 쪽을 덜고, 타격·폭발은 몸통을 남기려 조금만 던다.
HIGHPASS = {'swing': 150, 'accent': 150, 'move': 100, 'chain': 100, 'shot': 80, 'ui': 150, 'charge': 100, 'mech': 150,
            'reward': 150, 'windup': 80, 'enemy': 60, 'material': 60, 'impact': 50, 'hurt': 50}
HIGHPASS_DEFAULT = 40
# 사용자가 웹에서 만든 원본만 쓰는 소리 (발소리는 여섯이 필요해 API 원본도 쓴다)
USER_ONLY = ('hit_armor', 'hit', 'dash', 'jump', 'land', 'shot', 'impact_pistol', 'impact_gauntlet', 'overload', 'swing_1',
             'impact_pipe', 'swing_3', 'impact_pipe_heavy', 'hit_flesh')
MIN_DIFF = 0.2              # 변주끼리 스펙트럼 차이 (테스트 문턱 0.15보다 여유)


def v5_manifest():
    with open(os.path.join(ROOT, 'assets', 'sfx_v5', 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)['sounds']


def load_raw(path):
    """원본 wav -> 모노 float, 44.1kHz."""
    with wave.open(path, 'rb') as f:
        ch, sw, rate, n = f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getnframes()
        raw = f.readframes(n)
    assert sw == 2, path
    x = np.frombuffer(raw, dtype='<i2').astype(np.float64) / 32768.0
    clipped = int(np.sum(np.abs(x) >= 0.999))
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if rate != RATE:
        g = np.gcd(RATE, rate)
        x = signal.resample_poly(x, RATE // g, rate // g)
    return x, clipped


def candidates(name):
    """[(원본 경로, 출처)] 사용자 원본 먼저, 그다음 API 원본."""
    out = []
    folders = ((USER_RAW, 'elevenlabs_user'),) if name in USER_ONLY else ((USER_RAW, 'elevenlabs_user'), (API_RAW, 'elevenlabs_api'))
    for folder, src in folders:
        for p in sorted(glob.glob(os.path.join(folder, f'{name}__*.wav')),
                        key=lambda q: int(re.search(r'__(\d+)\.wav$', q).group(1))):
            out.append((p, src))
    return out


def onset(x):
    """소리가 시작되는 표본: 1ms RMS가 가장 큰 값의 10%를 처음 넘는 곳에서, 그 앞 20ms 안의 첫 3% 표본."""
    a = np.abs(x)
    peak = a.max() + 1e-12
    w = int(RATE * 0.001)
    k = len(x) // w
    env = np.sqrt((x[:k * w].reshape(k, w) ** 2).mean(axis=1))
    i = int(np.argmax(env > env.max() * 0.1)) * w
    lo = max(0, i - int(RATE * 0.02))
    seg = a[lo:i + w]
    j = np.nonzero(seg > peak * 0.03)[0]
    return lo + int(j[0]) if len(j) else i


def events(x, hop=0.01):
    """10ms 묶음 크기에서 따로 솟는 사건 수(앞 사건보다 9dB 넘게 내려갔다가 다시 최대 -12dB 안으로 오른 횟수 + 1)."""
    h = int(RATE * hop)
    k = len(x) // h
    if k < 2:
        return 1
    e = 20 * np.log10(np.sqrt((x[:k * h].reshape(k, h) ** 2).mean(axis=1)) + 1e-9)
    top = e.max()
    n, runmin, inside, ev_top = 0, np.inf, False, -np.inf
    for v in e:
        if inside:
            ev_top = max(ev_top, v)
            if v < ev_top - 9:                     # 사건이 9dB 넘게 잦아들었다
                inside, runmin = False, v
        else:
            runmin = min(runmin, v)
            if v > top - 12 and (n == 0 or v - runmin > 9):
                n += 1
                inside, ev_top = True, v
    return max(1, n)


def voiced(x):
    """100~400Hz 주기성(250Hz 위 성분)이 강한 40ms 구간의 비율(소리가 나는 구간 안). 사람 목소리·노래가 섞였는지 보는 값."""
    h = int(RATE * 0.04)
    k = len(x) // h
    if k < 2:
        return 0.0
    fr = D.highpass(np.asarray(x, float), 250)[:k * h].reshape(k, h)      # 낮은 쿵(사인처럼 주기적)은 빼고 본다
    rms = np.sqrt((fr ** 2).mean(axis=1))
    act = rms > rms.max() * 0.1
    lo, hi = int(RATE / 400), int(RATE / 100)
    hits = 0
    for f, on in zip(fr, act):
        if not on:
            continue
        f = f - f.mean()
        ac = np.correlate(f, f, 'full')[h - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        if ac[lo:hi].max() > 0.7:
            hits += 1
    return hits / max(1, int(act.sum()))


def window(x, length, group):
    """게임 길이 창을 놓을 첫 표본. 누르는 즉시 나는 소리(QUICK)는 소리가 시작되는 곳. 휘두르기·바람처럼 부풀었다 가라앉는 소리는
    창 안의 에너지가 가장 큰 값의 85%가 되는 가장 이른 곳(부푸는 앞부분이 길면 꼭대기가 잘리지 않게, 최대 0.4초 뒤로)."""
    s = onset(x)
    if group in QUICK:
        return s
    n = int(RATE * length)
    sq = np.concatenate([[0.0], np.cumsum(x * x)])
    last = min(len(x) - n, s + int(RATE * 0.4))
    if last <= s:
        return s
    starts = np.arange(s, last + 1, int(RATE * 0.002))
    e = sq[np.minimum(starts + n, len(x))] - sq[starts]
    return int(starts[int(np.argmax(e >= e.max() * 0.85))])


def analyse(name, x, clipped, length, group):
    """후보 하나의 수치와 점수(작을수록 좋다)."""
    x = D.highpass(np.asarray(x, float), HIGHPASS.get(group, HIGHPASS_DEFAULT))
    s0 = onset(x)
    s = window(x, length, group)
    body = x[s:]
    e_all = float(np.sum(x[s0:] ** 2)) + 1e-12
    n = int(RATE * length)
    keep = float(np.sum(body[:n] ** 2)) / e_all
    ev = events(body[:n])
    vo = voiced(body[:n])
    lead_ms = s0 / RATE * 1000
    score = (1 - keep) * 4.0
    score += max(0.0, lead_ms - 150) / 300
    if not any(t in name for t in MULTI):
        score += max(0, ev - 2) * 0.6
    if not any(name.startswith(t) or t in name for t in TONAL):
        score += max(0.0, vo - 0.4) * 3.0
    score += min(clipped, 2000) / 4000
    low = M.measure(body[:n])['low']
    score += max(0.0, low - 0.9) * 10                        # 200Hz 아래가 90% 넘으면 작은 스피커에서 거의 안 들린다
    if len(x) - s0 < n * 0.6:
        score += 1.0                                         # 소리가 게임 길이보다 훨씬 짧다(잘린 생성)
    return dict(onset_ms=round(lead_ms, 1), shift_ms=round((s - s0) / RATE * 1000, 1), keep=round(keep, 3), events=ev,
                voiced=round(vo, 2), low=round(low, 2), clipped=clipped, score=round(score, 3))


def finish(x, length, target_db, group):
    """앞 무음 자르기(창 고르기) -> 길이 맞춤·꼬리 페이드 -> 목표 크기."""
    x = D.highpass(np.asarray(x, float), HIGHPASS.get(group, HIGHPASS_DEFAULT))
    s0 = onset(x)
    s = window(x, length, group)
    s = max(0, s - int(RATE * 0.0002)) if s == s0 else s
    x = x[s:].copy()
    n = int(round(RATE * length))
    x = np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]
    fin = max(1, int(RATE * (0.0002 if s <= s0 else 0.004)))      # 부푸는 소리 중간에서 시작하면 4ms에 걸쳐 연다
    x[:fin] *= np.linspace(0.0, 1.0, fin)
    fo = int(min(max(0.02, 0.3 * length), 0.12) * RATE)
    x[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    y = D.master(x, target_db, CEILING_DB)
    lead = 1.0 if group in QUICK else 5.0
    if M.measure(y)['lead_ms'] > lead:                         # 앞이 너무 작게 시작하면 그 앞을 더 자른다
        a = np.abs(y)
        j = int(np.argmax(a > a.max() * 0.03))
        y = D.master(np.concatenate([x[max(0, j - 5):], np.zeros(j)])[:n], target_db, CEILING_DB)
    return y


def pitch(x, semis):
    if not semis:
        return x
    k = 2 ** (semis / 12)
    return signal.resample(x, int(len(x) / k))


def write_wav(path, x):
    y = np.clip(np.round(np.asarray(x) * 32767), -32768, 32767).astype('<i2')
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(y.tobytes())


def file_names(name, k):
    return [name] + [f'{name}_v{i}' for i in range(2, k + 1)]


def choose(name, spec):
    """(고른 [(경로, 출처, 다듬은 배열, 수치)], 모든 후보 수치) 변주 수만큼, 서로 다른 것으로."""
    k = 6 if name == 'step' else spec['variants']
    rows = []
    for p, src in candidates(name):
        x, clipped = load_raw(p)
        m = analyse(name, x, clipped, spec['length'], spec['group'])
        rows.append((m['score'], p, src, x, m))
    rows.sort(key=lambda r: r[0])
    picked = []
    for _, p, src, x, m in rows:
        y = finish(x, spec['length'], spec['target'], spec['group'])
        if all(M.spectrum_distance(y, q[2]) > MIN_DIFF for q in picked):
            picked.append((p, src, y, m))
        if len(picked) == k:
            break
    if len(picked) < k:                                       # 다른 것이 모자라면 테스트 문턱(0.15)까지 낮춰 채운다
        for _, p, src, x, m in rows:
            if any(q[0] == p for q in picked):
                continue
            y = finish(x, spec['length'], spec['target'], spec['group'])
            if all(M.spectrum_distance(y, q[2]) > 0.16 for q in picked):
                picked.append((p, src, y, m))
            if len(picked) == k:
                break
    return (picked if len(picked) == k else []), [(os.path.basename(r[1]), r[4]) for r in rows]


def bake(only=None, out=OUT, report=False):
    man = v5_manifest()
    os.makedirs(out, exist_ok=True)
    sounds, kept, table = {}, [], {}
    chosen_raw = {}
    names = [n for n in man if n not in LADDER]
    for name in names:
        if only and name not in only and not any(LADDER.get(o, (None,))[0] == name for o in only):
            continue
        spec = man[name]
        picked, rows = choose(name, spec)
        table[name] = rows
        if not picked:
            kept.append(name)
            continue
        files = file_names(name, len(picked))
        for f, (p, src, y, m) in zip(files, picked):
            if not report:
                write_wav(os.path.join(out, f + '.wav'), y)
        chosen_raw[name] = picked[0]
        srcs = {q[1] for q in picked}
        sounds[name] = dict(group=spec['group'], target=spec['target'], length=spec['length'], variants=len(picked),
                            files=files, origin='elevenlabs_user' if srcs == {'elevenlabs_user'} else
                            ('elevenlabs_api' if srcs == {'elevenlabs_api'} else 'elevenlabs_mixed'),
                            sources=[os.path.relpath(q[0], ROOT).replace('\\', '/') for q in picked],
                            picked=[q[3] for q in picked], situation=spec['situation'])
    for name, (base, semis) in LADDER.items():
        if only and name not in only:
            continue
        spec = man[name]
        if base not in chosen_raw:
            kept.append(name)
            continue
        p, src, _, m = chosen_raw[base]
        x, _ = load_raw(p)
        s = onset(x)
        y = finish(pitch(x[s:], semis), spec['length'], spec['target'], spec['group'])
        if not report:
            write_wav(os.path.join(out, name + '.wav'), y)
        sounds[name] = dict(group=spec['group'], target=spec['target'], length=spec['length'], variants=1, files=[name],
                            origin='elevenlabs_derived', sources=[os.path.relpath(p, ROOT).replace('\\', '/')],
                            derived_from=base, semitones=semis, situation=spec['situation'])
    if report:
        for name, rows in table.items():
            print(name)
            for f, m in rows:
                print('   ', f, m)
        return sounds, kept
    if not only:
        about = ('효과음 v6: ElevenLabs Sound Effects(elevenlabs.io)로 만든 원본을 다듬은 묶음 (tools/make_sfx_v6.py, E2 2026-11-30). '
                 'origin elevenlabs_user = 사용자가 웹에서 만든 원본, elevenlabs_api = API로 만든 원본(tools/elevenlabs_gen.py), '
                 'elevenlabs_derived = 고른 원본의 음 높이를 바꿈. kept_v5 = v6에 없어 게임이 v5 합성을 쓰는 이름.')
        doc = dict(about=about, ceiling_db=CEILING_DB, rate=RATE, sounds=sounds, kept_v5=sorted(set(kept)))
        with open(os.path.join(out, 'MANIFEST.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return sounds, kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    sounds, kept = bake(set(a.only) if a.only else None, a.out, a.report)
    by = {}
    for s in sounds.values():
        by[s['origin']] = by.get(s['origin'], 0) + 1
    print('v6 이름', len(sounds), by, '파일', sum(len(s['files']) for s in sounds.values()), 'v5로 남김', sorted(set(kept)))


if __name__ == '__main__':
    main()
