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
  python tools/make_sfx_z2.py --batch 1          (묶음 하나만: 1 검·자주 나는 것, 2 큰 순간, 3 나머지)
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


def _trim_onset(x, keep_ms=1.0):
    a = np.abs(x)
    if a.max() <= 0:
        return x
    j = int(np.argmax(a > a.max() * 0.03))
    j = max(0, j - int(RATE * keep_ms / 1000))
    return x[j:]


def src(key, seed=1):
    """'el:_boom__a__1'은 ElevenLabs E3 원본, 그 밖은 lumina 재료 id (시드 1~3). 모노 44.1kHz, 앞 무음을 자르고 최대 1로."""
    ck = (key, seed)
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
        x = _trim_onset(np.asarray(x, float))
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
    """재료 한 겹: 자르기 -> 음 높이 -> 거르기 -> 페이드. 최대 1로 맞춘 배열."""
    x = src(key, seed)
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
    """겹 하나를 그 가장 센 순간이 t초에 오도록 놓는다 (D.mix 부분)."""
    return (x, max(0.0, t - int(np.argmax(np.abs(x))) / RATE), g)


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
