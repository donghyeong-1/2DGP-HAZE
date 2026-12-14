"""Z2 (2026-12-14) 최종 보스 N-00 싸움의 효과음을 다시 만든다: 녹음 재료(lumina-sfx) + 합격 소리와 같은 ElevenLabs 층 + 합성 받침.

사용자(12/14): "효과음, 그리고 배경음악 작업 진행하자. 최종 보스전 효과음이랑 배경음악 너무 빈약함."
S5·N1·N2(12/10~11)의 N-00 소리 43종은 전부 코드 합성이었다(그때 ElevenLabs 크레딧 0). 게임의 나머지 소리(대부분 ElevenLabs,
사용자가 합격을 준 결)와 결이 달라 보스전만 얇았다. Z2는 몸통을 녹음·생성 재료로 바꾼다.

재료 (원본은 커밋하지 않는다: assets/sfx_src/ 아래, .gitignore)
- lumina-sfx (~/.claude/skills/lumina-sfx, 소리 라이선스 'Lumina Open Game Audio License 1.0': 게임에 넣어 배포 가능, 소리 묶음으로
  재배포 금지, 출처 표기 의무 없음. 원본 녹음은 대부분 CC0, 목록은 assets/sfx_src/lumina_z2/credits.json):
  tools/z2/lumina_render.mjs가 스킬의 엔진(renderSound)으로 재료를 시드 1·2·3으로 구워 assets/sfx_src/lumina_z2/<id>__<시드>.wav에 둔다.
  이 도구는 없는 재료를 그 자리에서 굽는다(node 22.12+).
- ElevenLabs E3 공용 층(assets/sfx_src/elevenlabs_e3/_boom·_thud·_ulttail·_steelring·_energy·_lowwhoosh·_crunch·_clunk·swing_dash 등):
  11/30 E3에서 사용자 키로 만든 원본(E3 worktree에서 복사, 새 크레딧 0). 합격한 철파이프·건틀릿 소리가 쓰는 층이라 같은 결이 흐른다.
  12/14 API에 0.5초 요청 한 번: quota_exceeded(남은 크레딧 0) -> 새로 만들지 않았다.
- 코드 합성(make_sfx_s5의 sub·glass)은 아주 낮은 받침과 N-00의 결정 울림 색(1245Hz)에만.

한 가지 색: 결정 울림(유리 막대 부분음 1132~1245Hz 녹음 + 합성 glass) + 칼날 쇠(steel-parry·anvil) + 진홍 기운(plasma 쉭·energy 날)을
  거의 모든 소리에 조금씩 섞는다.

이름은 그대로 두고 내용만 바꾼다(코드가 부르는 줄은 같다). 새로 생긴 사건은 z2_*.
예전 판(S5·N1·N2 합성)은 굽기 전에 assets/sfx_v6_s5/로 한 번 복사해 둔다(효과음 듣기 V로 비교, config.SFX_CHAIN['v6s5']).

  python tools/make_sfx_z2.py                    (전부 굽고 assets/sfx_v6/MANIFEST.json을 고친다)
  python tools/make_sfx_z2.py --only origin_fan  (몇 개만)
  python tools/make_sfx_z2.py --batch 1          (묶음 하나만: 1 검·자주 나는 것, 2 큰 순간, 3 나머지, 4 주인공 '원형의 검' b1_*, 5 문)
  python tools/make_sfx_z2.py --out <폴더>        (다른 폴더에만, MANIFEST 그대로)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_sfx_s5 as S  # noqa: E402
import sfx_metrics as M  # noqa: E402

D, K4, G = S.D, S.K4, S.G
RATE = S.RATE
OUT = S.OUT
KEEP = os.path.join(ROOT, 'assets', 'sfx_v6_s5')               # 예전 판(S5·N1·N2 합성)
LUM = os.path.join(ROOT, 'assets', 'sfx_src', 'lumina_z2')
EL = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs_e3')
LUMINA_DIR = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'lumina-sfx')
SRC_CODE = 'code:tools/make_sfx_z2.py'
CEILING_DB = S.CEILING_DB
ORIGIN_HZ = S.ORIGIN_HZ

SOUNDS = {}


def sound(name, group, target, sec, variants=1, room='room', wet=None, batch=1, event='', old=''):
    """old: 예전(S5·N1·N2) 이름이면 '' 아니면 새 이름. event: 게임의 사건."""
    def deco(fn):
        SOUNDS[name] = dict(fn=fn, group=group, target=target, sec=sec, variants=variants, room=room, wet=wet, batch=batch,
                            event=event, design=(fn.__doc__ or '').strip(), new=name.startswith('z2_'))
        return fn
    return deco


# ======================= 재료 읽기 =======================
_cache = {}
USED = {}           # 이름 -> 쓴 재료 경로(ROOT 기준)
_current = [None]


def _note(path):
    if _current[0]:
        USED.setdefault(_current[0], [])
        rel = os.path.relpath(path, ROOT).replace('\\', '/')
        if rel not in USED[_current[0]]:
            USED[_current[0]].append(rel)


def _render_lumina(rid, seeds=(1, 2, 3)):
    node = shutil.which('node')
    if not node or not os.path.isdir(LUMINA_DIR):
        raise SystemExit(f'lumina 재료 {rid}가 없고 굽지 못한다 (node 22.12+와 ~/.claude/skills/lumina-sfx 필요)')
    subprocess.run([node, '--experimental-strip-types', '--disable-warning=ExperimentalWarning',
                    os.path.join(HERE, 'z2', 'lumina_render.mjs'), LUMINA_DIR, LUM, f"{rid}:{','.join(map(str, seeds))}"],
                   check=True, capture_output=True)


# 천천히 부푸는 재료: 앞을 '들리는 시작'으로 자르면 부풂이 잘린다 -> 예전처럼 거의 무음(3%)까지만 자른다
SLOW = {'wide-product-reveal-swell', 'capacitor-charge-up', 'prism-repeater-capacitor-charge-loop', 'energy-blade-hum-loop',
        'energy-blade-ignite', 'distant-rolling-thunder', 'gravity-field-collapse', 'airport-service-tug-power-down',
        'fictional-arc-blade-emergency-power-down', 'energy-shield-overload-collapse', 'portal-unfold'}


def _trim_onset(x, keep_ms=1.0, hit=False):
    """앞 무음을 자른다. hit: 녹음 앞의 작은 잡음(최대의 3~15%)까지 잘라 '들리는 시작'(1ms 평균 포락선이 최대의 15%)을 맨 앞에 둔다.
    (재료 다수가 15~35ms의 작은 앞소리를 가진다: 그대로 두면 층마다 타격이 어긋나 '타-닥'으로 번지고 그림보다 늦다.)"""
    a = np.abs(x)
    if a.max() <= 0:
        return x
    if hit:
        e = np.convolve(a, np.ones(44) / 44, 'same')
        j = int(np.argmax(e > e.max() * 0.15))
    else:
        j = int(np.argmax(a > a.max() * 0.03))
    j = max(0, j - int(RATE * keep_ms / 1000))
    return x[j:]


def src(key, seed=1, hit=False):
    """'el:_boom__a__1'은 ElevenLabs E3 원본, 그 밖은 lumina 재료 id (시드 1~3). 모노 44.1kHz, 앞 무음을 자르고 최대 1로."""
    ck = (key, seed, hit)
    if ck not in _cache:
        if key.startswith('el:'):
            path = os.path.join(EL, key[3:] + '.wav')
        else:
            path = os.path.join(LUM, f'{key}__{seed}.wav')
            if not os.path.exists(path):
                _render_lumina(key)
        x, rate = M.read_wav(path)
        if rate != RATE:
            fr = Fraction(RATE, rate).limit_denominator(500)
            x = signal.resample_poly(x, fr.numerator, fr.denominator)
        x = _trim_onset(np.asarray(x, float), hit=hit)
        _cache[ck] = (x / (np.abs(x).max() + 1e-12), path)
    x, path = _cache[ck]
    _note(path)
    return x.copy()


def vari(x, st):
    """음 높이를 st반음 옮긴다(테이프처럼: 높으면 짧아진다)."""
    if abs(st) < 1e-3:
        return x
    fr = Fraction(2 ** (-st / 12)).limit_denominator(97)
    if st > 0:
        x = D.lowpass(x, min(18000, 20000 / 2 ** (st / 12)), order=4)
    return signal.resample_poly(x, fr.numerator, fr.denominator)


def L(key, seed=1, st=0.0, start=0.0, dur=None, hp=None, lp=None, bp=None, fout=0.015, fin=0.0, rev=False, env=None):
    """재료 한 겹: 자르기 -> 음 높이 -> 거르기 -> 페이드. 최대 1로 맞춘 배열. start=0이고 거꾸로가 아니면 들리는 시작부터(_trim_onset hit)."""
    x = src(key, seed, hit=(start == 0 and not rev and key not in SLOW))       # 앞을 쓰는 겹은 들리는 시작부터
    i0 = int(start * RATE)
    x = x[i0:] if dur is None else x[i0:i0 + int(dur * RATE)]
    if rev:
        x = x[::-1]
    x = vari(x, st)
    if hp:
        x = D.highpass(x, hp)
    if lp:
        x = D.lowpass(x, lp)
    if bp:
        x = D.bandpass(x, *bp)
    if env is not None:
        x = x * env(len(x))
    x = D.fade(x, fin or 0.0003, min(fout, len(x) / RATE * 0.5))
    return x / (np.abs(x).max() + 1e-12)


def mix(sec, *parts):
    return D.mix(sec, *parts)


def nz(x):
    return S.nz(x)


def peak_at(x, t, g=1.0):
    """겹 하나를 그 가장 센 순간(5ms 평균 포락선의 최대: 귀에 가장 크게 들리는 곳)이 t초에 오도록 놓는다 (D.mix 부분)."""
    h = int(RATE * 0.005)
    e = np.convolve(x * x, np.ones(h) / h, 'same')
    return (x, max(0.0, t - int(np.argmax(e)) / RATE), g)


def rise(n, p=2.0, a=0.05):
    u = np.linspace(0, 1, n)
    return a + (1 - a) * u ** p


def fall(n, p=1.0):
    u = np.linspace(0, 1, n)
    return (1 - u) ** p


def ring(rng, sec, k=1.0, tau=0.3, bright=0.9):
    """N-00의 결정 울림(합성, 색). make_sfx_s5.glass 그대로."""
    return S.glass(rng, sec, k, tau, bright)


def sub(sec, f0=90, f1=40, tau=0.12, drive=1.6):
    return S.sub(sec, f0, f1, tau, drive)


SEEDS = (1, 2, 3)
ST = (0.0, -0.7, 0.6)            # 변주마다 음 높이 (반음)


# ======================= 1 검 (자주 난다) =======================
@sound('origin_blade_fly', 'swing', -14.0, 0.38, variants=3, batch=1,
       event='찌르기 검 출발(한 자루씩), 지휘 중 찌르기')
def blade_fly(rng, v):
    """칼날 '싱'(쇠 칼날이 튕겨 나감) + 에너지 날 휘두름(녹음, 짧게) + 진홍 쉭(플라스마) + 결정 울림 조금 + 밀림 '쿵'."""
    s, st = SEEDS[v], ST[v]
    sec = 0.38
    return mix(sec,
               (L('steel-parry-and-release', s, 4 + st, dur=0.16, hp=1200), 0.0, 0.45),
               (L('energy-blade-swing', s, st - 1, start=0.02, dur=0.34, fout=0.12), 0.0, 1.0),
               (L('light-blade-swish', s, st + 2, dur=0.14), 0.0, 0.5),
               (L('plasma-vent-hiss', s, st, dur=0.22, hp=1800, fout=0.15), 0.01, 0.25),
               (L('glass-guard-screen-glancing-projectile-hit', s, 1.6 + st, dur=0.3, fout=0.2), 0.0, 0.18),
               (sub(sec, 110, 55, 0.05), 0.0, 0.22))


@sound('origin_blade_hit', 'material', -13.0, 0.28, variants=3, batch=1,
       event='검이 벽·바닥·기둥·사거리 끝에서 멈춤')
def blade_hit(rng, v):
    """칼끝이 돌·벽에 박힘: 칼날이 나무·돌을 무는 '칙'(녹음) + 쇠 울림 짧게 + 돌 부스러기 + 결정 '팅'(N-00 색) + 작은 '쿵'."""
    s, st = SEEDS[v], ST[v]
    sec = 0.28
    return mix(sec,
               (L('blade-checks-on-timber', s, st - 2, dur=0.22, fout=0.1), 0.0, 1.0),
               (L('steel-parry-and-release', s, st - 1, dur=0.2, fout=0.12), 0.0, 0.5),
               (L('rock-pile-impact', s, st, dur=0.25, lp=6000, fout=0.12), 0.002, 0.45),
               (L('crystal-pickup-tick', s, 1.0 + st, dur=0.2, fout=0.12), 0.004, 0.22),
               (L('el:_thud__a__4', 1, st, dur=0.18), 0.0, 0.35))


@sound('origin_blade_stick', 'impact', -12.0, 0.36, variants=3, batch=1,
       event='검 비: 검이 바닥에 꽂힘(0.09초 간격으로 여섯)')
def blade_stick(rng, v):
    """무거운 칼이 바닥에 꽂히는 '퍽-칭': 둔탁한 '쿵'(ElevenLabs 층) + 돌이 갈라지는 '탁'(녹음) + 칼날 떨림 '칭' + 돌가루."""
    s, st = SEEDS[v], ST[v]
    sec = 0.36
    thud = ('el:_thud__a__1', 'el:_thud__a__4', 'el:_thud__a__2')[v]
    return mix(sec,
               (L(thud, 1, st, dur=0.3, fout=0.12), 0.0, 0.75),
               (L('stone-cairn-first-piece-gives-way', s, st + 1, dur=0.28, fout=0.12), 0.0, 0.7),
               (L('rock-pile-impact', s, st - 2, dur=0.3, fout=0.15), 0.0, 0.6),
               (L('steel-parry-and-release', s, st - 3, dur=0.32, hp=700, fout=0.2), 0.006, 0.42),
               (L('glass-guard-screen-glancing-projectile-hit', s, 1.6 + st, dur=0.3, fout=0.2), 0.008, 0.15),
               (L('dust-fallout', s, st, dur=0.3, hp=500, fout=0.2), 0.03, 0.22))


@sound('z2_blade_hum', 'boss', -21.0, 1.1, batch=1, room='hall', wet=0.2,
       event='꽂힌 검의 낮은 울림(검 비로 바닥에 오래 꽂혀 있는 동안 시작)')
def blade_hum(rng, v):
    """꽂힌 칼이 떨며 우는 낮은 울림: 결정 울림(합성, 한 옥타브 아래) + 에너지 날의 웅웅(녹음, 낮게) + 아주 옅은 쉭. 부풀었다 잦아든다."""
    sec = 1.1
    n = D.n_of(sec)
    env = D.env_points(sec, [(0, 0.15), (0.12, 1.0), (0.55, 0.7), (sec, 0.0)])
    hum = L('energy-blade-ignite', 1, -5, dur=1.1, lp=1800, fout=0.4)
    return mix(sec,
               (S.tick(rng, sec, 2600), 0.0, 0.08),
               (nz(hum[:n] if len(hum) >= n else S.pad(hum, sec)) * env, 0.0, 0.8),
               (ring(rng, sec, 0.5, 0.7, 0.6) * env, 0.0, 0.45),
               (L('plasma-vent-hiss', 2, -2, dur=0.9, bp=(1500, 6000), fout=0.4), 0.05, 0.12))


@sound('z2_blade_pull', 'material', -15.0, 0.45, variants=3, batch=1,
       event='꽂힌 검이 뽑혀 돌아감(파편이 딸려 올라옴)')
def blade_pull(rng, v):
    """칼을 돌에서 뽑는 '스르릉-탁': 칼집에서 뽑는 쇠 긁힘(녹음) + 돌 조각이 튀어 떨어짐 + 결정 '팅'."""
    s, st = SEEDS[v], ST[v]
    sec = 0.45
    return mix(sec,
               (L('magnetic-sheath-heavy-blade-draw', s, st + 1, start=0.08, dur=0.36, fout=0.15), 0.0, 1.0),
               (L('masonry-rubble-settling', s, st, dur=0.4, fout=0.2), 0.03, 0.45),
               (L('rock-pile-impact', s, st + 3, dur=0.2, fout=0.1), 0.0, 0.35),
               (L('crystal-pickup-tick', s, 1.0 + st, dur=0.2), 0.02, 0.18))


@sound('z2_blade_return', 'swing', -19.0, 0.36, variants=3, batch=1,
       event='검이 빛줄기로 접혀 몸으로 돌아가기 시작')
def blade_return(rng, v):
    """빛줄기로 접혀 날아가는 '스읍': 에너지 날 휘두름을 거꾸로(부푸는 바람) + 결정 반짝임 + 진홍 쉭. 작게."""
    s, st = SEEDS[v], ST[v]
    sec = 0.36
    w = L('energy-blade-swing', s, st + 2, dur=0.3, rev=True, fout=0.03)
    return mix(sec,
               (S.tick(rng, sec, 3000), 0.0, 0.06),
               (w, 0.0, 1.0),
               (L('short-zoom-out-whoosh', s, st + 3, dur=0.3, hp=900, fout=0.1), 0.02, 0.45),
               (L('plasma-vent-hiss', s, st + 1, dur=0.25, hp=2500, fout=0.12), 0.05, 0.22))


@sound('z2_blade_dock', 'material', -21.0, 0.26, variants=3, batch=1,
       event='돌아온 검이 몸 둘레 제자리에서 다시 맺힘')
def blade_dock(rng, v):
    """제자리에 끼워지는 작은 '착-팅': 에너지 셀이 끼워지는 딸깍(녹음) + 결정 '팅'(N-00 색)."""
    s, st = SEEDS[v], ST[v]
    sec = 0.26
    return mix(sec,
               (L('energy-cell-seating', s, st + 2, dur=0.2, fout=0.1), 0.0, 0.8),
               (L('crystal-pickup-tick', s, 1.6 + st, dur=0.24, fout=0.15), 0.0, 0.6),
               (ring(rng, sec, 1.0, 0.12, 0.8), 0.003, 0.2))


@sound('origin_guard_block', 'material', -12.0, 0.26, variants=3, batch=1,
       event='검 방벽이 앞에서 오는 공격을 막음')
def guard_block(rng, v):
    """막는 '챙': 쇠끼리 맞부딪는 패리(녹음) + 방패에 맞는 결정 울림 + 둔탁한 쇠고리 '쿵'(ElevenLabs 층)."""
    s, st = SEEDS[v], ST[v]
    sec = 0.26
    clunk = ('el:_clunk__a__2', 'el:_clunk__a__4', 'el:_clunk__a__3')[v]
    return mix(sec,
               (L('steel-parry-and-release', s, st, dur=0.25, fout=0.12), 0.0, 1.0),
               (L('energy-shield-block', s, st + 1.6, dur=0.25, fout=0.15), 0.0, 0.45),
               (L(clunk, 1, st - 1, dur=0.25, fout=0.1), 0.0, 0.8),
               (L('el:_thud__a__4', 1, st, dur=0.2), 0.0, 0.35),
               (sub(sec, 130, 60, 0.05), 0.0, 0.35))


@sound('origin_fan', 'swing', -11.0, 0.50, batch=1,
       event='순간이동 부채 베기: 여섯 자루가 앞을 쓸어 벰')
def fan(rng, v):
    """여섯 자루가 한 번에 쓸어 베는 '촤아악': 무거운 대시 휘두름(ElevenLabs E3 층) + 에너지 날 둘을 조금씩 어긋나게 + 칼날 '싱' + 진홍 쉭."""
    sec = 0.5
    return mix(sec,
               (L('steel-parry-and-release', 1, 5, dur=0.14, hp=1500), 0.0, 0.35),
               (L('el:swing_dash__a__2', 1, -1, dur=0.45, fout=0.15), 0.0, 0.8),
               (L('energy-blade-swing', 1, -2, start=0.02, dur=0.4, fout=0.15), 0.0, 0.85),
               (L('energy-blade-swing', 2, 0.5, start=0.02, dur=0.4, fout=0.15), 0.035, 0.6),
               (L('melee-swing', 3, -1, dur=0.35, fout=0.12), 0.06, 0.45),
               (L('plasma-vent-hiss', 1, 0, dur=0.35, hp=2000, fout=0.2), 0.02, 0.25),
               (sub(sec, 100, 45, 0.08), 0.0, 0.3))


@sound('origin_volley_out', 'swing', -12.0, 0.46, batch=1,
       event='일제 관통: 여섯 자루가 사방으로 뻗음(파도마다)')
def volley_out(rng, v):
    """사방으로 쏘아지는 '파앙': 에너지 방전 '탁'(녹음) + 에너지 날 휘두름 둘 + 칼날 '싱' + 낮은 휙(ElevenLabs) + 결정 울림."""
    sec = 0.46
    return mix(sec,
               (L('electrical-arc-snap', 1, -2, dur=0.2, lp=7000, fout=0.1), 0.0, 0.4),
               (L('energy-blade-swing', 3, 1, start=0.03, dur=0.4, fout=0.15), 0.0, 1.0),
               (L('energy-blade-swing', 1, -1.5, start=0.03, dur=0.4, fout=0.15), 0.02, 0.6),
               (L('steel-parry-and-release', 2, 4, dur=0.16, hp=1200), 0.0, 0.35),
               (L('el:_lowwhoosh__a__2', 1, 0, dur=0.4, fout=0.15), 0.0, 0.55),
               (ring(rng, sec, 1.0, 0.25, 0.8), 0.0, 0.15))


@sound('origin_volley_back', 'boss', -11.0, 0.62, batch=1,
       event='일제 관통: 검이 몸으로 돌아와 꽂힘(돌아오는 0.32초 + 꽂힘)')
def volley_back(rng, v):
    """돌아오는 '스으으-착': 휘두름을 거꾸로(0~0.31초 부푸는 바람) -> 0.315초에 여섯 자루가 꽂히는 쇠 '착칭'(녹음 둘) + 결정 울림 + 쿵."""
    sec = 0.62
    at = 0.315
    w = L('energy-blade-swing', 2, 1, dur=0.31, rev=True, fout=0.01)
    w2 = L('el:swing_dash__a__1', 1, 2, dur=0.3, rev=True, fout=0.01)
    return mix(sec,
               (S.tick(rng, sec, 3000), 0.0, 0.05),
               (w, at - len(w) / RATE, 0.32),
               (w2, at - len(w2) / RATE, 0.22),
               peak_at(L('steel-parry-and-release', 1, -1, dur=0.3, fout=0.15), at, 1.0),
               peak_at(L('blade-checks-on-timber', 2, -1, dur=0.2), at + 0.004, 0.6),
               peak_at(L('energy-cell-seating', 1, 0, dur=0.2), at + 0.012, 0.4),
               peak_at(L('el:_clunk__a__4', 1, 0, dur=0.25), at, 0.45),
               (ring(rng, 0.3, 1.0, 0.18, 0.8), at, 0.25),
               (sub(0.3, 120, 50, 0.05), at, 0.35))


@sound('origin_rain_fall', 'swing', -14.0, 0.30, batch=1,
       event='검 비: 첫 자루가 내리꽂히기 시작(바닥까지 약 0.25초)')
def rain_fall(rng, v):
    """하늘에서 내리꽂히는 '휘이이익': 날카로운 바람 휘파람(녹음)과 칼이 스치는 휙을 거꾸로 이어 바닥에 가까울수록 커진다 + 진홍 쉭.
    0.25초 뒤 첫 자루가 바닥에 닿는다(꽂히는 소리는 origin_blade_stick)."""
    sec = 0.3
    up = lambda n: rise(n, 1.6, 0.2)          # noqa: E731
    return mix(sec,
               (S.tick(rng, sec, 3200), 0.0, 0.05),
               (L('duel-air-whistle', 1, 4, dur=0.26, env=up, fout=0.03), 0.0, 0.7),
               (L('knife-pass-by-the-sleeve', 2, 2, dur=0.26, rev=True, fout=0.03), 0.0, 0.8),
               (L('energy-blade-swing', 2, 3, dur=0.26, rev=True, fout=0.03), 0.0, 0.6),
               (L('plasma-vent-hiss', 2, 0, dur=0.26, hp=2500, env=up, fout=0.04), 0.0, 0.2))


@sound('origin_prison', 'boss', -10.0, 0.55, batch=1,
       event='검 감옥: 여섯 자루가 한 점으로 모여 찌름 (모이기 시작할 때 부르고, 0.1초에 맞물림)')
def prison(rng, v):
    """모여드는 0.1초의 '스윽' -> 0.1초에 여섯 자루가 맞물리는 '차장!'(쇠 패리·칼 무는 소리 둘 겹) + 번개 '지직'(녹음) + 쿵 + 결정 울림."""
    sec = 0.55
    at = 0.1
    w = L('energy-blade-swing', 1, 3, dur=0.1, rev=True, fout=0.005)
    return mix(sec,
               (S.tick(rng, sec, 3000), 0.0, 0.05),
               (w, at - len(w) / RATE, 0.6),
               peak_at(L('steel-parry-and-release', 1, 0, dur=0.4, fout=0.2), at, 1.0),
               peak_at(L('steel-parry-and-release', 3, 2.5, dur=0.3, fout=0.2), at + 0.006, 0.55),
               peak_at(L('blade-checks-on-timber', 1, -2, dur=0.2), at + 0.003, 0.5),
               peak_at(L('electrical-arc-snap', 2, -3, dur=0.4, lp=6000, fout=0.2), at + 0.01, 0.35),
               peak_at(L('el:_clunk__a__2', 1, -1, dur=0.3), at, 0.5),
               (ring(rng, 0.45, 1.0, 0.3, 0.8), at, 0.2),
               (sub(0.45, 110, 45, 0.08), at, 0.45))


@sound('z2_hurt', 'material', -14.0, 0.30, variants=3, batch=1,
       event='N-00이 맞음(주인공 공격이 닿음, 무릎 중 포함)')
def hurt(rng, v):
    """결정 몸이 맞는 '퍽-칭': 둔탁한 몸 타격(녹음) + 유리·결정 부스러기 '자글'(녹음) + 결정 울림 짧게(N-00 색) + 낮은 '쿵'."""
    s, st = SEEDS[v], ST[v]
    sec = 0.3
    return mix(sec,
               (L('dull-torso-hit-followed-by-cloth', s, st - 2, dur=0.22, fout=0.1), 0.0, 0.8),
               (L('arcade-elimination-glass-grit-seal', s, st, dur=0.22, fout=0.1), 0.0, 0.6),
               (L('glass-guard-screen-glancing-projectile-hit', s, 1.6 + st, dur=0.28, fout=0.18), 0.002, 0.3),
               (L('el:_thud__a__4', 1, st, dur=0.2), 0.0, 0.35))


@sound('z2_hero_cut', 'hurt', -16.0, 0.30, variants=3, batch=1,
       event='주인공이 N-00의 검·검기에 맞음(주인공 공통 피격 소리 위에 겹침)')
def hero_cut(rng, v):
    """진홍 칼에 베이는 '쉬익-촥': 칼이 스치는 빠른 휙(녹음) + 칼날 '싱' + 진홍 쉭. 주인공의 맞음 소리 위에 얹혀서 작다."""
    s, st = SEEDS[v], ST[v]
    sec = 0.3
    return mix(sec,
               (L('steel-parry-and-release', s, 3 + st, dur=0.18, hp=1500, fout=0.1), 0.0, 0.5),
               (L('knife-pass-by-the-sleeve', s, st + 3, start=0.06, dur=0.2, fout=0.08), 0.0, 0.9),
               (L('flesh-impact', s, st, dur=0.15, fout=0.08), 0.0, 0.35),
               (L('plasma-vent-hiss', s, st + 2, dur=0.25, hp=2500, fout=0.15), 0.01, 0.3))


# ======================= 2 큰 순간 =======================
def comb(x, hz=ORIGIN_HZ, fb=0.55):
    """N-00의 결정 울림 높이(1245Hz)에 맞춘 되먹임 빗살 거르개: 녹음 소리에 '쇠·결정 몸통' 울림을 입힌다."""
    d = max(1, int(round(RATE / hz)))
    a = np.zeros(d + 1)
    a[0], a[d] = 1.0, -fb
    return signal.lfilter([1.0], a, x) * (1 - fb)


def shaped(x, env):
    """합친 소리 전체에 모양(부풂·잦아듦)을 입힌다."""
    return x * env(len(x))


def ending_at(x, t):
    """겹 하나를 그 끝이 t초에 오도록 놓는다 (D.mix 부분, 거꾸로 돌린 '스으읍'용)."""
    return max(0.0, t - len(x) / RATE)


GREAT_FALL = (1250 + 30) / 3600.0       # 대검이 화면 위에서 바닥까지 (origin_hazards.GreatBlade, config great_speed)


@sound('origin_great_warn', 'boss', -13.0, 1.3, batch=2, room='hall', wet=0.25,
       event='대검 예고 시작(3페이즈 예고 1.34초 안에 끝남)')
def great_warn(rng, v):
    """머리 위에 거대한 칼이 맺히는 낮은 부풂: 넓게 부푸는 울림(녹음, 낮게) + 충전 '우웅'(녹음) + 쇠 울림을 거꾸로(점점 다가옴)
    + 결정 울림이 차오름 + 진홍 쉭. 1.3초에 닫힌다."""
    sec = 1.3
    up = lambda n: rise(n, 1.5, 0.15)          # noqa: E731
    ring_rev = L('el:_steelring__a__1', 1, -4, dur=1.0, rev=True, fout=0.02)
    return mix(sec,
               (L('wide-product-reveal-swell', 1, -3, start=0.15, dur=0.95, env=up, fout=0.12), 0.0, 0.9),
               (L('capacitor-charge-up', 1, -6, dur=0.9, fout=0.25), 0.05, 0.45),
               (ring_rev, ending_at(ring_rev, 1.2), 0.4),
               (ring(rng, sec, 0.5, 2.0, 0.7) * up(D.n_of(sec)), 0.0, 0.3),
               (L('plasma-vent-hiss', 1, -2, dur=1.1, hp=2000, env=up, fout=0.2), 0.1, 0.18),
               (sub(sec, 52, 40, 3.0, 1.2) * up(D.n_of(sec)), 0.0, 0.35))


@sound('origin_great_fall', 'swing', -11.0, round(GREAT_FALL, 4), batch=2,
       event='대검이 화면 위에서 떨어짐(바닥까지 0.356초, 닿기 직전이 가장 크다)')
def great_fall(rng, v):
    """거대한 칼이 내리꽂히는 '쿠우우웅-': 낮은 휙을 거꾸로(ElevenLabs) + 제트가 지나가는 바람(녹음, 다가오는 쪽) + 낮은 휘파람
    + 에너지 날을 거꾸로. 끝(바닥에 닿기 직전)이 가장 크다."""
    sec = GREAT_FALL
    w1 = L('el:_lowwhoosh__a__1', 1, -1, dur=0.34, rev=True, fout=0.01)
    w2 = L('energy-blade-swing', 1, -4, dur=0.26, rev=True, fout=0.01)
    x = mix(sec,
            (w1, ending_at(w1, sec - 0.004), 0.8),
            (L('heavy-jet-low-doppler-sweep', 1, 2, start=1.0, dur=0.3, fout=0.01), 0.0, 0.7),
            (L('duel-air-whistle', 2, -3, dur=0.3, fout=0.01), 0.03, 0.35),
            (w2, ending_at(w2, sec - 0.004), 0.6),
            (S.tick(rng, sec, 3000), 0.0, 0.04))
    return shaped(x, lambda n: rise(n, 1.6, 0.18))


@sound('origin_great_impact', 'big', -7.5, 2.0, batch=2, room='hall', wet=0.3,
       event='대검이 바닥에 꽂힘(이 싸움에서 가장 큰 한 방)')
def great_impact(rng, v):
    """싸움에서 가장 큰 한 방 '쾅-그르르': 쇠 모루 '깡'(녹음, 낮게) + 쇠판에 박히는 '쾅'(녹음) -> 폭발 몸통(ElevenLabs boom + 채석장 폭파)
    -> 결정 판이 깨져 흩어짐 -> 바위가 무너져 미끄러짐 + 궁극기 꼬리(ElevenLabs) + 결정 울림 + 아주 낮은 받침."""
    sec = 2.0
    return mix(sec,
               (L('blacksmith-anvil-strike', 1, -4, dur=0.5, fout=0.25), 0.0, 0.55),
               (L('el:_crunch__a__2', 1, -2, fout=0.3), 0.0, 0.7),
               (L('el:_steelring__a__4', 1, -2, dur=1.2, fout=0.6), 0.0, 0.3),
               (L('steel-tunnel-liner-hard-impact-and-scatter', 1, -3, dur=1.2, fout=0.5), 0.0, 1.0),
               peak_at(L('el:_boom__a__1', 1, -1, fout=0.4), 0.008, 1.0),
               peak_at(L('deep-quarry-explosion-rock-slap', 1, 0, dur=1.6, hp=40, fout=0.8), 0.01, 0.6),
               (L('glass-guard-screen-hard-impact-and-scatter', 1, -1, dur=1.2, fout=0.5), 0.004, 0.55),
               (L('el:_ulttail__a__1', 1, -2, dur=1.9, fout=0.9), 0.02, 0.55),
               (L('stone-rubble-slide-after-collapse', 1, 0, dur=1.6, hp=60, fout=0.8), 0.08, 0.35),
               (L('debris-falling-after-a-distant-blast', 2, 0, dur=1.5, fout=0.7), 0.25, 0.3),
               (ring(rng, sec, 0.5, 1.0, 0.8), 0.0, 0.22),
               (sub(sec, 68, 32, 0.35, 1.8), 0.0, 0.35))


@sound('n1_great_crack', 'material', -14.0, 1.2, batch=2,
       event='대검이 꽂힌 바닥이 갈라짐(남음)')
def great_crack(rng, v):
    """바닥이 쩍 갈라지는 '쩌적-드르륵': 마른 갑옷이 쪼개지는 '쩍'(녹음, 낮게) + 도자기가 눌려 금 가는 소리 + 돌무더기가 차례로 무너짐
    + 잔돌 + 잔불 쉭. 같은 프레임의 대검 충격(origin_great_impact)이 앞을 맡고, 금은 첫 0.1초 동안 번져 커진다(두 타격이 쌓이지 않게)."""
    sec = 1.2
    spread = lambda n: np.minimum(1.0, 0.25 + 0.75 * np.arange(n) / (RATE * 0.1))   # noqa: E731
    return shaped(mix(sec,
               (L('armor-break-dry-crack-and-scrape', 1, -4, fout=0.1), 0.0, 0.8),
               (L('ceramic-pot-cracked-under-pressure', 1, -5, start=0.26, dur=0.45, fout=0.2), 0.0, 0.6),
               (L('stone-cairn-progressive-collapse', 1, -2, dur=1.1, fout=0.4), 0.02, 0.7),
               (L('masonry-rubble-settling', 2, -1, fout=0.3), 0.18, 0.35),
               (L('plasma-vent-hiss', 3, -3, dur=0.9, lp=5000, fout=0.4), 0.1, 0.12)), spread)


@sound('n1_ult_start', 'big', -9.0, 1.3, batch=2, room='hall', wet=0.3,
       event='N-00 대검 궁극기 시작: 화면이 멈추고 어두워짐')
def ult_start(rng, v):
    """시간이 멈추는 '훙-': 영화 장면 전환의 무거운 '둥'(녹음) + 그림자 주문의 낮은 '훅'(녹음) + 쇠 울림을 길게 낮춤(ElevenLabs)
    + 중력장이 꺼지는 '우웅' + 결정 울림."""
    sec = 1.3
    return mix(sec,
               (L('cinematic-chapter-card-thump', 1, -1, dur=1.25, fout=0.6), 0.0, 1.0),
               (L('shadow-spell-cast', 1, -3, fout=0.3), 0.0, 0.6),
               (L('el:_steelring__a__2', 1, -5, dur=1.0, fout=0.6), 0.0, 0.45),
               (L('gravity-field-collapse', 1, -2, dur=1.2, fout=0.5), 0.02, 0.4),
               (ring(rng, sec, 0.5, 0.8, 0.7), 0.0, 0.3))


def _cutin(rng, sec, full):
    """눈 띠가 화면을 가르는 '샤앙': 유리 가장자리가 휙 베는 소리(녹음) + 유리판이 드러나는 소리 + 에너지 날 + 칼날 반짝 '칭'
    + 결정 울림. full: 처음 한 번은 눈이 감기듯 닫히는 '착'까지."""
    parts = [(L('glass-edge-whip-cut', 1, -2), 0.0, 1.0),
             (L('glass-edge-panel-reveal', 1, -3, fout=0.15), 0.02, 0.6),
             (L('energy-blade-swing', 2, -1, start=0.02, dur=0.4, fout=0.15), 0.0, 0.5),
             (L('steel-parry-and-release', 2, 5, dur=0.2, hp=1500, fout=0.1), 0.01, 0.3),
             (ring(rng, sec, 1.0, 0.45 if full else 0.25, 0.8), 0.0, 0.3),
             (sub(sec, 90, 45, 0.15), 0.0, 0.3)]
    if full:
        parts.append(peak_at(L('portal-snap-closed', 1, -4, fout=0.2), 0.62, 0.45))
    return mix(sec, *parts)


@sound('n2_cutin', 'boss', -13.0, 1.0, batch=2, event='N-00 궁극기 멈춤 안의 눈 띠 (처음 한 번, 온전히)')
def cutin(rng, v):
    """눈 띠 (처음 한 번): 유리 칼날이 화면을 가르고(녹음) 0.62초에 눈이 닫히듯 '착'."""
    return _cutin(rng, 1.0, True)


@sound('n2_cutin_short', 'boss', -15.0, 0.6, batch=2, event='N-00 궁극기 멈춤 안의 눈 띠 (두 번째부터, 짧게)')
def cutin_short(rng, v):
    """눈 띠 (두 번째부터): 가르는 '샤앙'만 짧게."""
    return _cutin(rng, 0.6, False)


@sound('origin_burst_charge', 'boss', -12.0, 1.7, batch=2, room='hall', wet=0.2,
       event='N-00 오버로드 모으기(1.7초 뒤 폭발, 터지기 직전이 가장 크다)')
def burst_charge(rng, v):
    """기운을 모으는 '우우우웅-': 축전기 충전(녹음, 낮게 늘림) + 프리즘 충전 울림(녹음) + 화로 불이 붙어 오르는 소리(진홍 불)
    + 에너지 '지잉'을 거꾸로(ElevenLabs) + 결정 울림이 차오름. 터지기 직전이 가장 크다."""
    sec = 1.7
    up = lambda n: rise(n, 1.8, 0.12)          # noqa: E731
    e = L('el:_energy__a__3', 1, -2, dur=0.7, rev=True, fout=0.01)
    x = mix(sec,
            (L('capacitor-charge-up', 2, -6, dur=1.2, fout=0.01), 0.0, 0.8),
            (L('prism-repeater-capacitor-charge-loop', 1, 0, dur=1.7, hp=90, fout=0.01), 0.0, 0.55),
            (L('fire-in-a-sheltered-outdoor-brazier-flames-catching', 1, 0, start=2.9, dur=1.7, hp=150, fout=0.01), 0.0, 0.45),
            (e, ending_at(e, sec - 0.01), 0.6),
            (ring(rng, sec, 0.5, 3.0, 0.8), 0.0, 0.3),
            (L('plasma-vent-hiss', 2, -3, dur=1.7, hp=1500, fout=0.01), 0.0, 0.2))
    return shaped(x, up)


@sound('n1_burst_suck', 'boss', -12.0, 1.7, batch=2, room='hall', wet=0.2,
       event='N-00 오버로드 모음: 방의 빛·공기가 빨려 든다')
def burst_suck(rng, v):
    """빨려 드는 '스으으읍' (Z2-fix 12/15: 예전 판은 120Hz 아래가 51%, 밝기 246Hz로 우르릉뿐이라 '모여든다'가 안 들렸다):
    궁극기 꼬리(ElevenLabs)를 거꾸로(낮은 쪽 덜어) + 유리창 깨짐을 거꾸로(결정 조각이 높은 쪽에서 모여든다, 녹음) + 로켓 바람을
    거꾸로(공기를 들이쉼, 녹음) + 쇠 울림을 거꾸로 + 중력장 '우웅' 작게 + 끝에 안으로 터지는 '퍽'(Lumina). 다음 폭발과 이어진다."""
    sec = 1.7
    t = L('el:_ulttail__a__2', 1, -1, dur=1.65, hp=90, rev=True, fout=0.01)
    g = L('explosion-through-plate-glass-shower', 2, 0, dur=1.3, rev=True, fout=0.01)
    w = L('window-glass-shatter', 1, -2, dur=1.0, rev=True, fout=0.01)
    a = L('rocket-launch-whoosh', 1, 0, dur=1.6, hp=180, rev=True, fout=0.01)
    r = L('el:_steelring__a__4', 1, 2, dur=1.2, rev=True, fout=0.01)
    pop = L('gravity-implosion-pop', 1, 0, dur=0.3, hp=50, fout=0.1)
    return mix(sec,
               (t, ending_at(t, sec - 0.02), 0.7),
               (g, ending_at(g, sec - 0.03), 0.6),
               (w, ending_at(w, sec - 0.04), 0.45),
               (a, ending_at(a, sec - 0.02), 0.55),
               (r, ending_at(r, sec - 0.03), 0.25),
               (L('gravity-field-collapse', 2, -3, dur=1.4, hp=60, fout=0.5), 0.1, 0.2),
               peak_at(pop, sec - 0.06, 0.25))


@sound('origin_burst', 'big', -7.5, 1.6, batch=2, room='hall', wet=0.3,
       event='N-00 오버로드 폭발(반지름 400): 결정이 찢어지는 높은 쪽 (n2_burst가 불 몸통)')
def burst(rng, v):
    """결정이 찢어지며 터지는 '콰장창': 유리창 폭발(녹음) + 유리벽이 무너짐 + 유리창 깨짐(높은 파편) + 방패가 과부하로 꺼지는 '우웅'
    + 프리즘 방전 '파직' + 폭발 몸통(ElevenLabs, 작게: 몸통은 n2_burst) + 결정 울림."""
    sec = 1.6
    return mix(sec,
               (L('explosion-through-plate-glass-shower', 1, 0, dur=1.5, fout=0.6), 0.0, 0.8),
               (L('glass-wall-collapse', 1, -2, dur=1.3, lp=11000, fout=0.6), 0.0, 0.55),
               (L('window-glass-shatter', 2, -1, lp=11000, fout=0.4), 0.005, 0.45),
               (L('glass-guard-screen-fragments-skipping-across', 2, 0, dur=1.2, fout=0.5), 0.06, 0.35),
               peak_at(L('energy-shield-overload-collapse', 1, -1, start=0.45, dur=1.0, fout=0.4), 0.03, 0.55),
               (L('prism-repeater-clear-energy-discharge', 1, -2, fout=0.3), 0.0, 0.6),
               (L('el:_boom__a__3', 1, 0, fout=0.4), 0.0, 0.45),
               (ring(rng, sec, 1.0, 0.6, 1.0), 0.0, 0.35),
               (sub(sec, 80, 38, 0.2), 0.0, 0.3))


@sound('n2_burst', 'impact', -10.5, 1.6, batch=2, room='hall', wet=0.25,
       event='N-00 오버로드 폭발: 불덩이가 겹으로 밀려 나간다 (origin_burst와 함께, 낮은 불 몸통)')
def burst_fire(rng, v):
    """불덩이가 밀려 나가는 '쿠와앙-화르르': 수류탄 폭발(녹음) + 깊은 산업 폭파 + 폭발 몸통(ElevenLabs) + 휘발유 불길이 확 번짐
    + 남는 불 소리(화로) + 궁극기 꼬리. 같은 프레임의 origin_burst(결정 찢김)가 앞 타격을 맡고, 불 몸통은 첫 30ms 동안 부푼다
    (두 타격이 같은 표본에 쌓여 깨지지 않게: tests/test_sfx_z2 오버로드 네 겹 -1dBFS 아래)."""
    sec = 1.6
    swell = lambda n: np.minimum(1.0, 0.2 + 0.8 * np.arange(n) / (RATE * 0.03))   # noqa: E731
    return shaped(mix(sec,
               (L('grenade-explosion', 1, 0, dur=1.5, hp=45, fout=0.6), 0.0, 1.0),
               (L('deep-industrial-blast', 1, 0, dur=1.5, hp=45, fout=0.7), 0.0, 0.55),
               (L('el:_boom__a__1', 1, 1, fout=0.4), 0.0, 0.6),
               peak_at(L('cinematic-petrol-flare-and-falling-cinders', 1, 0, start=1.25, dur=1.3, hp=120, fout=0.6), 0.12, 0.5),
               (L('fire-in-a-sheltered-outdoor-brazier-fire-settling', 1, 0, dur=1.3, hp=200, fout=0.6), 0.2, 0.35),
               (L('el:_ulttail__a__1', 1, -3, dur=1.5, fout=0.7), 0.02, 0.4)), swell)


@sound('origin_kneel', 'boss', -12.0, 0.8, batch=2,
       event='오버로드 뒤 무릎(빈틈 4초 시작)')
def kneel(rng, v):
    """힘이 빠져 무릎 꿇는 '위이잉-쿵': 에너지 칼날 비상 정지(녹음, 기운이 빠짐) + 무거운 갑옷이 웅크리는 소리
    + 0.3초에 무릎이 닿는 둔탁한 '쿵'(녹음) + 결정 울림이 잦아듦."""
    sec = 0.8
    return mix(sec,
               (L('fictional-arc-blade-emergency-power-down', 1, -1, dur=0.8, fout=0.25), 0.0, 1.0),
               (L('heavy-guard-armor-plates-crouch-and-rise', 1, -3, dur=0.55, fout=0.2), 0.0, 0.55),
               peak_at(L('armor-plate-dropped-on-a-padded-mat', 1, -2, fout=0.2), 0.3, 0.55),
               peak_at(L('el:_thud__a__2', 1, -2, dur=0.3), 0.3, 0.4),
               (ring(rng, sec, 0.5, 0.25, 0.6) * fall(D.n_of(sec), 1.5), 0.0, 0.25))


@sound('n2_phase', 'boss', -14.0, 0.8, batch=2, room='hall', wet=0.25,
       event='N-00 페이즈 전환: 검이 펼쳐지고 방이 어두워지는 정적 (0.8초 뒤 터짐 z2_phase_burst)')
def phase(rng, v):
    """검이 한꺼번에 펼쳐지는 '촤르륵'(0~0.35초, 에너지 날 셋) -> 방의 힘이 빠지는 낮은 '우웅'(정적) -> 터지기 직전 빨려 드는
    '스읍'(거꾸로, 0.78초에 끝)."""
    sec = 0.8
    s = L('energy-blade-swing', 3, 1, dur=0.25, rev=True, fout=0.005)
    return mix(sec,
               (L('energy-blade-swing', 1, -1, start=0.02, dur=0.3, fout=0.12), 0.0, 0.5),
               (L('energy-blade-swing', 2, 0.5, start=0.02, dur=0.3, fout=0.12), 0.06, 0.4),
               (L('magnetic-sheath-heavy-blade-draw', 1, -2, start=0.08, dur=0.3, fout=0.15), 0.03, 0.35),
               (L('airport-service-tug-power-down', 1, -3, dur=0.8, hp=90, lp=2500, fout=0.2), 0.1, 0.7),
               (s, ending_at(s, 0.78), 0.45),
               (ring(rng, sec, 0.5, 0.6, 0.6), 0.0, 0.2))


@sound('origin_roar', 'boss', -9.0, 1.2, variants=3, batch=2, room='hall', wet=0.3,
       event='N-00 등장(내려옴 끝)·페이즈 전환·동료 지휘 끝')
def roar(rng, v):
    """결정 몸의 포효 '크아아아-' (Z2-fix 12/15: 예전 판은 1~4kHz가 3%뿐이라 벽 너머처럼 먹먹했고, 사자를 4반음 내린 위에
    빗살 거르개를 걸어 한 음이 웅웅 우는 합성 티가 났다): 앞에 빔 커터 '탁'(녹음)과 둔탁한 '쿵'(ElevenLabs)으로 시작을 세우고,
    몸통은 사자 울음(녹음, 2반음만 내림) + 쇠 난간이 휘며 긁히는 비명(녹음, 3반음 내림: 결정이 갈리는 가운데 결) + 거위가 위협하는
    쉿(녹음, 크게 낮춤: 짐승의 숨) + 쇠 울림(ElevenLabs) + N-00 결정 울림 조금 + 진홍 쉭 + 낮은 받침. 빗살 거르개는 뺐다."""
    s, st = SEEDS[v], ST[v]
    sec = 1.2
    lion = ('lion-calls-into-the-dark', 'two-lions-call-across-an-enclosure', 'lion-calls-into-the-dark')[v]
    return mix(sec,
               (L('beam-cutter-strike', s, -4 + st, dur=0.3, fout=0.15), 0.0, 0.45),
               (L('el:_boom__a__%d' % (1 + v), 1, -2, dur=0.6, hp=60, fout=0.3), 0.0, 0.3),
               (L(lion, s, -2 + st, start=0.25, dur=0.95, lp=9000, fin=0.02, fout=0.25), 0.02, 0.75),
               (L('steel-guardrail-buckles-under-door-scrape', s, -3 + st, dur=1.05, hp=500, fin=0.03, fout=0.35), 0.03, 0.55),
               (L('goose-hissing-in-warning', s, -6 + st, start=0.15, dur=0.9, hp=250, fin=0.05, fout=0.3), 0.06, 0.3),
               (L('el:_steelring__a__3', 1, -3 + st, dur=1.1, fout=0.5), 0.0, 0.3),
               (ring(rng, sec, 1.0, 0.7, 0.9), 0.0, 0.15),
               (L('plasma-vent-hiss', s, -3, dur=1.0, hp=1500, fout=0.4), 0.05, 0.15),
               (sub(sec, 70, 45, 0.35), 0.0, 0.22))


@sound('origin_death', 'big', -8.0, 1.0, batch=2, room='hall', wet=0.3,
       event='N-00 쓰러짐(마지막 일격 순간)')
def death(rng, v):
    """마지막 일격 '콰직-위이잉': 갑옷이 쪼개지는 '쩍'(녹음) + 결정 방패가 깨져 흩어짐 + 폭발 몸통(ElevenLabs) + 방패 과부하 붕괴
    + 칼날 비상 정지(기운이 빠져 꺼짐) + 결정 울림 + 낮은 받침."""
    sec = 1.0
    return mix(sec,
               (L('armor-break-dry-crack-and-scrape', 2, -3, fout=0.1), 0.0, 0.7),
               (L('glass-guard-screen-hard-impact-and-scatter', 2, -1, dur=0.9, fout=0.4), 0.0, 0.5),
               (L('el:_boom__a__3', 1, -1, fout=0.4), 0.0, 0.75),
               peak_at(L('energy-shield-overload-collapse', 2, -2, start=0.45, dur=0.6, fout=0.3), 0.04, 0.5),
               (L('fictional-arc-blade-emergency-power-down', 2, -3, dur=0.85, fout=0.3), 0.12, 0.55),
               (ring(rng, sec, 0.5, 0.6, 0.8), 0.0, 0.25),
               (sub(sec, 75, 34, 0.25, 1.8), 0.0, 0.5))


@sound('origin_shatter', 'big', -8.0, 1.8, batch=2, room='hall', wet=0.35,
       event='쓰러진 N-00의 몸이 결정으로 산산이 부서짐(0.62초 뒤)')
def shatter(rng, v):
    """몸이 결정으로 산산이 부서지는 '와장창-차르르르': 유리벽이 무너짐(녹음) + 유리창 폭발 + 판유리가 차례로 무너짐
    + 결정 조각이 흩어져 튐 + 바닥을 미끄러지는 조각 + 긴 결정 울림 + 몸통 '쿵'(ElevenLabs)."""
    sec = 1.8
    return mix(sec,
               (L('glass-wall-collapse', 2, -3, dur=1.4, lp=10000, fout=0.6), 0.0, 1.0),
               (L('explosion-through-plate-glass-shower', 3, -1, dur=1.6, fout=0.7), 0.0, 0.7),
               (L('plate-glass-partition-progressive-collapse', 1, -2, start=0.98, dur=0.8, lp=10000, fout=0.4), 0.02, 0.45),
               (L('arcade-glass-cluster-scattering', 1, -1, lp=10000, fout=0.5), 0.15, 0.45),
               (L('glass-guard-screen-fragments-skipping-across', 1, -2, dur=1.3, fout=0.6), 0.3, 0.4),
               (ring(rng, sec, 0.5, 0.9, 0.9), 0.0, 0.35),
               (L('el:_boom__a__1', 1, 0, fout=0.4), 0.0, 0.4),
               (sub(sec, 70, 35, 0.2), 0.0, 0.35))


@sound('z2_phase_burst', 'boss', -10.0, 0.9, batch=2, room='hall', wet=0.25,
       event='페이즈 전환의 정적 뒤 터짐(검마다 다시 맺힘, 방이 반응)')
def phase_burst(rng, v):
    """정적 뒤 터지는 '파앙-지잉': 프리즘 방전(녹음) + 얼음 선반이 두 번에 걸쳐 터지는 압력(녹음, 낮은 쪽) + 에너지 칼날이 다시 켜짐
    (녹음, 여섯 자루가 맺힘) + 에너지 '지잉'(ElevenLabs) + 결정 울림."""
    sec = 0.9
    return mix(sec,
               (L('prism-repeater-clear-energy-discharge', 2, -3, fout=0.3), 0.0, 1.0),
               (L('collapsed-ice-shelf-two-stage-pressure-burst', 1, 0, dur=0.85, hp=45, fout=0.4), 0.0, 0.55),
               (L('energy-blade-ignite', 2, -2, dur=0.6, fout=0.3), 0.02, 0.5),
               (L('el:_energy__a__1', 1, -1, fout=0.3), 0.0, 0.5),
               (L('crystal-pickup-tick', 3, 0, fout=0.15), 0.05, 0.25),
               (ring(rng, sec, 1.0, 0.45, 0.9), 0.0, 0.35))


@sound('z2_room_quake', 'boss', -19.0, 1.4, batch=2, room='hall', wet=0.2,
       event='큰 공격이 닿아 방이 반응함: 천장에서 먼지·조각이 떨어짐(대검·오버로드·페이즈 전환·3페이즈 검기)')
def room_quake(rng, v):
    """방이 흔들리고 천장에서 흙이 떨어지는 '그르르-후드득': 먼 천둥 굴림(녹음, 아주 낮게) + 먼 폭발 뒤 떨어지는 잔해(녹음)
    + 흙먼지 + 무너진 돌무더기가 자리 잡음. 큰 소리 뒤에 남는 꼬리라 작고, 0.1초쯤부터 떨어진다."""
    sec = 1.4
    return mix(sec,
               (L('distant-rolling-thunder', 1, 0, start=0.15, dur=1.3, hp=50, lp=400, fout=0.6), 0.0, 0.5),
               (L('debris-falling-after-a-distant-blast', 1, 0, dur=1.2, fout=0.5), 0.1, 0.8),
               (L('dust-fallout', 2, 0, fout=0.4), 0.25, 0.45),
               (L('masonry-rubble-settling', 3, -1, fout=0.4), 0.45, 0.4))


@sound('z2_scorch', 'boss', -23.0, 0.7, batch=2, room='room',
       event='바닥에 남는 그을음·잔불 자국(검기·검 비·대검이 닿은 자리)')
def scorch(rng, v):
    """뜨거운 칼자국이 바닥을 지지는 '치익-탁탁' (Z2-fix 12/15: 예전 판은 쉭 소리가 고르게 깔려(평탄도 0.64) 흰 잡음처럼 들렸다):
    달군 숯에 물이 닿는 쉭(녹음, 높은 쪽만, 짧게 잦아듦) + 쇠 창살 위로 튀는 불꽃(Lumina, 탁탁 튀는 알갱이) + 잔불이 튀는 '톡'
    일곱(녹음, 높게) + 진홍 쉭(플라스마) 작게 + 숯이 끓는 낮은 보글거림(녹음, 몸통)."""
    sec = 0.7
    dn = lambda n: fall(n, 1.6)          # noqa: E731
    parts = [(L('water-hissing-on-stove-coals-fire-settling', 1, 0, start=0.9, dur=0.6, hp=1500, lp=7000, env=dn, fout=0.2), 0.0, 0.75),
             (L('spark-shower-across-steel-grating', 1 + v, -3, dur=0.5, hp=1500, lp=9000, env=dn, fout=0.2), 0.0, 0.5),
             (L('plasma-vent-hiss', 3, -4, dur=0.5, bp=(900, 5000), env=dn, fout=0.2), 0.0, 0.25),
             (L('water-hissing-on-stove-coals-low-simmer-loop', 2, 0, start=2.0, dur=0.7, hp=150, lp=1100, env=dn, fout=0.2), 0.0, 0.35)]
    for k in range(7):
        parts.append((L('arcade-cracker-pop', 1 + k % 3, 7 + float(rng.uniform(-2, 2)), dur=0.05, hp=1200, fout=0.025),
                      0.02 + 0.075 * k + float(rng.uniform(0, 0.03)), 0.45 * float(rng.uniform(0.6, 1.0)) * (1 - 0.08 * k)))
    return mix(sec, *parts)


@sound('z2_descend', 'boss', -16.0, 2.5, batch=2, room='hall', wet=0.3,
       event='N-00이 방 위에서 내려옴(2.6초, 끝에 origin_roar: 소리는 2.5초로 포효 앞에서 닫힌다)')
def descend(rng, v):
    """거대한 것이 천천히 내려오는 부풂: 넓게 부푸는 울림(녹음, 낮게) + 에너지 칼날 웅웅(녹음, 아주 낮게) + 머리 위를 지나는 바람
    + 맴도는 검 셋의 '휙'(옅게) + 결정 울림이 차오름. 처음은 아크가 쓰러지는 소리 뒤라 작게 시작하고, 끝은 포효에 자리를 비운다."""
    sec = 2.5
    up = lambda n: rise(n, 1.3, 0.1)          # noqa: E731
    hum = L('energy-blade-hum-loop', 1, -7, start=0.5, dur=2.0, lp=1600, env=up, fout=0.3)
    parts = [(L('wide-product-reveal-swell', 2, -4, start=0.1, dur=2.0, env=up, fout=0.3), 0.0, 0.8),
             (hum, 0.0, 0.6),
             (L('heavy-jet-low-doppler-sweep', 2, -5, start=0.3, dur=1.9, lp=3000, fout=0.4), 0.15, 0.3),
             (ring(rng, sec, 0.5, 4.0, 0.7) * up(D.n_of(sec)), 0.0, 0.25),
             (sub(sec, 48, 38, 4.0, 1.2) * up(D.n_of(sec)), 0.0, 0.3)]
    for i, t in enumerate((0.7, 1.35, 1.95)):
        parts.append((L('energy-blade-swing', i + 1, -2 - i * 0.5, start=0.03, dur=0.35, fout=0.15), t, 0.12 + 0.04 * i))
    return mix(sec, *parts)


# ======================= 3 나머지 (순간이동·방벽·기둥·조각·낙하·동료·흡수·검기) =======================
@sound('origin_blink', 'boss', -13.0, 0.42, batch=3, event='순간이동으로 흩어짐(부채 시작), 동료 자리 옮기기')
def blink(rng, v):
    """몸이 결정 빛으로 흩어지는 '츠앗': 유리 가장자리가 휙 베임(녹음) + 포털이 닫히는 '훅'(녹음, 빠르게) + 짧은 줌 바람
    + 결정 반짝 '팅' + 진홍 쉭."""
    sec = 0.42
    return mix(sec,
               (L('glass-edge-whip-cut', 2, -1), 0.0, 0.8),
               peak_at(L('portal-snap-closed', 2, 2, fout=0.15), 0.06, 0.7),
               (L('short-zoom-out-whoosh', 1, 1, dur=0.35, fout=0.15), 0.0, 0.5),
               (L('crystal-pickup-tick', 2, 2, fout=0.12), 0.03, 0.3),
               (L('plasma-vent-hiss', 1, 0, dur=0.3, hp=2000, fout=0.15), 0.0, 0.2),
               (ring(rng, sec, 1.0, 0.18, 0.9), 0.0, 0.15))


@sound('origin_appear', 'boss', -14.0, 0.42, batch=3, event='순간이동으로 나타남(부채 예고 시작), 동료가 옮겨 나타남 (부채 0.49초 안에 끝)')
def appear(rng, v):
    """빛이 모여 몸이 맺히는 '스읍-착': 줌 바람을 거꾸로(모여듦) -> 0.12초에 에너지 셀이 끼워지는 '착'(녹음) + 칼을 뒤로 빼는 쇠 긁힘
    + 결정 '팅'."""
    sec = 0.42
    w = L('short-zoom-out-whoosh', 2, 2, dur=0.14, rev=True, fout=0.005)
    return mix(sec,
               (w, ending_at(w, 0.12), 0.6),
               peak_at(L('energy-cell-seating', 2, 0, fout=0.1), 0.125, 0.7),
               (L('magnetic-sheath-heavy-blade-draw', 2, 1, start=0.08, dur=0.28, fout=0.12), 0.12, 0.55),
               (L('crystal-pickup-tick', 3, 1, fout=0.12), 0.12, 0.3),
               (ring(rng, 0.3, 1.0, 0.15, 0.8), 0.12, 0.2))


@sound('origin_guard', 'boss', -15.0, 2.4, batch=3, event='검 방벽: 검이 2.4초 동안 몸 둘레를 빠르게 돈다')
def guard(rng, v):
    """여섯 자루가 몸 둘레를 빠르게 도는 '휙휙휙-' (Z2-fix 12/15: 예전 판은 칼바람 녹음이 어두워(밝기 250Hz) 낮은 웅웅거림 2.4초뿐,
    1~4kHz 5%라 '칼'이 안 들렸다): 지팡이 휘두름(녹음, 밝은 칼바람) 열두 번이 몸통 + 두 바퀴마다 칼집 쇠 '스릉'(녹음, 높은 쪽만)
    + 회오리 먼지 바람(녹음)을 도는 빠르기로 흔듦 + 에너지 칼날 웅웅(녹음, 작게) + 결정 울림. 끝에서 잦아든다."""
    sec = 2.4
    n = D.n_of(sec)
    tt = np.arange(n) / RATE
    spin = 0.35 + 0.65 * np.sin(2 * np.pi * 3.03 * tt) ** 2
    env = D.env_points(sec, [(0, 0.3), (0.15, 1.0), (2.0, 0.85), (sec, 0.0)])
    hum = S.pad(L('energy-blade-hum-loop', 2, 0, start=1.0, dur=2.4, hp=200, lp=5000, fout=0.3), sec)[:n]
    wind = S.pad(L('dust-whirl-across-dry-soil', 1, 0, dur=1.55, hp=400, fout=0.3), sec)[:n]
    wind2 = S.pad(L('dust-whirl-across-dry-soil', 2, -1, dur=1.2, hp=400, fin=0.2, fout=0.3), sec)
    parts = [(nz(wind * spin), 0.0, 0.3), (wind2[:D.n_of(1.2)] * spin[D.n_of(1.2):D.n_of(2.4)], 1.2, 0.25),
             (nz(hum * spin) * env, 0.0, 0.45),
             (ring(rng, sec, 0.5, 2.5, 0.8) * env, 0.0, 0.15)]
    for i in range(12):
        t = 0.05 + i * 0.165 + float(rng.uniform(-0.012, 0.012))
        parts.append((L('staff-sweep', 1 + i % 3, float(rng.uniform(-1.0, 1.5)), dur=0.3, fout=0.12), t,
                      0.85 * (1.0 if i < 10 else 0.6) * float(rng.uniform(0.8, 1.0))))
        if i % 2 == 0:
            parts.append((L('magnetic-sheath-heavy-blade-draw', 1 + (i // 2) % 3, 2 + float(rng.uniform(-1, 1)), start=0.1,
                            dur=0.2, hp=1800, fout=0.1), t + 0.04, 0.2))
    return mix(sec, *parts) * env


@sound('origin_pillar', 'impact', -9.5, 0.6, batch=3, room='hall', wet=0.2, event='결정 기둥이 바닥을 뚫고 솟음(0.12초)')
def pillar(rng, v):
    """결정 기둥이 바닥을 뚫고 솟는 '콰직-쩡': 언 웅덩이가 깨지며 튀는 '콰직'(녹음) + 돌이 쪼개짐 + 둔탁한 '쿵'(ElevenLabs)
    + 0.12초 솟는 동안 쇠 긁힘 + 결정 울림 + 낮은 받침."""
    sec = 0.6
    return mix(sec,
               peak_at(L('frozen-shallow-pool-hard-impact-and-scatter', 1, -2, start=0.12, dur=0.55, fout=0.25), 0.004, 0.9),
               (L('stone-cairn-first-piece-gives-way', 1, -1, dur=0.5, fout=0.2), 0.0, 0.6),
               (L('el:_thud__a__3', 1, -1, dur=0.3), 0.0, 0.6),
               (L('magnetic-sheath-heavy-blade-draw', 3, 3, start=0.08, dur=0.18, hp=800, fout=0.06), 0.01, 0.35),
               (L('glass-guard-screen-glancing-projectile-hit', 2, -1, dur=0.4, fout=0.2), 0.1, 0.3),
               (ring(rng, sec, 1.0, 0.3, 0.8), 0.1, 0.25),
               (sub(sec, 100, 45, 0.08), 0.0, 0.4))


@sound('origin_pillar_break', 'material', -13.0, 0.4, variants=3, batch=3, event='기둥이 깨짐(검·시간·조각 기둥), 대검이 깨짐')
def pillar_break(rng, v):
    """결정 기둥이 깨지는 '쨍그랑': 단단한 유리판이 깨져 흩어짐(녹음) + 항아리가 타일에 깨짐(높은 파편) + 결정 조각이 튐 + '팅'."""
    s, st = SEEDS[v], ST[v]
    sec = 0.4
    return mix(sec,
               (L('glass-guard-screen-hard-impact-and-scatter', s, -2 + st, dur=0.38, fout=0.15), 0.0, 1.0),
               (L('jar-shatter-on-tile', s, -3 + st, dur=0.35, lp=10000, fout=0.15), 0.0, 0.45),
               (L('stone-cairn-first-piece-gives-way', s, st, dur=0.3, fout=0.15), 0.0, 0.45),
               (L('crystal-pickup-tick', s, 1 + st, fout=0.12), 0.01, 0.25),
               (L('el:_thud__a__5', 1, st, dur=0.2), 0.0, 0.3))


@sound('origin_chunk_throw', 'enemy', -15.0, 0.32, variants=3, batch=3, event='조각 던지기: 결정 덩어리를 던짐(0.32초 간격 3~4개)')
def chunk_throw(rng, v):
    """무거운 결정 덩어리를 던지는 '훙': 무거운 휘두름(녹음) + 낮은 휙(ElevenLabs) + 결정 덩어리가 덜그럭(유리병) + 진홍 쉭."""
    s, st = SEEDS[v], ST[v]
    sec = 0.32
    return mix(sec,
               (L('melee-swing', s, -3 + st, dur=0.3, fout=0.12), 0.0, 0.9),
               (L(('el:_lowwhoosh__a__3', 'el:_lowwhoosh__a__4', 'el:_lowwhoosh__a__5')[v], 1, st, dur=0.3, fout=0.12), 0.0, 0.6),
               (L('glass-jars-nudged-on-a-shelf', s, -2 + st, start=0.15, dur=0.15, fout=0.08), 0.0, 0.3),
               (L('plasma-vent-hiss', s, st, dur=0.25, hp=2500, fout=0.12), 0.02, 0.15))


@sound('origin_chunk_land', 'impact', -11.0, 0.34, variants=3, batch=3, event='조각이 떨어진 자리에 닿음(작은 기둥이 솟음)')
def chunk_land(rng, v):
    """결정 덩어리가 바닥에 박히며 작은 기둥이 솟는 '쿵-짱': 돌무더기 충격(녹음) + 벽돌 모서리가 깨져 흩어짐 + 유리판 충격(결정)
    + 둔탁한 '쿵'(ElevenLabs)."""
    s, st = SEEDS[v], ST[v]
    sec = 0.34
    return mix(sec,
               (L('rock-pile-impact', s, -2 + st, dur=0.3, fout=0.12), 0.0, 0.8),
               peak_at(L('clay-brick-corner-hard-impact-and-scatter', s, -1 + st, start=0.1, dur=0.3, fout=0.15), 0.004, 0.6),
               (L('glass-guard-screen-hard-impact-and-scatter', s, 1 + st, dur=0.3, fout=0.15), 0.004, 0.45),
               (L(('el:_thud__a__1', 'el:_thud__a__6', 'el:_thud__a__3')[v], 1, st, dur=0.25), 0.0, 0.6),
               (sub(sec, 100, 50, 0.06), 0.0, 0.3))


@sound('origin_meteor', 'impact', -10.0, 0.55, variants=3, batch=3, room='hall', wet=0.15,
       event='결정 낙하: 큰 결정이 바닥에 떨어짐(0.16초 간격 다섯)')
def meteor(rng, v):
    """큰 결정이 내리꽂히는 '콰앙-쨍': 분수대 돌 테두리가 깨지는 충격(녹음) + 폭발 몸통(ElevenLabs, 작게) + 결정 판이 깨져 흩어짐
    + 돌무더기 + 결정 울림 + 낮은 받침."""
    s, st = SEEDS[v], ST[v]
    sec = 0.55
    return mix(sec,
               (L('concrete-fountain-rim-hard-impact-and-scatter', s, -2 + st, dur=0.5, fout=0.2), 0.0, 0.8),
               peak_at(L(('el:_boom__a__2', 'el:_boom__a__4', 'el:_boom__a__5')[v], 1, st, hp=60, fout=0.25), 0.008, 0.4),
               (L('glass-guard-screen-hard-impact-and-scatter', s, st, dur=0.45, fout=0.2), 0.0, 0.75),
               (L('jar-shatter-on-tile', s, -4 + st, dur=0.3, lp=9000, fout=0.15), 0.004, 0.3),
               (L('rock-pile-impact', s, -3 + st, dur=0.4, fout=0.2), 0.0, 0.4),
               (ring(rng, sec, 1.0, 0.25, 0.8), 0.0, 0.18),
               (sub(sec, 80, 40, 0.1), 0.0, 0.25))


@sound('origin_summon', 'boss', -11.0, 0.6, batch=3, room='hall', wet=0.2, event='동료 실험체가 나타남(무리마다 한 번), 되살아남')
def summon(rng, v):
    """결정 몸이 빛 속에서 맺히는 '우웅-쨍': 포털이 펼쳐짐(녹음, 빠르게) + 서리 주문의 반짝임(결정) + 에너지 셀 '착'
    + 결정 울림 + 진홍 숨."""
    sec = 0.6
    return mix(sec,
               (L('portal-unfold', 1, 4, start=0.2, dur=0.75, fout=0.2), 0.0, 0.8),
               (L('frost-spell-cast', 2, -2, dur=0.55, lp=9000, fout=0.25), 0.05, 0.35),
               peak_at(L('energy-cell-seating', 3, -1, fout=0.1), 0.25, 0.5),
               (ring(rng, sec, 1.0, 0.35, 0.8), 0.2, 0.3),
               (L('plasma-vent-hiss', 2, -2, dur=0.5, hp=1500, fout=0.2), 0.0, 0.15))


@sound('origin_absorb_stream', 'boss', -13.0, 1.1, batch=3, room='hall', wet=0.2,
       event='쓰러진 동료의 결정이 N-00에게 빨려 들기 시작(1.1초)')
def absorb_stream(rng, v):
    """결정 조각이 줄지어 빨려 드는 '스르르르-': 유리 조각이 미끄러지는 소리를 거꾸로(모여듦, 녹음) + 프리즘 충전 울림(낮은 쪽 덜기)
    + 진홍 쉭 + 결정 울림이 차오름."""
    sec = 1.1
    up = lambda n: rise(n, 1.4, 0.2)          # noqa: E731
    g = L('glass-guard-screen-fragments-skipping-across', 3, 1, dur=1.05, rev=True, fout=0.01)
    return shaped(mix(sec,
                      (g, ending_at(g, sec - 0.02), 0.9),
                      (L('prism-repeater-capacitor-charge-loop', 2, 2, dur=1.1, hp=150, fout=0.15), 0.0, 0.5),
                      (L('plasma-vent-hiss', 3, -1, dur=1.05, hp=1800, fout=0.2), 0.0, 0.25),
                      (ring(rng, sec, 1.0, 2.0, 0.8), 0.0, 0.2)), up)


@sound('origin_absorb', 'boss', -11.0, 0.7, batch=3, room='hall', wet=0.2, event='결정이 N-00 몸에 다 들어옴(자기 게이지 +10)')
def absorb(rng, v):
    """결정이 몸에 다 들어와 맺히는 '훅-징': 에너지 방패에 맞는 '훅'(녹음) + 에너지 '지잉'(ElevenLabs) + 셀이 끼워짐 + 결정 울림 길게."""
    sec = 0.7
    return mix(sec,
               (L('energy-shield-direct-body-impact', 1, -2, fout=0.25), 0.0, 0.8),
               (L('el:_energy__a__4', 1, -1, fout=0.3), 0.0, 0.6),
               (L('energy-cell-seating', 1, -2, fout=0.12), 0.0, 0.4),
               (ring(rng, sec, 0.5, 0.45, 0.8), 0.0, 0.35),
               (sub(sec, 90, 50, 0.12), 0.0, 0.3))


@sound('origin_revive', 'gauge', -13.0, 1.4, batch=3, room='hall', wet=0.25, event='N-08이 결정 등불로 동료를 되살리기 시작(3초)')
def revive(rng, v):
    """결정 등불이 켜지며 기운을 불어넣는 '우우웅-': 회복 주문이 피어남(녹음) + 넓게 부푸는 울림(녹음, 높게) + 서리 반짝임
    + 결정 울림이 오래 남음. 진홍이 아닌 맑은 쪽(동료의 등불)."""
    sec = 1.4
    return mix(sec,
               (L('healing-spell-bloom', 1, -1, fout=0.3), 0.0, 0.8),
               (L('wide-product-reveal-swell', 3, 2, start=0.6, dur=1.1, fout=0.4), 0.0, 0.5),
               (L('frost-spell-cast', 3, -2, dur=1.0, lp=9000, fout=0.4), 0.1, 0.25),
               (ring(rng, sec, 1.0, 0.8, 0.9), 0.0, 0.3))


@sound('origin_ally_windup', 'windup', -14.0, 0.42, batch=3, event='동료 실험체 공격 예고(0.5~0.8초, 0.42초 안에 끝)')
def ally_windup(rng, v):
    """결정 조각을 쥐어 당기는 '끼릭-지잉': 유리병 뚜껑을 비틀어 닫는 마찰(녹음) + 에너지 칼날이 켜짐(작게) + 결정 '팅'."""
    sec = 0.42
    return mix(sec,
               (L('glass-jar-lid-spun-home', 1, 1, dur=0.38, fout=0.15), 0.0, 0.8),
               (L('energy-blade-ignite', 3, 3, dur=0.38, hp=600, fout=0.15), 0.0, 0.5),
               (L('crystal-pickup-tick', 1, 2, fout=0.1), 0.2, 0.3))


@sound('origin_ally_throw', 'enemy', -15.0, 0.22, variants=3, batch=3, event='N-05·N-08이 결정 조각을 던짐')
def ally_throw(rng, v):
    """작은 결정 조각을 던지는 '휙-팅': 가벼운 칼 휘두름(녹음) + 결정 '팅' + 진홍 쉭 조금."""
    s, st = SEEDS[v], ST[v]
    sec = 0.22
    return mix(sec,
               (L('light-blade-swish', s, st, dur=0.2, fout=0.08), 0.0, 1.0),
               (L('melee-swing', s, 2 + st, dur=0.2, fout=0.08), 0.0, 0.5),
               (L('crystal-pickup-tick', s, 2 + st, fout=0.08), 0.0, 0.3),
               (L('plasma-vent-hiss', s, st + 2, dur=0.16, hp=2500, fout=0.08), 0.01, 0.12))


@sound('origin_bolt_pop', 'material', -16.0, 0.2, variants=3, batch=3, event='동료가 던진 조각이 벽·주인공에 닿아 깨짐')
def bolt_pop(rng, v):
    """작은 결정 조각이 깨지는 '착-짜글': 단단한 도자기가 두 번 깨지는 '착'(녹음) + 유리 부스러기 + 에너지 셀이 깨져 빠짐."""
    s, st = SEEDS[v], ST[v]
    sec = 0.2
    return mix(sec,
               (L('critical-hit-hard-ceramic-doublet', s, -1 + st, fout=0.06), 0.0, 0.8),
               (L('arcade-elimination-glass-grit-seal', s, st, dur=0.18, fout=0.08), 0.0, 0.55),
               (L('hard-shell-energy-cell-cracks-loose', s, st, start=0.18, dur=0.15, fout=0.08), 0.0, 0.4),
               (L('el:_thud__a__4', 1, 2 + st, dur=0.12), 0.0, 0.3))


@sound('origin_ally_fall', 'enemy', -11.0, 0.55, batch=3, event='동료 실험체가 쓰러져 결정 더미로 굳음')
def ally_fall(rng, v):
    """몸이 쓰러져 결정으로 굳는 '털썩-쩌적': 빈 상자 위로 무겁게 쓰러짐(녹음) + 둔탁한 몸 + 결정이 굳으며 금 가는 소리(도자기)
    + 결정 반짝."""
    sec = 0.55
    return mix(sec,
               (L('heavy-fall-onto-empty-crates', 1, -3, dur=0.45, fout=0.2), 0.0, 0.8),
               (L('dull-torso-hit-followed-by-cloth', 2, -2, dur=0.3, fout=0.12), 0.0, 0.5),
               peak_at(L('ceramic-pot-cracked-under-pressure', 2, -2, start=0.2, dur=0.3, fout=0.12), 0.2, 0.5),
               (L('frost-spell-cast', 1, -3, dur=0.4, lp=8000, fout=0.2), 0.15, 0.2))


@sound('n1_qi_charge', 'boss', -14.0, 0.85, batch=3, room='hall', wet=0.2,
       event='N-00 검기 날리기 모음: 검 여섯이 떨며 달아오른다 (3페이즈는 0.71초 뒤 내리찍음)')
def qi_charge(rng, v):
    """여섯 자루가 떨며 달아오르는 '지이이잉-' (Z2-fix 12/15: 예전 판은 120Hz~1kHz가 83%라 웅웅거림만 있고 차오르는 '잉'이 묻혔다):
    동력 코어가 돌아 오르는 소리(Lumina 설계, 오르는 음)가 몸통 + 에너지 칼날 웅웅(녹음)을 떨림으로 흔듦 + 칼을 숫돌에 가는 쇠 긁힘(녹음,
    높은 쪽) + 오를수록 높아지는 쇠 울림 셋(ElevenLabs, 0·+3·+6반음) + 진홍 전기 '파직' 셋(Lumina) + 결정 울림. 0.7초쯤 가장 크고
    (3페이즈 내리찍음) 0.85초에 닫힌다."""
    sec = 0.85
    n = D.n_of(sec)
    tt = np.arange(n) / RATE
    shake = 0.7 + 0.3 * np.sin(2 * np.pi * (18 + 14 * tt) * tt)
    env = D.env_points(sec, [(0, 0.25), (0.7, 1.0), (sec, 0.6)])
    hum = S.pad(L('energy-blade-hum-loop', 3, 1, start=2.0, dur=0.85, lp=4000, fout=0.05), sec)[:n]
    parts = [(L('power-core-spool-up', 2, 0, dur=0.8, fout=0.08), 0.0, 0.65),
             (nz(hum * shake), 0.0, 0.4),
             (L('sharpen-garden-blade', 1, -1, dur=0.8, hp=1200, fout=0.15), 0.0, 0.5),
             (L('capacitor-charge-up', 3, -3, dur=0.8, fout=0.1), 0.0, 0.25),
             (ring(rng, sec, 0.5, 1.5, 0.9), 0.0, 0.15)]
    for k, (t, f) in enumerate(((0.12, 0), (0.36, 3), (0.56, 6))):
        parts.append((L('el:_steelring__a__%d' % (2 + k), 1, f, dur=0.35, hp=900, fout=0.2), t, 0.15 + 0.04 * k))
    for k, t in enumerate((0.3, 0.5, 0.64)):
        parts.append((L('electrical-arc-snap', 1 + k, -2, dur=0.09, hp=1500, fout=0.05), t, 0.18 + 0.04 * k))
    return mix(sec, *parts) * env


@sound('n1_qi_slash', 'impact', -9.5, 0.9, batch=3, room='hall', wet=0.2,
       event='N-00 검기 날리기: 바닥을 내리찍어 검기가 달려 나간다')
def qi_slash(rng, v):
    """여섯 자루가 바닥을 내리찍고 검기가 달려 나가는 '콰앙-촤아아': 돌무더기 충격(녹음) + 폭발 몸통(ElevenLabs) + 쇠 '깡'
    + 에너지 날 휘두름 둘(달려 나감) + 플라스마 쉭(진홍) + 궁극기 꼬리."""
    sec = 0.9
    return mix(sec,
               (L('rock-pile-impact', 1, -3, dur=0.5, fout=0.2), 0.0, 0.8),
               peak_at(L('el:_boom__a__6', 1, 0, hp=60, fout=0.3), 0.008, 0.45),
               (L('steel-parry-and-release', 2, -1, dur=0.3, fout=0.15), 0.0, 0.7),
               (L('energy-blade-swing', 3, -1, start=0.02, dur=0.45, fout=0.2), 0.03, 1.0),
               (L('energy-blade-swing', 1, 1, start=0.02, dur=0.4, fout=0.2), 0.08, 0.6),
               (L('el:swing_dash__a__3', 1, -2, dur=0.45, fout=0.2), 0.05, 0.5),
               (L('plasma-vent-hiss', 3, -1, dur=0.7, hp=1500, fout=0.3), 0.04, 0.3),
               (L('el:_ulttail__a__3', 1, -2, dur=0.85, fout=0.4), 0.02, 0.3),
               (sub(sec, 90, 40, 0.12), 0.0, 0.25))


# ======================= 4 주인공 '원형의 검' b1_* (B1 합성판을 같은 길로) =======================
# 주인공의 검이라 N-00의 진홍(플라스마 쉭·결정 1245Hz)을 쓰지 않는다: 사용자가 합격을 준 주인공 소리의 E3 ElevenLabs 층(휘두름·철파이프
# 타격·궁극기)과 칼날 녹음, 쇠 울림으로. 길이·이름·크기는 B1 그대로(tools/make_sfx_b1.py, 예전 판은 assets/sfx_v6_s5).
@sound('b1_air_shot', 'swing', -14.0, 0.28, batch=4, event='공중 평타 검 쏘기: 여섯 자루가 조준한 쪽으로 잇달아 쏘아짐')
def b1_air_shot(rng, v):
    """여섯 자루가 18ms 간격으로 잇달아 쏘아지는 '슈슈슉': 가벼운 칼 휘두름 여섯(녹음, 자루마다 높이·크기 조금씩) + 앞으로 뻗는 에너지 날
    + 쇠 울림 짧게(ElevenLabs)."""
    sec = 0.28
    parts = [(L('energy-blade-swing', 1, 2, start=0.02, dur=0.26, fout=0.1), 0.0, 0.7),
             (L('el:_steelring__a__2', 1, 3, dur=0.2, fout=0.12), 0.0, 0.2)]
    for i in range(6):
        parts.append((L('light-blade-swish', 1 + i % 3, 1.5 + 0.4 * i + float(rng.uniform(-0.3, 0.3)), dur=0.12, fout=0.05),
                      0.018 * i, 0.4 * float(rng.uniform(0.8, 1.0))))
    return mix(sec, *parts)


@sound('b1_enh1_gather', 'swing', -15.0, 0.16, batch=4, event='강화 1단계: 여섯 자루가 조준점 둘레로 흩어져 모임 (0.13초 뒤 터짐)')
def b1_enh1_gather(rng, v):
    """짧게 빨려 드는 '스읍': 줌 바람을 거꾸로(녹음) + 에너지 날을 거꾸로 + 끝에 쇠 '틱'. 0.13초 뒤 터짐(b1_enh1_burst)으로 이어진다."""
    sec = 0.16
    w = L('short-zoom-out-whoosh', 3, 3, dur=0.15, rev=True, fout=0.005)
    e = L('energy-blade-swing', 2, 4, dur=0.14, rev=True, fout=0.005)
    return mix(sec, (w, ending_at(w, 0.155), 0.9), (e, ending_at(e, 0.155), 0.5),
               (L('crystal-pickup-tick', 2, 3, dur=0.06, fout=0.03), 0.1, 0.25))


@sound('b1_enh1_burst', 'impact', -10.0, 0.50, batch=4, event='강화 1단계 모여 터지기: 한가운데로 꽂히며 한 번 터짐')
def b1_enh1_burst(rng, v):
    """여섯 자루가 한 점에 꽂혀 터지는 '쾅': 철파이프 돌진 타격(합격한 ElevenLabs) + 쇠끼리 맞부딪는 패리(녹음, 높게) + 쇠 덜컹(ElevenLabs)
    + 폭발 몸통 작게 + 칼날 '싱'."""
    sec = 0.5
    return mix(sec,
               peak_at(L('el:impact_pipe_dash__b__1', 1, 1, fout=0.2), 0.008, 1.0),
               (L('steel-parry-and-release', 2, 2, dur=0.3, fout=0.15), 0.0, 0.6),
               peak_at(L('el:_clunk__a__1', 1, 0, fout=0.15), 0.006, 0.45),
               peak_at(L('el:_boom__a__2', 1, 2, hp=60, fout=0.25), 0.01, 0.4),
               (L('el:_steelring__a__1', 1, 2, dur=0.45, fout=0.25), 0.0, 0.25))


@sound('b1_storm_spin', 'swing', -13.0, 0.66, batch=4, event='강화 2단계 검 폭풍: 여섯 자루가 조준점 둘레를 두 바퀴 돎(0.27초에 한 바퀴)')
def b1_storm_spin(rng, v):
    """두 바퀴 도는 칼바람 '휘익-휘익' (Z2-fix 12/15: 예전 판은 낮은 휙 둘이라 밝기 550Hz, 1~4kHz 4%로 '칼'이 아니라 '바람'이었다):
    바퀴마다 지팡이 휘두름(녹음, 밝은 칼바람)이 몸통 + 대시 휘두름(ElevenLabs) + 에너지 날(녹음) + 낮은 휙(ElevenLabs, 작게)
    + 칼집 쇠 '스릉'(녹음, 높은 쪽) 바퀴마다. 바퀴에 맞춰 커졌다 작아진다."""
    sec = 0.66
    t = np.arange(D.n_of(sec)) / RATE
    wob = 0.45 + 0.55 * np.sin(2 * np.pi * t / 0.27 - np.pi / 2) ** 2
    parts = []
    for k, t0 in enumerate((0.0, 0.27)):
        parts += [(L('staff-sweep', 1 + k, 0.5 * k, dur=0.32, fout=0.12), t0 + 0.02, 0.85),
                  (L(('el:_lowwhoosh__a__3', 'el:_lowwhoosh__a__5')[k], 1, 1, dur=0.36, fout=0.12), t0, 0.35),
                  (L('el:swing_dash__a__4', 1, 1 + k, start=0.08, dur=0.32, fout=0.12), t0 + 0.03, 0.45),
                  (L('energy-blade-swing', 1 + k, 1 + k, start=0.02, dur=0.32, fout=0.12), t0 + 0.05, 0.4),
                  (L('magnetic-sheath-heavy-blade-draw', 2 + k, 2, start=0.1, dur=0.22, hp=1600, fout=0.1), t0 + 0.08, 0.25)]
    return mix(sec, *parts) * wob * np.clip((sec - t) / 0.06, 0, 1)


@sound('b1_storm_cut', 'material', -15.0, 0.20, variants=3, batch=4, event='검 폭풍: 도는 검이 한 번 벰 (네 번)')
def b1_storm_cut(rng, v):
    """짧고 가벼운 '챙': 칼날이 무는 '칙'(녹음) + 쇠 패리(녹음, 높게) + 쇠 울림 짧게. 네 번 이어도 흐려지지 않게 꼬리가 없다."""
    s, st = SEEDS[v], ST[v]
    sec = 0.2
    return mix(sec,
               (L('blade-checks-on-timber', s, st, dur=0.15, fout=0.07), 0.0, 0.9),
               (L('steel-parry-and-release', s, 3 + st, dur=0.15, fout=0.08), 0.0, 0.5),
               (L('light-blade-swish', s, 2 + st, dur=0.1, fout=0.05), 0.0, 0.3),
               (L('el:_thud__a__4', 1, 2 + st, dur=0.12), 0.0, 0.3))


@sound('b1_storm_end', 'big', -10.0, 0.70, batch=4, room='hall', wet=0.18, event='검 폭풍 끝: 여섯 자루가 한가운데로 꽂히며 크게 터짐')
def b1_storm_end(rng, v):
    """여섯 자루가 30ms에 걸쳐 조여 들어 꽂히는 '차차착-쾅': 칼날이 무는 '칙' 여섯(녹음) -> 처형 철파이프 '깡'(합격한 ElevenLabs)
    + 철파이프 돌진 타격 + 금빛 쇠 울림 길게 + 폭발 몸통 + 바람이 빠져나감."""
    sec = 0.7
    parts = [(L('blade-checks-on-timber', 1 + i % 3, 1 + 0.3 * i, dur=0.12, fout=0.06), 0.005 * i, 0.3) for i in range(6)]
    parts += [peak_at(L('el:exec_pipe_clang__a__1', 1, 0, dur=0.65, hp=50, fout=0.3), 0.032, 0.9),
              peak_at(L('el:impact_pipe_dash__a__1', 1, 0, fout=0.25), 0.032, 0.7),
              (L('el:_steelring__a__3', 1, 1, dur=0.65, fout=0.35), 0.03, 0.35),
              peak_at(L('el:_boom__a__4', 1, 1, hp=60, fout=0.3), 0.035, 0.45),
              (L('short-zoom-out-whoosh', 1, -2, dur=0.4, fout=0.2), 0.08, 0.25)]
    return mix(sec, *parts)


@sound('b1_ult_swell', 'big', -12.0, 0.62, batch=4, room='hall', wet=0.25, event='궁극기: 머리 위 하늘에 수십 자루가 맺힘')
def b1_ult_swell(rng, v):
    """하늘에 수십 자루가 차례로 맺히는 '스르르릉-': 칼집에서 뽑는 쇠 긁힘(녹음)이 높이를 올리며 여섯 번 겹쳐 쌓임 + 넓게 부푸는 울림
    (녹음) + 쇠 울림이 아래에서 위로(ElevenLabs) + 커지는 바람. N-00 감옥(한 점 '착')과 갈린다."""
    sec = 0.62
    up = lambda n: rise(n, 1.4, 0.25)          # noqa: E731
    parts = [(L('wide-product-reveal-swell', 1, 1, start=0.5, dur=0.62, env=up, fout=0.08), 0.0, 0.6),
             (L('el:pipe_ult_blink__a__2', 1, -1, fout=0.2), 0.0, 0.35)]
    for i in range(6):
        parts.append((L('magnetic-sheath-heavy-blade-draw', 1 + i % 3, 1 + 1.2 * i, start=0.08, dur=0.3, fout=0.12), 0.07 * i,
                      0.22 + 0.03 * i))
    for i, f in enumerate((-3, 0, 3)):
        parts.append((L('el:_steelring__a__%d' % (2 + i), 1, f, dur=0.5, fout=0.25), 0.12 + 0.14 * i, 0.2))
    return mix(sec, *parts)


@sound('b1_ult_rain', 'impact', -12.0, 0.42, batch=4, event='궁극기: 하늘의 검이 화면 안 적 모두에게 한 번 쏟아짐 (네 번)')
def b1_ult_rain(rng, v):
    """빽빽한 '타타타탁': 칼날이 무는 '칙' 열(녹음, 0.15초 안에 점점 성기게) + 돌무더기 '툭'(녹음) + 둔탁한 '쿵'(ElevenLabs) + 쇠 울림 낮게."""
    sec = 0.42
    parts = [(L('rock-pile-impact', 2, 0, dur=0.35, fout=0.15), 0.0, 0.6),
             (L('el:_thud__a__5', 1, 0, dur=0.3), 0.0, 0.6),
             (L('el:_steelring__a__4', 1, -2, dur=0.35, fout=0.2), 0.0, 0.25)]
    at = 0.0
    for i in range(10):
        parts.append((L('blade-checks-on-timber', 1 + i % 3, float(rng.uniform(-1.5, 2.0)), dur=0.1, fout=0.05), at,
                      0.45 * float(rng.uniform(0.6, 1.0))))
        at += 0.003 + 0.0006 * i * i                     # 0.15초 안에 점점 성기게
    return mix(sec, *parts)


@sound('b1_ult_great', 'big', -9.0, 1.10, batch=4, room='hall', wet=0.25, event='궁극기 마무리: 주인공의 대검이 떨어져 꽂히고 빛기둥이 섬')
def b1_ult_great(rng, v):
    """주인공 대검의 '콰앙-우웅': 철파이프 궁극기 마무리(합격한 ElevenLabs) + 건틀릿 궁극기 충돌(ElevenLabs) + 쇠판에 박히는 '쾅'(녹음)
    + 대장간 모루 낮게 + 쇠 울림 길게 + 바위가 무너져 미끄러짐. N-00 대검(결정·진홍)과 갈리는 주인공 쪽 쇠."""
    sec = 1.1
    return mix(sec,
               peak_at(L('el:ult_final_pipe__a__1', 1, 0, dur=1.05, hp=40, fout=0.5), 0.01, 0.8),
               peak_at(L('el:ult_gauntlet_crash__a__1', 1, 0, fout=0.25), 0.01, 0.6),
               (L('steel-tunnel-liner-hard-impact-and-scatter', 2, -2, dur=1.0, fout=0.45), 0.0, 0.8),
               (L('blacksmith-anvil-strike', 2, -5, dur=0.5, fout=0.25), 0.0, 0.45),
               (L('el:_steelring__a__1', 1, -5, dur=1.05, fout=0.5), 0.0, 0.35),
               (L('stone-rubble-slide-after-collapse', 2, 0, dur=0.9, hp=60, fout=0.4), 0.06, 0.3))


# ======================= 묶음 5: 문 (Z2-fix, 12/15) =======================
# 사용자(12/15): "문 열릴 때 소리도 추가해줘". F3-fix의 문 그림(effects.doors_open, 0.9초): 0.05초 창살에 흰 금 -> 0.22~0.35초
# 조각나 떨어짐 -> 0.75초까지 흩어짐. 방의 마지막 적 소리(kill_last, -9 dB, 깊은 일격+종)와 같은 순간에 나니 작게(-17),
# 낮은 쪽은 비우고(kill_last 몫) 걸쇠·쇠 조각이 그 위 가운데·높은 쪽에 놓인다.

def _door(rng, v, heavy):
    s, st = SEEDS[v % 3], ST[v % 3] - (2.5 if heavy else 0.0)
    sec = 1.0 if heavy else 0.8
    parts = [(L('checkpoint-gate-stamped-shut', s, st, dur=0.2, hp=250, fout=0.08), 0.0, 0.75),          # 걸쇠가 튀어 풀림 '철컥'
             (L('heritage-rail-coach-door-unlatches', s, st, start=0.03, dur=0.3, hp=120, fout=0.12), 0.0, 0.55),
             (L('el:_steelring__a__%d' % (2 + v % 3), 1, 4 + st, dur=0.35, hp=900, fout=0.2), 0.04, 0.18),   # 금 가는 쇠의 '칭'
             (L('chain-rattle-short', s, -3 + st, start=0.05, dur=0.55, hp=500, lp=9000, fout=0.25), 0.2, 0.45),  # 창살 조각이 떨어짐
             (L('airframe-compartment-lock-bar-seats', s, -2 + st, start=0.33, dur=0.25, hp=400, fout=0.1), 0.42, 0.25),  # 바닥에 닿는 쇠막대
             (L('heritage-rail-coach-door-slides-open', s, st - 2, start=0.15, dur=0.65, hp=90, lp=2200, fin=0.12, fout=0.3,
                env=lambda n: fall(n, 1.2)), 0.06, 0.3)]                                                     # 무거운 것이 밀려 열림
    if heavy:                                                                                                # 보스·관문·황금방: 한 단계 무겁게
        parts += [(L('armored-hatch-latch-dogs-engage', s, -3, dur=0.18, hp=150, fout=0.08), 0.0, 0.6),
                  (L('el:_thud__a__%d' % (3 + v % 2), 1, -4, dur=0.4, hp=70, fout=0.2), 0.0, 0.35),
                  (L('heavy-metal-door-slam', s, -4, start=0.3, dur=0.6, hp=110, lp=1800, fin=0.08, fout=0.3), 0.12, 0.35),
                  (sub(0.4, 70, 45, 0.1, 1.3), 0.0, 0.1)]
    return mix(sec, *parts)


@sound('z2_door_open', 'material', -17.0, 0.8, variants=3, batch=5, room='hall', wet=0.22,
       event='방을 치워 잠긴 문의 붉은 쇠창살이 부서지며 열림 (effects.doors_open과 같은 프레임)')
def door_open(rng, v):
    """걸쇠가 튀어 풀리는 '철컥'(녹음) + 금 가는 쇠의 '칭'(ElevenLabs 쇠 울림, 높게) -> 0.2초 창살 조각이 떨어지는 '차라락'(사슬 녹음)
    -> 쇠막대가 바닥에 닿음 + 그 밑에 무거운 문이 밀려 열리는 낮은 끌림(기차 문 녹음, 낮게) -> 넓은 방 잔향. 낮은 쪽은 비워 둔다."""
    return _door(rng, v, False)


@sound('z2_door_open_heavy', 'material', -15.0, 1.0, variants=2, batch=5, room='hall', wet=0.28,
       event='보스·관문 방을 깼을 때, 또는 그 방을 깨서 황금방이 열릴 때 문이 열림 (한 단계 무겁게)')
def door_open_heavy(rng, v):
    """door_open을 2.5반음 낮추고 장갑 해치 걸쇠 '텅'(녹음) + 둔탁한 '쿵'(ElevenLabs) + 무거운 쇠문이 끝까지 밀리는 울림(녹음) + 낮은 받침."""
    return _door(rng, v, True)


@sound('z2_door_close', 'material', -19.0, 0.5, variants=3, batch=5, room='hall', wet=0.18,
       event='싸울 방에 들어서는 순간 문에 붉은 쇠창살이 내려와 잠김 (방이 잠기는 프레임)')
def door_close(rng, v):
    """창살이 떨어져 박히는 '철커덩': 해치 걸쇠 '텅'(녹음) + 문 닫힘(녹음, 낮게 거름) + 걸쇠 '착'(녹음) + 사슬 짧게. 작다(싸움 시작 신호)."""
    s, st = SEEDS[v], ST[v]
    return mix(0.5,
               (L('armored-hatch-latch-dogs-engage', s, st, dur=0.16, hp=200, fout=0.07), 0.0, 0.8),
               (L('room-door-slam', s, st, dur=0.4, hp=160, lp=2500, fout=0.2), 0.0, 0.3),
               (L('checkpoint-gate-stamped-shut', s, -2 + st, dur=0.15, hp=300, fout=0.06), 0.035, 0.4),
               (L('chain-rattle-short', s, -4 + st, start=0.05, dur=0.25, hp=600, fout=0.15), 0.05, 0.25))


# ======================= 굽기 =======================
def file_names(name):
    k = SOUNDS[name]['variants']
    return [name] + [f'{name}_v{i}' for i in range(2, k + 1)]


def render(name, v=0):
    """make_sfx_s5.render와 같은 마무리 (28Hz 아래 덜기 -> 방 잔향 -> 꼬리 페이드 -> 목표 크기·최대 -1.25dBFS -> 앞 무음 당기기)."""
    s = SOUNDS[name]
    _current[0] = name
    rng = D.make_rng('z2', name, v)
    x = np.asarray(s['fn'](rng, v), dtype=float)
    _current[0] = None
    x = S.pad(x, s['sec'])
    x = D.highpass(x, 30)
    if s['room'] != 'dry':
        wet = s['wet'] if s['wet'] is not None else K4.ROOMS[s['room']]['wet']
        if s['variants'] > 1:
            wet *= 0.6
        x = D.reverb(x, K4.room_ir(s['room']), wet)
    x[:max(1, int(RATE * 0.0002))] *= np.linspace(0.0, 1.0, max(1, int(RATE * 0.0002)))
    fo = min(0.12 if s['sec'] > 1.0 else 0.04, s['sec'] * 0.2)
    x = D.fade(x, 0.0, fo)
    y = D.master(x, s['target'], CEILING_DB)
    lead = 1.0 if s['group'] in S.QUICK else 5.0
    if M.measure(y)['lead_ms'] > lead:
        a = np.abs(y)
        j = int(np.argmax(a > a.max() * 0.03))
        y = D.master(S.pad(x[max(0, j - 5):], s['sec']), s['target'], CEILING_DB)
    return y


def origin_of(name):
    srcs = USED.get(name, [])
    lum = any('lumina_z2' in p for p in srcs)
    el = any('elevenlabs' in p for p in srcs)
    return 'z2_mix' if lum and el else ('z2_lumina' if lum else ('z2_elevenlabs' if el else 'z2_synth'))


def manifest_entry(name, old=None):
    s = SOUNDS[name]
    e = dict(group=s['group'], target=s['target'], length=s['sec'], variants=s['variants'], files=file_names(name),
             origin=origin_of(name), sources=USED.get(name, []) + [SRC_CODE + '#' + name], situation=s['event'],
             borrowed=(old or {}).get('borrowed', ''), design=s['design'])
    if old:
        e['s5_origin'] = old.get('origin')
    return e


def backup(doc):
    """예전 판(S5·N1·N2 합성) 파일을 assets/sfx_v6_s5/로 한 번만 복사한다 (이미 있으면 그대로)."""
    os.makedirs(KEEP, exist_ok=True)
    mpath = os.path.join(KEEP, 'MANIFEST.json')
    keep = {'about': 'Z2(2026-12-14)가 다시 만들기 전 N-00 소리(S5·N1·N2 코드 합성). 효과음 듣기 V로 비교(config.SFX_CHAIN v6s5).',
            'sounds': {}}
    if os.path.exists(mpath):
        with open(mpath, encoding='utf-8') as fh:
            keep = json.load(fh)
    changed = False
    for name in SOUNDS:
        if SOUNDS[name]['new'] or name in keep['sounds'] or name not in doc['sounds']:
            continue
        for f in doc['sounds'][name]['files']:
            shutil.copy2(os.path.join(OUT, f + '.wav'), os.path.join(KEEP, f + '.wav'))
        keep['sounds'][name] = doc['sounds'][name]
        changed = True
    if changed:
        with open(mpath, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(keep, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    return keep


def bake(only=None, out=OUT):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(OUT, 'MANIFEST.json')
    with open(path, encoding='utf-8') as fh:
        doc = json.load(fh)
    keep = backup(doc) if out == OUT else None
    done = []
    for name in SOUNDS:
        if only and name not in only:
            continue
        USED.pop(name, None)
        for v, f in enumerate(file_names(name)):
            G.write_wav(os.path.join(out, f + '.wav'), render(name, v))
            done.append(f)
        if out == OUT:
            doc['sounds'][name] = manifest_entry(name, keep['sounds'].get(name))
    if out == OUT:
        doc['z2_names'] = [n for n in SOUNDS if n in doc['sounds'] and doc['sounds'][n]['origin'].startswith('z2_')]
        if 'Z2(' not in doc['about']:
            doc['about'] += (' Z2(2026-12-14, tools/make_sfx_z2.py): N-00 싸움 소리를 녹음 재료(lumina-sfx, origin z2_lumina)와 E3 '
                             'ElevenLabs 층(z2_elevenlabs), 둘을 겹친 것(z2_mix)으로 다시 만들고 빠진 사건 z2_*를 더했다. 예전 합성판은 '
                             'assets/sfx_v6_s5.')
        with open(path, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--batch', type=int, nargs='*')
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    only = set(a.only or [])
    if a.batch:
        only |= {n for n, s in SOUNDS.items() if s['batch'] in a.batch}
    bad = [n for n in only if n not in SOUNDS]
    if bad:
        raise SystemExit(f'모르는 이름: {bad}')
    done = bake(only or None, a.out)
    print(f"Z2 {len(SOUNDS)}종 가운데 {len(only or SOUNDS)}종, 파일 {len(done)}개 -> {a.out}")


if __name__ == '__main__':
    main()
