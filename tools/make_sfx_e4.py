"""효과음 v6 보완 E4 (2026-11-30). 사용자:
"권총 기본 발사 소리 현재 너무 가벼운 느낌이고, 궁극기도 마지막 발사 강력한 거 날릴때 임팩드가 부족함.
 사슬은 궁극기만 변경하면 될듯. 파이프는 기본공격이랑 궁극기 보완필요"
추가: "차징하는 소리도 다른 걸로 변경하고, 게이지 흡수 시 나는 소리도 다른걸로 변경"

ElevenLabs 크레딧이 0이라(2026-11-30 확인: quota_exceeded, 0 남음) 새 원본 없이 만든다:
- 이미 있는 원본(assets/sfx_src/elevenlabs/ 사용자 원본, elevenlabs_api/ E2, elevenlabs_e3/ E3, 커밋하지 않음)과
  E3에서 구운 파일(assets/sfx_v6_e3/, 이 도구가 덮어쓰기 전에 남긴 사본)을 바탕(겹)으로 쓰고,
- 코드 합성 층(앞 크랙, 중저역 몸통 '쾅', 서브 저음 붐, 쇠파이프 막대 울림 '깡', 찢어지는 굉음, 잔향)을 더해 무게와 임팩트를 만든다.
- 차징(charge_start·charge_full)과 게이지 흡수(orb_absorb·orb_swoop)는 지금과 확실히 다른 소리가 되도록 전부 코드 합성(origin e4_synth).
- 마무리는 v4~v6와 같은 dsp.master(가장 큰 50ms RMS = 목표 크기, 최대 -1.25dBFS).

바꾸는 이름은 E4 표에 있는 것뿐이다. 다른 v6 파일은 바이트 그대로(tests/e4_keep_sha256.json, E3 커밋 7312acf5).

사용:
  python tools/make_sfx_e4.py --backup     (E3판을 assets/sfx_v6_e3/로 복사, 한 번만. 굽기 전에 꼭)
  python tools/make_sfx_e4.py              (E4 이름 모두 굽기 + MANIFEST.json)
  python tools/make_sfx_e4.py --only shot ult_ki_lance
필요: numpy, scipy (게임 실행에는 필요 없다)
"""
import argparse
import json
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sfx_v4 import dsp as D  # noqa: E402
import sfx_metrics as M  # noqa: E402
import make_sfx_v6 as G  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'assets', 'sfx_v6')
E3_KEEP = os.path.join(ROOT, 'assets', 'sfx_v6_e3')
SRC = os.path.join(ROOT, 'assets', 'sfx_src')
RATE = G.RATE
CEILING_DB = G.CEILING_DB
SYNTH_SRC = 'code:tools/make_sfx_e4.py'

# ----- 묶음 (사용자 말 순서, 6·7은 추가 요청) -----
GROUPS = {
    1: ('쌍권총 기본 발사', ('shot', 'shot_fade', 'shot_awake', 'shot_critical', 'shot_big')),
    2: ('쌍권총 궁극기 마지막 발사(기탄포)', ('ult_ki_lance',)),
    3: ('사슬 궁극기', ('ult_cast_chain', 'ult_chain_unbind', 'ult_chain_release', 'ult_chain_volley', 'ult_chain_pull',
                    'ult_chain_gather', 'ult_final_chain')),
    4: ('철파이프 기본 공격', ('swing_1', 'swing_2', 'swing_3', 'impact_pipe', 'impact_pipe_heavy')),
    5: ('철파이프 궁극기', ('ult_cast_pipe', 'pipe_ult_blink', 'pipe_ult_surge', 'ult_final_pipe')),
    6: ('차징', ('charge_start', 'charge_full')),
    7: ('게이지 흡수', ('orb_absorb', 'orb_swoop')),
}
NAMES = tuple(n for _, ns in GROUPS.values() for n in ns)

# 재생 배율 config.SFX_GAIN_V6 (E4에서 바꾸거나 더한 값). 볼륨 상한: 64 x 1.4(SFX_V6_LEVEL) x g <= 128 -> g <= 1.428
GAIN = {'shot': 1.1, 'shot_fade': 1.05, 'shot_awake': 1.1, 'shot_critical': 1.1, 'shot_big': 1.15,
        'ult_ki_lance': 1.42,
        'ult_cast_chain': 1.4, 'ult_chain_unbind': 1.2, 'ult_chain_release': 1.42, 'ult_chain_volley': 1.15,
        'ult_chain_pull': 1.25, 'ult_chain_gather': 1.35, 'ult_final_chain': 1.42,
        'swing_1': 1.1, 'swing_2': 1.1, 'swing_3': 1.1, 'impact_pipe': 1.1, 'impact_pipe_heavy': 1.2,
        'ult_cast_pipe': 1.4, 'pipe_ult_blink': 1.25, 'pipe_ult_surge': 1.3, 'ult_final_pipe': 1.42,
        'charge_start': 1.0, 'charge_full': 1.0, 'orb_absorb': 1.0, 'orb_swoop': 1.0}


# ======================= 재료 =======================
def raw(rel):
    """원본 하나(assets/sfx_src/ 아래 경로) -> 모노 44.1kHz."""
    x, _ = G.load_raw(os.path.join(SRC, rel))
    return x


def e3file(f):
    """E3에서 구운 파일(assets/sfx_v6_e3/<f>.wav, 덮어쓰기 전 사본)."""
    return M.read_wav(os.path.join(E3_KEEP, f + '.wav'))[0]


def e3_entry(name):
    with open(os.path.join(E3_KEEP, 'MANIFEST.json'), encoding='utf-8') as f:
        return json.load(f)['sounds'][name]


def prep(x, hp=40, pitch=0.0, lp=None, shelf=None, onset=True):
    """겹 하나 다듬기: 낮은 음 덜기 -> 음 높이 -> 고역 덜기 -> 소리 시작부터 -> 최대값 1."""
    x = D.highpass(np.asarray(x, float), hp)
    if pitch:
        x = G.pitch(x, pitch)
    if lp:
        x = D.lowpass(x, lp)
    if shelf:
        fc, gdb = shelf
        x = x + (10 ** (gdb / 20) - 1) * D.highpass(x, fc, order=2)
    if onset:
        x = x[max(0, G.onset(x) - int(RATE * 0.0002)):]
    fo = min(len(x) // 4, int(RATE * 0.06))                       # 원본 끝이 잘려 있어도 모서리가 나지 않게 닫는다
    x = x.copy()
    x[len(x) - fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    return x / (np.abs(x).max() + 1e-9)


def lowshelf(x, fc=150, gdb=-8.0):
    """fc 아래를 gdb만큼 덜기 (E3판·붐 원본은 120Hz 아래가 80~90%라 작은 스피커에서 얼굴이 묻힌다. 저음은 합성 붐이 맡는다)."""
    x = np.asarray(x, float)
    y = x + (10 ** (gdb / 20) - 1) * D.lowpass(x, fc, order=2)
    return y / (np.abs(y).max() + 1e-9)


def peak_at(x, win=0.01):
    h = int(RATE * win)
    k = len(x) // h
    e = (x[:k * h].reshape(k, h) ** 2).sum(axis=1)
    return int(np.argmax(e)) * h / RATE


# ----- 코드 합성 층 -----
def crack(rng, sec=0.03, tau=0.004, lo=1800, hi=None, click=0.5):
    """날카로운 앞소리: 아주 빨리 사라지는 밝은 잡음 + 첫 표본 딸깍."""
    n = D.n_of(sec)
    t = D.tvec(n)
    x = rng.standard_normal(n) * np.exp(-t / tau)
    x = D.highpass(x, lo, order=2) if not hi else D.bandpass(x, lo, hi, order=2)
    x[:8] += click * np.array([1, -0.8, 0.6, -0.4, 0.3, -0.2, 0.1, -0.05])
    return x / (np.abs(x).max() + 1e-9)


def body(rng, sec=0.12, f=170, tau=0.035, lp=1100, drive=2.2, ring=0.6):
    """두꺼운 중저역 몸통 '쾅': 저역 통과 잡음 폭발 + 몸통 공진 두 개(f, 1.5f) + 포화."""
    n = D.n_of(sec)
    t = D.tvec(n)
    nz = D.lowpass(rng.standard_normal(n), lp, order=2) * np.exp(-t / tau)
    res = ring * (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 1.52 * t + 0.7)) * np.exp(-t / (tau * 1.3))
    x = nz / (np.abs(nz).max() + 1e-9) + res
    x = D.saturate(x, drive)
    x *= np.clip(t / 0.0008, 0, 1)
    return x / (np.abs(x).max() + 1e-9)


def boom(sec, f0, f1, tau, drive=1.6):
    """서브 저음 붐: 빠르게 내려가는 사인 + 부드러운 포화 (E3 sub_boom과 같은 생각)."""
    n = D.n_of(sec)
    t = D.tvec(n)
    f = f1 + (f0 - f1) * np.exp(-t / max(0.015, tau * 0.5))
    x = np.sin(D.phase_of(f)) * np.exp(-t / tau) * np.clip(t / 0.0015, 0, 1)
    return np.tanh(x * drive) / np.tanh(drive)


def clang(rng, sec, base, tau, bright=0.9, detune=0.006):
    """쇠파이프 막대 울림 '깡': 양 끝이 자유로운 막대의 부분음(D.BAR) + 아주 짧은 때림 잡음."""
    x = D.strike(sec, base, D.BAR, tau, rng, tau_fall=0.55, amp_fall=0.65, detune=detune, bright=bright)
    hit = crack(rng, sec=0.02, tau=0.0025, lo=2500, click=0.2)
    x[:len(hit)] += 0.45 * hit
    x *= np.clip(D.tvec(len(x)) / 0.0005, 0, 1)
    return x / (np.abs(x).max() + 1e-9)


def tear(rng, sec, f0, f1, q=1.4, shape=0.25):
    """찢어지는 굉음: 띠가 f0 -> f1로 오르는 잡음 + 포화 (공간이 갈라지는 쉬익)."""
    n = D.n_of(sec)
    t = D.tvec(n)
    fr = f0 * (f1 / f0) ** (t / t[-1])
    x = D.sweep_bandpass(rng.standard_normal(n), fr, q=q)
    env = np.clip(t / 0.01, 0, 1) * np.exp(-t / (sec * shape + 1e-3)) * np.cos(np.clip((t / sec - 0.55) / 0.45, 0, 1) * np.pi / 2) ** 2
    x = D.saturate(x / (np.abs(x).max() + 1e-9) * env, 2.5)          # 끝 45%는 부드럽게 닫는다 (잘린 모서리 없이)
    return x / (np.abs(x).max() + 1e-9)


def whoosh(rng, sec, f0, f1, peak, q=1.1, lp=None):
    """휘두르기 바람: 띠가 움직이는 잡음, 종 모양 크기(peak초에 가장 크다)."""
    n = D.n_of(sec)
    t = D.tvec(n)
    fr = f0 * (f1 / f0) ** (t / t[-1])
    x = D.sweep_bandpass(rng.standard_normal(n), fr, q=q)
    if lp:
        x = D.lowpass(x, lp)
    env = np.exp(-((t - peak) / (sec * 0.28)) ** 2)
    x = x * env
    return x / (np.abs(x).max() + 1e-9)


def sweep_tone(sec, f0, f1, tau=None, harm=(1.0,), attack=0.002):
    n = D.n_of(sec)
    t = D.tvec(n)
    f = f0 * (f1 / f0) ** (t / t[-1])
    ph = D.phase_of(f)
    x = sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harm))
    env = np.clip(t / attack, 0, 1) * (np.exp(-t / tau) if tau else 1.0)
    return x * env


# ======================= 쌓기 =======================
def place(total, part, at, gain):
    """total(배열)에 part를 at초에 gain배로 더한다 (길이가 모자라면 늘린다)."""
    i = int(round(at * RATE))
    m = max(len(total), i + len(part))
    out = np.zeros(m)
    out[:len(total)] = total
    out[i:i + len(part)] += gain * part
    return out


def finish(x, name, length, target, group, verb=None, fade=None):
    """잔향 -> 게임 길이 -> 꼬리 페이드 -> 목표 크기 (앞 무음 규칙은 make_sfx_e3.build와 같다)."""
    n = int(round(RATE * length))
    if verb:
        decay, wet, tone = (verb + (4000,))[:3]
        rng = D.make_rng('e4', name)
        ir = D.make_ir(min(3.0, decay * 4), rng, decay, tone=tone, early_gain=0.35)
        x = D.reverb(x, ir, wet=wet, extend=max(0.0, length - len(x) / RATE))
    x = np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]
    fi = max(1, int(RATE * 0.0002))
    x[:fi] *= np.linspace(0.0, 1.0, fi)
    fo = int((fade or min(max(0.02, 0.35 * length), 0.6 if length > 1.0 else 0.12)) * RATE)
    x[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    y = D.master(x, target, CEILING_DB)
    lead = 1.0 if group in G.QUICK else 5.0
    if M.measure(y)['lead_ms'] > lead:
        q = np.abs(y)
        j = int(np.argmax(q > q.max() * 0.03))
        x = np.concatenate([x[max(0, j - 5):], np.zeros(j)])[:n]
        x[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
        y = D.master(x, target, CEILING_DB)
    return y


# ======================= 소리마다 =======================
# 각 함수: (변주 번호 v, rng) -> (배열(굽기 전), 쓴 원본 목록, 겹 설명)
SPEC = {}


def spec(name, length, target, group, variants=1, verb=None, fade=None):
    def deco(fn):
        SPEC[name] = dict(fn=fn, length=length, target=target, group=group, variants=variants, verb=verb, fade=fade)
        return fn
    return deco


# ---------- 1. 쌍권총 기본 발사: 크랙 + 두꺼운 몸통 '쾅' + 짧은 붐 + 짧은 실내 꼬리 ----------
SHOT_FACES = ('elevenlabs/shot__3.wav', 'elevenlabs/shot__2.wav', 'elevenlabs/shot__1.wav')   # E2·E3 합격 얼굴 그대로


def _gunshot(rng, face, semis=0.0, crack_g=0.6, body_g=0.9, boom_g=0.65, body_f=165, lp=None, drive=2.2, crack_lo=1800):
    a = prep(raw(face), hp=80, lp=lp)
    k = 2 ** (semis / 12)
    x = np.zeros(1)
    x = place(x, crack(rng, sec=0.025, tau=0.0035, lo=crack_lo), 0.0, crack_g)
    x = place(x, a, 0.0005, 0.9)
    x = place(x, body(rng, sec=0.12, f=body_f * k, tau=0.03, lp=1200, drive=drive), 0.001, body_g)
    x = place(x, boom(0.16, 140 * k, 62 * k, 0.045), 0.0015, boom_g)
    return x


@spec('shot', 0.26, -12.5, 'shot', variants=3, verb=(0.11, 0.16, 5000), fade=0.07)
def _shot(v, rng):
    semis = (0.0, -0.8, 0.7)[v]
    x = _gunshot(rng, SHOT_FACES[v], semis, body_f=(165, 150, 180)[v])
    return x, [SHOT_FACES[v]], '사용자 원본 shot(합격 크랙) + 합성 크랙 + 몸통 쾅(165Hz 공진·포화) + 붐 140->62Hz(작게) + 실내 잔향 0.11s'


@spec('shot_fade', 0.22, -15.0, 'shot', verb=(0.09, 0.12, 3000), fade=0.06)
def _shot_fade(v, rng):
    f = 'elevenlabs_api/shot_fade__2.wav'
    x = _gunshot(rng, f, -1.0, crack_g=0.3, body_g=0.8, boom_g=0.3, lp=3200, drive=1.6, crack_lo=1200)
    return D.lowpass(x, 3500), [f], '기운 빠진 한 발: 몸통·붐은 남기고 크랙을 줄이고 3.5kHz 위를 막음'


@spec('shot_awake', 0.24, -13.0, 'shot', verb=(0.12, 0.18, 7000), fade=0.07)
def _shot_awake(v, rng):
    f = 'elevenlabs_api/shot_awake__1.wav'
    x = _gunshot(rng, f, 0.5, crack_g=0.6, body_f=175)
    glint = D.strike(0.18, 2637, D.GLASS, 0.05, rng, tau_fall=0.6, amp_fall=0.5)   # 각성: 결정 반짝 (작게)
    x = place(x, glint / (np.abs(glint).max() + 1e-9), 0.004, 0.12)
    return x, [f], '각성 한 발: 기본 겹 + 결정 반짝(2.6kHz 유리 울림, 작게)'


@spec('shot_critical', 0.24, -12.5, 'shot', verb=(0.12, 0.18, 5000), fade=0.07)
def _shot_critical(v, rng):
    f = 'elevenlabs_api/shot_critical__2.wav'
    x = _gunshot(rng, f, -0.4, crack_g=0.75, body_g=0.95, boom_g=0.45, body_f=155, drive=3.2)
    return x, [f], '위험 구간 한 발: 크랙·포화를 세게(거칠게)'


@spec('shot_big', 0.5, -9.5, 'shot', verb=(0.22, 0.25, 4500), fade=0.15)
def _shot_big(v, rng):
    f = 'elevenlabs_api/shot_big__2.wav'
    x = _gunshot(rng, f, -2.0, crack_g=0.8, body_g=1.0, boom_g=0.55, body_f=130, drive=2.6)
    x = place(x, boom(0.45, 90, 40, 0.12), 0.002, 0.35)
    return x, [f], '강화 큰 한 발: 몸통 130Hz + 붐 둘(140->62, 90->40Hz, 작게) + 잔향 0.22s'


# ---------- 2. 기탄포: 거대한 폭발 앞소리(큰 크랙 + 서브 붐 동시) -> 찢어지는 굉음 -> 긴 꼬리 ----------
@spec('ult_ki_lance', 1.9, -6.5, 'shot', verb=(1.0, 0.3, 3500), fade=0.6)
def _lance(v, rng):
    big = 'elevenlabs_api/shot_big__1.wav'
    bm = 'elevenlabs_e3/_boom__a__2.wav'
    tail = 'elevenlabs_e3/_ulttail__a__1.wav'
    cu = 'elevenlabs_e3/_crunch__a__5.wav'
    old = e3file('ult_ki_lance')                     # E2·E3판 기탄포(찢어지는 쉬익·기운 음): 뒤에 깐다
    x = np.zeros(1)
    x = place(x, crack(rng, sec=0.06, tau=0.009, lo=600, click=0.8), 0.0, 1.0)        # 아주 큰 크랙 (넓은 띠)
    x = place(x, crack(rng, sec=0.03, tau=0.003, lo=3000), 0.0, 0.6)
    x = place(x, boom(1.2, 75, 30, 0.38, drive=2.2), 0.0, 0.55)                       # 서브 저음 붐 (동시에)
    x = place(x, body(rng, sec=0.35, f=110, tau=0.08, lp=1400, drive=3.0, ring=0.6), 0.0005, 0.9)   # 폭발 몸통
    x = place(x, lowshelf(prep(raw(big), hp=50, pitch=-3.0)), 0.001, 0.8)
    x = place(x, lowshelf(prep(raw(bm), hp=30), 150, -10), 0.002, 0.6)
    x = place(x, prep(raw(cu), hp=80), 0.001, 0.7)                                     # 파열음 (중고역 앞소리)
    x = place(x, tear(rng, 1.3, 900, 7500, q=1.3, shape=0.28), 0.03, 0.65)              # 찢어지는 굉음
    x = place(x, lowshelf(prep(old, hp=60, onset=True)), 0.04, 0.7)
    x = place(x, lowshelf(prep(raw(tail), hp=40)), 0.06, 0.45)
    src = [big, bm, cu, tail] + e3_entry('ult_ki_lance')['sources']
    return x, src, '합성 큰 크랙(넓은 띠 0.06s) + 서브 붐 75->30Hz(0.38s) + 폭발 몸통 110Hz + 파열음 동시 -> shot_big(-3반음)·_boom(저역 덜기) -> 찢어지는 굉음 0.9->7.5kHz + E3판 기탄포 -> _ulttail + 홀 잔향 1.0s'


# ---------- 3. 사슬 궁극기: E3판 위에 굵은 쇠사슬 결(E3 사슬 평타 원본) + 붐 + 홀 ----------
CHAIN = dict(pitch=-2.0, shelf=(3500, -9.0))          # E3 사슬과 같은 다듬기 (굵은 쇠사슬: 음 내리기, 짤랑 덜기)


def _chain(rel, hp=40):
    return prep(raw(rel), hp=hp, **CHAIN)


def _e3base(name, f=None, gdb=-9.0):
    return lowshelf(prep(e3file(f or name), hp=30), 180 if gdb < -10 else 150, gdb)


@spec('ult_cast_chain', 2.0, -8.5, 'boss', verb=(1.0, 0.32), fade=0.6)
def _cast_chain(v, rng):
    b = _e3base('ult_cast_chain', gdb=-14.0)
    at = peak_at(b[:int(RATE * 1.2)])
    q, k, cr = 'elevenlabs_e3/chain_quake__a__1.wav', 'elevenlabs_e3/_clunk__a__2.wav', 'elevenlabs_e3/chain_crack__a__3.wav'
    x = place(np.zeros(1), b, 0.0, 0.9)
    x = place(x, _chain(q), max(0.0, at - 0.02), 0.65)
    x = place(x, _chain(cr), at, 0.8)
    x = place(x, _chain(k), at + 0.004, 0.7)
    x = place(x, crack(rng, sec=0.04, tau=0.006, lo=900), at, 0.45)
    x = place(x, boom(1.0, 62, 30, 0.28), at, 0.4)
    return x, [q, k, cr] + e3_entry('ult_cast_chain')['sources'], f'E3판 시전 + 터지는 순간({at:.2f}s)에 사슬 지진·사슬 딱(E3 평타 원본)·쇠고리 쿵·크랙·붐 62->30Hz + 홀 1.0s'


@spec('ult_chain_unbind', 0.7, -10.5, 'chain', verb=(0.45, 0.25), fade=0.25)
def _unbind(v, rng):
    b = _e3base('ult_chain_unbind')
    s3, lw = 'elevenlabs_e3/chain_swing_3__a__1.wav', 'elevenlabs_e3/_lowwhoosh__a__2.wav'
    x = place(np.zeros(1), b, 0.0, 0.9)
    x = place(x, _chain(s3), 0.0, 0.7)
    x = place(x, prep(raw(lw), hp=60, pitch=-2.0), 0.02, 0.6)
    x = place(x, sweep_tone(0.6, 55, 85, tau=0.3, harm=(1.0, 0.4)), 0.0, 0.3)        # 풀려 도는 낮은 웅
    return x, [s3, lw] + e3_entry('ult_chain_unbind')['sources'], 'E3판 + 굵은 사슬 휘두르기(E3 평타 3타 원본) + 낮은 휙(-2반음) + 낮은 웅 55->85Hz + 잔향'


@spec('ult_chain_release', 1.5, -7.5, 'boss', verb=(0.95, 0.3), fade=0.5)
def _release(v, rng):
    b = _e3base('ult_chain_release')
    cr, k, bm = 'elevenlabs_e3/chain_crack__a__1.wav', 'elevenlabs_e3/_clunk__a__5.wav', 'elevenlabs_e3/_boom__a__4.wav'
    x = place(np.zeros(1), b, 0.0, 0.85)
    x = place(x, crack(rng, sec=0.04, tau=0.006, lo=900), 0.0, 0.6)
    x = place(x, _chain(cr), 0.0, 0.85)
    x = place(x, _chain(k), 0.003, 0.7)
    x = place(x, lowshelf(prep(raw(bm), hp=30), 150, -10), 0.002, 0.6)
    x = place(x, boom(0.8, 75, 34, 0.22), 0.0, 0.4)
    return x, [cr, k, bm] + e3_entry('ult_chain_release')['sources'], 'E3판 첫 방출 + 크랙 + 사슬 딱(E3 평타 원본) + 쇠고리 쿵 + _boom + 붐 75->34Hz + 홀 0.95s'


@spec('ult_chain_volley', 0.34, -10.0, 'boss', verb=(0.12, 0.12), fade=0.1)
def _volley(v, rng):
    b = _e3base('ult_chain_volley')
    cr, k = 'elevenlabs_e3/chain_crack__a__4.wav', 'elevenlabs_e3/_clunk__a__1.wav'
    x = place(np.zeros(1), crack(rng, sec=0.02, tau=0.003, lo=1500), 0.0, 0.5)
    x = place(x, _chain(cr), 0.0, 1.0)                  # 0.09초마다 나므로 앞이 또렷한 사슬 딱을 얼굴로
    x = place(x, _chain(k), 0.002, 0.6)
    x = place(x, b, 0.004, 0.5)
    x = place(x, boom(0.2, 100, 45, 0.05), 0.0, 0.5)
    return x, [cr, k] + e3_entry('ult_chain_volley')['sources'], '연달아 나는 난사: 앞이 또렷한 사슬 딱(E3 평타 원본)을 얼굴로, E3판은 아래, 짧은 붐, 짧은 꼬리'


@spec('ult_chain_pull', 0.75, -8.5, 'boss', verb=(0.35, 0.2), fade=0.25)
def _pull(v, rng):
    b = _e3base('ult_chain_pull')
    rl, k1, k2 = 'elevenlabs_e3/chain_crack_ground__a__2.wav', 'elevenlabs_e3/_clunk__a__3.wav', 'elevenlabs_e3/_clunk__a__6.wav'
    x = place(np.zeros(1), b, 0.0, 0.8)
    x = place(x, prep(raw(rl), hp=40, pitch=-3.0, shelf=(1500, -9.0)), 0.0, 0.6)
    for i, (kk, at) in enumerate(((k1, 0.0), (k2, 0.16), (k1, 0.33))):           # 감겨 오며 쇠고리가 세 번 걸린다
        x = place(x, prep(raw(kk), hp=40, pitch=-2.0 - i), at, 0.65 - 0.12 * i)
    x = place(x, boom(0.6, 80, 34, 0.18), 0.0, 0.4)
    return x, [rl, k1, k2] + e3_entry('ult_chain_pull')['sources'], 'E3판 감겨 옴 + 사슬 바닥 끌기(-3반음, 1.5kHz 위 -9dB) + 쇠고리 쿵 셋(0·0.16·0.33s) + 붐'


@spec('ult_chain_gather', 1.2, -7.5, 'boss', verb=(0.9, 0.3), fade=0.45)
def _gather(v, rng):
    b = _e3base('ult_chain_gather')
    at = peak_at(b[:int(RATE * 0.6)])
    q, k, cr = 'elevenlabs_e3/chain_quake__a__2.wav', 'elevenlabs_e3/_clunk__a__4.wav', 'elevenlabs_e3/chain_crack__a__2.wav'
    x = place(np.zeros(1), b, 0.0, 0.85)
    x = place(x, _chain(cr), at, 0.85)
    x = place(x, _chain(k), at + 0.003, 0.7)
    x = place(x, _chain(q), at + 0.01, 0.55)
    x = place(x, crack(rng, sec=0.04, tau=0.006, lo=900), at, 0.45)
    x = place(x, boom(0.9, 68, 32, 0.24), at, 0.4)
    return x, [q, k, cr] + e3_entry('ult_chain_gather')['sources'], f'E3판 둘째 블러 + 닿는 순간({at:.2f}s)에 사슬 딱·쇠고리 쿵·사슬 지진·크랙·붐 68->32Hz + 홀'


@spec('ult_final_chain', 2.5, -7.0, 'big', verb=(1.1, 0.3), fade=0.7)
def _final_chain(v, rng):
    b = _e3base('ult_final_chain', gdb=-14.0)
    q, k, cr, cu = ('elevenlabs_e3/chain_quake__a__3.wav', 'elevenlabs_e3/_clunk__a__6.wav', 'elevenlabs_e3/chain_crack__a__5.wav',
                    'elevenlabs_e3/_crunch__a__1.wav')
    x = place(np.zeros(1), crack(rng, sec=0.05, tau=0.008, lo=700, click=0.8), 0.0, 0.7)
    x = place(x, _chain(cr), 0.0, 0.9)
    x = place(x, _chain(k), 0.002, 0.75)
    x = place(x, prep(raw(cu), hp=80), 0.002, 0.8)
    x = place(x, b, 0.004, 0.85)
    x = place(x, _chain(q), 0.05, 0.6)
    x = place(x, boom(1.2, 62, 30, 0.3, drive=2.0), 0.0, 0.4)
    return x, [q, k, cr, cu] + e3_entry('ult_final_chain')['sources'], '마무리: 크랙 + 사슬 딱·쇠고리 쿵·파열음이 앞에 -> E3판 마무리 + 사슬 지진(0.05s) + 붐 62->30Hz + 홀 1.1s'


# ---------- 4. 철파이프 기본 공격: 묵직한 바람 가르기 + 맞을 때 '깡/쿵' + 짧은 금속 울림 ----------
def _e3var(name, v):
    f = G.file_names(name, 3)[v]
    e = e3_entry(name)
    faces = [s for s in e['sources'] if not os.path.basename(s).startswith('_') and '__b__' not in s]
    return e3file(f), faces[v]


def _swing(name, v, rng, low=(260, 140), air=(900, 2600), lw=0.55, aw=0.3):
    b, face = _e3var(name, v)
    b = prep(b, hp=60, onset=False)
    pk = peak_at(b, 0.005)
    sec = len(b) / RATE
    x = place(np.zeros(1), b, 0.0, 0.95)
    k = 2 ** ((-0.6, 0.0, 0.6)[v] / 12)
    x = place(x, whoosh(rng, sec, low[0] * k, low[1] * k, pk, q=0.9, lp=1200), 0.0, lw)     # 무거운 쇠막대가 가르는 낮은 휭
    x = place(x, whoosh(rng, sec, air[0] * k, air[1] * k, pk * 0.9, q=1.6), 0.0, aw)        # 바람 결 (작게)
    return x, [face]


@spec('swing_1', 0.22, -15.0, 'swing', variants=3, fade=0.05)
def _swing_1(v, rng):
    x, src = _swing('swing_1', v, rng)
    return x, src, 'E3(=E2 합격)판 + 낮은 휭(260->140Hz, 1.2kHz 아래) + 바람 결 작게'


@spec('swing_2', 0.24, -15.0, 'swing', variants=3, fade=0.05)
def _swing_2(v, rng):
    x, src = _swing('swing_2', v, rng, low=(240, 130), air=(800, 2400), lw=0.6)
    return x, src, 'E3판 + 낮은 휭(240->130Hz) + 바람 결 (2타는 몸통 중고역이 2%뿐이라 결을 더함)'


@spec('swing_3', 0.32, -13.5, 'swing', variants=3, fade=0.07)
def _swing_3(v, rng):
    x, src = _swing('swing_3', v, rng, low=(220, 100), air=(700, 2200), lw=0.7, aw=0.35)
    return x, src, 'E3판 + 더 낮은 휭(220->100Hz) + 바람 결 (3타 마무리 휘두르기)'


PIPE_CLANG = (430, 395, 470)


def _pipe_hit(name, v, rng, base_f, tau, clang_g, crack_g, boom_g, body_g, variants=3):
    if variants == 3:
        b, face = _e3var(name, v)
    else:
        b, face = e3file(name), e3_entry(name)['sources'][0]
    b = prep(b, hp=40)
    x = place(np.zeros(1), crack(rng, sec=0.02, tau=0.0025, lo=2200), 0.0, crack_g)           # 날카로운 앞소리 (앞 10ms)
    x = place(x, clang(rng, tau * 5, base_f, tau, bright=1.25), 0.0003, clang_g)                            # 쇠파이프 '깡' + 짧은 울림
    x = place(x, body(rng, sec=0.15, f=120, tau=0.04, lp=700, drive=2.0, ring=0.7), 0.0005, body_g)   # 둔탁한 '쿵'
    x = place(x, lowshelf(b, 130, -7.0), 0.001, 0.85)
    x = place(x, boom(0.25, 110, 48, 0.06), 0.001, boom_g)
    return x, [face]


@spec('impact_pipe', 0.3, -9.5, 'impact', variants=3, verb=(0.1, 0.12, 5000), fade=0.08)
def _impact_pipe(v, rng):
    x, src = _pipe_hit('impact_pipe', v, rng, PIPE_CLANG[v], 0.07, 0.95, 0.55, 0.3, 0.5)
    return x, src, f'크랙 + 쇠파이프 막대 울림 {PIPE_CLANG[v]}Hz(0.07s) + 둔탁한 쿵 120Hz + E3(=E2 합격)판 + 짧은 붐'


@spec('impact_pipe_heavy', 0.55, -8.0, 'impact', verb=(0.2, 0.18, 4500), fade=0.15)
def _impact_heavy(v, rng):
    x, src = _pipe_hit('impact_pipe_heavy', 0, rng, 330, 0.12, 0.85, 0.6, 0.4, 0.6, variants=1)
    cu = 'elevenlabs_e3/_crunch__a__3.wav'
    x = place(x, prep(raw(cu), hp=80), 0.001, 0.6)
    return x, src + [cu], '3타 마무리: 크랙 + 막대 울림 330Hz(0.12s) + 쿵 + E3(=E2 합격)판 + 파열음 + 붐 + 잔향 0.2s'


# ---------- 5. 철파이프 궁극기: 더 웅장하게, 연속 베기마다 확실한 타격 ----------
@spec('ult_cast_pipe', 2.0, -8.5, 'boss', verb=(1.0, 0.3), fade=0.6)
def _cast_pipe(v, rng):
    b = _e3base('ult_cast_pipe', gdb=-14.0)
    at = peak_at(b[:int(RATE * 1.2)])
    sr, cu = 'elevenlabs_e3/_steelring__a__2.wav', 'elevenlabs_e3/_crunch__a__2.wav'
    x = place(np.zeros(1), b, 0.0, 0.9)
    x = place(x, crack(rng, sec=0.04, tau=0.006, lo=900), at, 0.5)
    x = place(x, clang(rng, 1.4, 196, 0.45, bright=1.0), at, 0.8)
    x = place(x, prep(raw(sr), hp=80), at + 0.003, 0.5)
    x = place(x, prep(raw(cu), hp=60), at, 0.5)
    x = place(x, boom(1.0, 62, 30, 0.28), at, 0.4)
    return x, [sr, cu] + e3_entry('ult_cast_pipe')['sources'], f'E3판 시전 + 터지는 순간({at:.2f}s)에 크랙·큰 쇠막대 울림 196Hz(0.45s)·쇠 종소리·파열음·붐 + 홀'


@spec('pipe_ult_blink', 0.3, -9.5, 'boss', variants=3, verb=(0.12, 0.12), fade=0.09)
def _blink(v, rng):
    b, face = _e3var('pipe_ult_blink', v)
    b = prep(b, hp=40)
    f = (520, 470, 580)[v]
    x = place(np.zeros(1), crack(rng, sec=0.02, tau=0.0025, lo=2000), 0.0, 0.7)            # 0.085초마다 나도 각각 또렷하게
    x = place(x, clang(rng, 0.3, f, 0.05, bright=1.1), 0.0003, 0.75)
    x = place(x, body(rng, sec=0.1, f=130, tau=0.03, lp=800), 0.0005, 0.6)
    x = place(x, boom(0.18, 115, 50, 0.04), 0.0, 0.35)
    x = place(x, b, 0.003, 0.55)
    return x, [face], f'베기마다 앞에 타격: 크랙 + 막대 울림 {f}Hz(0.05s) + 쿵 + 짧은 붐, E3판(빛줄기 결)은 아래'


@spec('pipe_ult_surge', 1.3, -9.0, 'boss', verb=(0.9, 0.3), fade=0.45)
def _surge(v, rng):
    b = _e3base('pipe_ult_surge')
    sr, bm = 'elevenlabs_e3/_steelring__a__4.wav', 'elevenlabs_e3/_boom__a__5.wav'
    x = place(np.zeros(1), b, 0.0, 0.9)
    x = place(x, crack(rng, sec=0.03, tau=0.005, lo=1200), 0.0, 0.4)
    x = place(x, prep(raw(sr), hp=80), 0.0, 0.5)
    x = place(x, lowshelf(prep(raw(bm), hp=30), 150, -10), 0.0, 0.5)
    x = place(x, boom(0.8, 70, 30, 0.25), 0.0, 0.4)
    return x, [sr, bm] + e3_entry('pipe_ult_surge')['sources'], 'E3판 경로 빛줄기 + 크랙 + 쇠 종소리 + _boom + 붐 70->28Hz + 홀'


@spec('ult_final_pipe', 2.5, -7.0, 'big', verb=(1.1, 0.3), fade=0.7)
def _final_pipe(v, rng):
    b = _e3base('ult_final_pipe', gdb=-14.0)
    sr, cu = 'elevenlabs_e3/_steelring__a__3.wav', 'elevenlabs_e3/_crunch__a__4.wav'
    x = place(np.zeros(1), crack(rng, sec=0.05, tau=0.008, lo=700, click=0.8), 0.0, 0.7)
    x = place(x, clang(rng, 2.0, 165, 0.6, bright=1.0), 0.0005, 0.85)
    x = place(x, prep(raw(cu), hp=60), 0.001, 0.6)
    x = place(x, b, 0.003, 0.9)
    x = place(x, prep(raw(sr), hp=80), 0.01, 0.45)
    x = place(x, boom(1.2, 62, 30, 0.3, drive=2.0), 0.0, 0.4)
    return x, [sr, cu] + e3_entry('ult_final_pipe')['sources'], '마무리: 크랙 + 큰 쇠막대 울림 165Hz(0.6s) + 파열음 -> E3판 마무리 + 쇠 종소리 + 붐 62->30Hz + 홀 1.1s'


# ---------- 6. 차징: 힘이 모이는 상승음(웅웅) + 헤이즈 결정 반짝 / 가득 참 '칭' ----------
@spec('charge_start', 0.9, -17.0, 'charge', fade=0.1)
def _charge_start(v, rng):
    sec = 0.9
    n = D.n_of(sec)
    t = D.tvec(n)
    f = 98 * (2 ** (t / sec * 1.58))                                  # G2 -> 약 C#4 근처까지 19반음 오른다
    ph = D.phase_of(f)
    hum = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.33 * np.sin(3 * ph + 0.4) + 0.2 * np.sin(4 * ph) + 0.12 * np.sin(5 * ph))
    wob = 1.0 + 0.35 * np.sin(2 * np.pi * (7 + 14 * t / sec) * t)    # 에너지 웅웅 (점점 빨라지는 떨림)
    hum = D.sweep_lowpass(hum * wob, 300 + 2400 * (t / sec) ** 1.5, q=1.4)
    air = D.sweep_bandpass(rng.standard_normal(n), 400 * (2 ** (t / sec * 2.5)), q=2.0)
    env = np.clip(t / 0.012, 0, 1) * (0.35 + 0.65 * (t / sec) ** 1.3)
    x = (hum / (np.abs(hum).max() + 1e-9) + 0.25 * air / (np.abs(air).max() + 1e-9)) * env
    # 헤이즈 결정 반짝: 높은 유리 울림 알갱이, 끝으로 갈수록 촘촘하고 높게
    for i in range(14):
        u = (i / 14) ** 0.75
        at = 0.06 + u * (sec - 0.2) + rng.uniform(-0.02, 0.02)
        g = D.strike(0.12, 1760 * 2 ** (u * 1.2 + rng.uniform(-0.1, 0.1)), D.GLASS, 0.035, rng, tau_fall=0.55, amp_fall=0.45)
        x = place(x, g / (np.abs(g).max() + 1e-9), at, 0.12 + 0.18 * u)
    return x[:n], [SYNTH_SRC + '#charge_start'], '코드 합성: 오르는 웅웅(98Hz에서 19반음, 떨림 7->21Hz, 여는 필터) + 오르는 바람 + 결정 반짝 14알(점점 촘촘·높게)'


@spec('charge_full', 0.42, -13.5, 'charge', fade=0.2)
def _charge_full(v, rng):
    x = np.zeros(1)
    bell = D.strike(0.42, 1568, [1.0, 2.0, 2.76, 4.07, 5.4], 0.16, rng, tau_fall=0.6, amp_fall=0.5, detune=0.002)  # G6 '칭'
    x = place(x, bell / (np.abs(bell).max() + 1e-9), 0.0, 1.0)
    fifth = D.strike(0.3, 2349, [1.0, 2.0, 2.76], 0.1, rng, tau_fall=0.6, amp_fall=0.5)                              # D7 (5도 위, 또렷하게)
    x = place(x, fifth / (np.abs(fifth).max() + 1e-9), 0.0, 0.45)
    x = place(x, crack(rng, sec=0.012, tau=0.0015, lo=3000, click=0.3), 0.0, 0.35)
    x = place(x, boom(0.12, 240, 140, 0.03, drive=1.2), 0.0, 0.25)                                                    # 작은 몸통 (작은 스피커에서 단단하게)
    return x, [SYNTH_SRC + '#charge_full'], '코드 합성: 종 울림 G6(1568Hz) + 5도 위 D7 + 짧은 딸깍 + 작은 몸통 240Hz'


# ---------- 7. 게이지 흡수: 짧고 부드러운 '슉/핑', 묶음마다 한 번, 음 높이 조금씩 다르게 ----------
ORB_PITCH = (784, 880, 988)          # G5 / A5 / B5 (변주마다 한 음씩)


@spec('orb_absorb', 0.2, -22.0, 'reward', variants=3, fade=0.08)
def _orb_absorb(v, rng):
    f0 = ORB_PITCH[v]
    n = D.n_of(0.2)
    t = D.tvec(n)
    f = f0 * (0.8 + 0.2 * (1 - np.exp(-t / 0.012)))                     # 살짝 아래에서 제 음으로 (부드러운 '핑')
    ph = D.phase_of(f)
    ping = (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)) * np.clip(t / 0.003, 0, 1) * np.exp(-t / 0.055)
    shh = D.bandpass(rng.standard_normal(n), 900, 3200) * np.clip(t / 0.002, 0, 1) * np.exp(-t / 0.018)  # 짧은 '슉'
    x = ping / (np.abs(ping).max() + 1e-9) + 0.35 * shh / (np.abs(shh).max() + 1e-9)
    return D.lowpass(x, 4000), [SYNTH_SRC + f'#orb_absorb#{v + 1}'], f'코드 합성: 부드러운 핑 {f0}Hz(살짝 아래에서 올라옴, 0.055s) + 짧은 슉(0.9~3.2kHz) + 4kHz 위 막음'


@spec('orb_swoop', 0.28, -25.0, 'reward', fade=0.08)
def _orb_swoop(v, rng):
    sec = 0.28
    n = D.n_of(sec)
    t = D.tvec(n)
    fr = 500 * (2 ** (t / sec * 2.0))
    air = D.sweep_bandpass(rng.standard_normal(n), fr, q=1.8)
    env = np.clip(t / 0.004, 0, 1) * (0.45 + 0.55 * np.sin(np.pi * np.clip(t / (sec * 0.8), 0, 1)) ** 1.5)
    tone = sweep_tone(sec, 330, 660, tau=None, harm=(1.0, 0.2)) * env
    x = air / (np.abs(air).max() + 1e-9) * env + 0.25 * tone / (np.abs(tone).max() + 1e-9)
    return D.lowpass(x, 4500), [SYNTH_SRC + '#orb_swoop'], '코드 합성: 오르는 바람 0.5->2kHz + 아주 작은 오르는 음 330->660Hz, 4.5kHz 위 막음'


# ======================= 수치 (진단표·테스트가 같이 쓴다) =======================
def metrics(x):
    """앞소리 세기(front: 앞 10ms의 5ms RMS 최대 / 전체 5ms RMS 최대, dB, 0이면 가장 센 순간이 맨 앞),
    띠 에너지 비율(sub <120Hz, lowmid 120Hz~1kHz, mid 1~4kHz, high >4kHz), RMS(소리 나는 곳), loud(가장 큰 50ms RMS), 길이,
    pitch(가장 센 주파수 Hz)."""
    x = np.asarray(x, float)
    s = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    tot = float(s.sum()) or 1.0
    w = int(RATE * 0.005)
    k = len(x) // w
    env = np.sqrt((x[:k * w].reshape(k, w) ** 2).mean(axis=1))
    m = M.measure(x)
    return dict(front=round(float(20 * np.log10(env[:2].max() / (env.max() + 1e-12) + 1e-9)), 1),
                sub=round(float(s[f < 120].sum() / tot), 3), lowmid=round(float(s[(f >= 120) & (f < 1000)].sum() / tot), 3),
                mid=round(float(s[(f >= 1000) & (f < 4000)].sum() / tot), 3), high=round(float(s[f >= 4000].sum() / tot), 3),
                rms=round(m['rms_db'], 1), loud=round(m['loud_db'], 1), length=round(len(x) / RATE, 3),
                pitch=round(float(f[int(np.argmax(s))]), 1))


# ======================= 굽기 =======================
def backup():
    """E3판(E4 이름의 파일)을 assets/sfx_v6_e3/로 한 번 복사한다. 이미 있으면 그대로."""
    if os.path.isdir(E3_KEEP) and os.path.exists(os.path.join(E3_KEEP, 'MANIFEST.json')):
        return 0
    os.makedirs(E3_KEEP, exist_ok=True)
    with open(os.path.join(OUT, 'MANIFEST.json'), encoding='utf-8') as f:
        doc = json.load(f)
    sounds = {n: doc['sounds'][n] for n in NAMES}
    count = 0
    for s in sounds.values():
        for f in s['files']:
            shutil.copy2(os.path.join(OUT, f + '.wav'), os.path.join(E3_KEEP, f + '.wav'))
            count += 1
    about = ('E3판 v6(2026-11-30 E3, tools/make_sfx_e3.py. 쌍권총·철파이프 평타·차징·흡수는 E2판 그대로였다) 가운데 E4에서 바꾼 이름의 파일을 '
             '그대로 남긴 것. 효과음 듣기의 V로 E4판과 비교한다(config.SFX_CHAIN["v6e3"], 크기는 config.SFX_GAIN_V6_E3). '
             'E4가 바꾸지 않은 이름은 assets/sfx_v6와 같아 여기 없다.')
    with open(os.path.join(E3_KEEP, 'MANIFEST.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(about=about, sounds=sounds), f, ensure_ascii=False, indent=1)
        f.write('\n')
    return count


def render(name, v=0):
    s = SPEC[name]
    rng = D.make_rng('e4', name, v)
    x, src, desc = s['fn'](v, rng)
    y = finish(np.asarray(x, float), f'{name}#{v}', s['length'], s['target'], s['group'], s['verb'], s['fade'])
    return y, src, desc


def bake(only=None):
    assert os.path.exists(os.path.join(E3_KEEP, 'MANIFEST.json')), '먼저 --backup (E3판을 남긴다)'
    with open(os.path.join(OUT, 'MANIFEST.json'), encoding='utf-8') as f:
        doc = json.load(f)
    sounds = doc['sounds']
    done = []
    for name in NAMES:
        if only and name not in only:
            continue
        s = SPEC[name]
        old = sounds[name]
        files = G.file_names(name, s['variants'])
        srcs, descs, mets = [], [], []
        for v, fn in enumerate(files):
            y, src, desc = render(name, v)
            G.write_wav(os.path.join(OUT, fn + '.wav'), y)
            srcs += [q if q.startswith('code:') else 'assets/sfx_src/' + q if not q.startswith('assets/') else q for q in src]
            descs.append(desc)
            mets.append(M.measure(y))
        for f in old.get('files', []):
            if f not in files and os.path.exists(os.path.join(OUT, f + '.wav')):
                os.remove(os.path.join(OUT, f + '.wav'))
        synth = all(q.startswith('code:') for q in srcs)
        sources = list(dict.fromkeys(srcs))
        sounds[name] = dict(group=s['group'], target=s['target'], length=s['length'], variants=s['variants'], files=files,
                            origin='e4_synth' if synth else 'elevenlabs_e4', sources=sources, layers=descs[0],
                            e3_origin=old['origin'], situation=old.get('situation', ''))
        done.append(name)
    doc['about'] = ('효과음 v6: ElevenLabs Sound Effects(elevenlabs.io)로 만든 원본을 다듬은 묶음. E2(tools/make_sfx_v6.py) 위에 '
                    'E3(tools/make_sfx_e3.py)가 합격 소리만 남기고 다시 만들었고, E4(tools/make_sfx_e4.py, 같은 날)가 사용자 말에 따라 '
                    '쌍권총 기본 발사·기탄포, 사슬 궁극기, 철파이프 평타·궁극기, 차징, 게이지 흡수를 보완했다(크레딧이 0이라 있는 원본 + 코드 합성 층). '
                    'origin elevenlabs_user/api/mixed/derived = E2 그대로, elevenlabs_e3(_derived) = E3, elevenlabs_e4 = E4 겹쳐 구움, '
                    'e4_synth = E4 코드 합성만. E2판은 assets/sfx_v6_e2, E3판(E4가 바꾼 이름)은 assets/sfx_v6_e3.')
    doc['e4_names'] = list(NAMES)
    with open(os.path.join(OUT, 'MANIFEST.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--backup', action='store_true')
    a = ap.parse_args()
    if a.backup:
        print('E3판 남김 파일', backup())
        return
    print('구움', bake(set(a.only) if a.only else None))


if __name__ == '__main__':
    main()
