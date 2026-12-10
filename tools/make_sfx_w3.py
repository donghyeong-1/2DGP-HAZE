"""W3 (2026-12-11) 주인공 증강 효과음: 원형의 검 증강(W2)·W3 새 증강·흡혈. 사용자 "약한 곳도 수정하자" (W2 보고: 새 소리가 없다).

W2의 검 비·검 감옥·부채 베기·검 방패는 N-00 소리(origin_*)를 빌려 써서 보스 기술처럼 들렸다. 여기서 주인공 쪽 소리 mut_*를 만든다.
S5(tools/make_sfx_s5.py)와 같은 길: 전부 코드 합성(numpy), 외부 음원·ElevenLabs 없음. S5의 재료(glass·shing·crack·body…)를 가져다 쓰되
주인공의 검은 **한 옥타브쯤 낮고 짧게**(HK 0.62: N-00 결정 울림 1245Hz -> 약 770Hz, 칼날 3720Hz -> 약 2300Hz) 쇠 몸통을 더 넣는다.
보스의 높고 맑은 유리 울림과 갈리고, 주인공 철파이프(312~470Hz '깡')보다는 높다.

사용:
  python tools/make_sfx_w3.py               (assets/sfx_v6/mut_*.wav 굽기 + assets/sfx_v6/MANIFEST.json에 항목, 'w3_names')
  python tools/make_sfx_w3.py --out <폴더>   (다른 폴더에만, MANIFEST는 건드리지 않는다)
  python tools/make_sfx_w3.py --check        (빌려 쓰던 소리와 스펙트럼 거리·크기 표)
결정적: 다시 돌리면 같은 파일.
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_sfx_s5 as S  # noqa: E402
from make_sfx_s5 import D, K4, M, G, nz, pad, glass, shing, crack, sub, thud, body, air, whistle, scrape, swell, tick, mix, shards  # noqa: E402,F401

OUT = S.OUT
SRC = 'code:tools/make_sfx_w3.py'
HK = 0.62                    # 주인공 검: N-00보다 낮게
SOUNDS = {}


def sound(name, group, target, sec, variants=1, room='room', wet=None, event='', borrowed='', note=''):
    def deco(fn):
        assert name not in SOUNDS, name
        SOUNDS[name] = dict(fn=fn, group=group, target=target, sec=sec, variants=variants, room=room, wet=wet,
                            event=event, borrowed=borrowed, note=note, design=(fn.__doc__ or '').strip())
        return fn
    return deco


def steel(rng, sec, f=780.0, tau=0.12):
    """주인공 검의 쇠 울림: 낮은 칼날 부분음(비조화) 넷. N-00의 유리 맥놀이 없이 짧게 죽는다."""
    fr = [f, f * 2.71, f * 4.3, f * 6.1]
    return nz(D.modal(sec, fr, [tau, tau * 0.6, tau * 0.4, tau * 0.25], [1.0, 0.5, 0.3, 0.15], rng=rng, detune=0.004))


# ======================= 원형의 검 W2 증강 (빌려 쓰던 소리 대신) =======================
@sound('mut_rain', 'swing', -14.0, 0.34, event='검 비: 여섯 자루가 솟았다가 내리꽂히기 시작', borrowed='origin_rain_fall')
def rain(rng, v):
    """주인공 쪽에서 솟는 '슈욱'(검 여섯이 위로 오름, 앞 0.14초) 뒤 낮은 쇠 휘파람이 내려감 + 쇠 울림 하나.
    N-00 검 비(높은 휘파람 떼가 내려가기만 함)와 달리 오름 -> 내림 두 마디이고 한 옥타브 낮다."""
    sec = 0.34
    up = air(rng, 0.16, 500, 2600, peak=0.7, q=1.3, start=0.16, end_f=1800) * np.clip((0.16 - D.tvec(0.16)) / 0.04, 0, 1)
    w = sum(whistle(sec - 0.14, f0, f0 * 0.62) * g for f0, g in ((1500, 1.0), (1320, 0.7)))
    shape = swell(sec - 0.14, 0.3, 1.6) * np.clip((sec - 0.14 - D.tvec(sec - 0.14)) / 0.04, 0, 1)
    return mix(sec,
               (tick(rng, sec, 1500), 0.0, 0.45),
               (nz(up), 0.0, 0.9),
               (steel(rng, sec, 640, 0.1), 0.0, 0.3),
               (nz(w) * shape, 0.14, 0.3),
               (air(rng, sec - 0.14, 800, 300, peak=0.85, q=1.0, start=0.2, end_f=220) * shape, 0.14, 0.8),
               (body(rng, sec, 160, 0.03, 700), 0.0, 0.35))


@sound('mut_rain_land', 'impact', -13.0, 0.30, variants=3, event='검 비: 한 자루가 적 둘레 바닥에 꽂힘', borrowed='origin_blade_stick')
def rain_land(rng, v):
    """'탁' + 낮은 쇠 울림이 짧게 + 바닥 '툭' + 몸통. 결정 울림 꼬리 없이 끊어진다 (여섯이 이어 나도 맑게)."""
    sec, k = 0.30, S.VK[v]
    return mix(sec,
               (crack(rng, sec, 1400, 7000, 0.002, 1800 * k, 0.4), 0.0, 1.0),
               (steel(rng, sec, 760 * k, 0.06), 0.0, 0.45),
               (body(rng, sec, 200 * k, 0.025, 1200), 0.0, 0.9),
               (thud(rng, sec, 520, 0.025), 0.0, 0.55),
               (sub(sec, 140 * k, 60, 0.04, 1.8), 0.0, 0.3),
               (K4.debris(rng, sec, 4, 1000, 3800, 0.02, 0.1, 0.004), 0.0, 0.2))


@sound('mut_prison', 'impact', -11.0, 0.48, event='검 감옥: 대시 공격에 맞은 적을 여섯 자루가 둘러싸 꿰뚫음', borrowed='origin_prison')
def prison(rng, v):
    """여섯 '탁'이 24ms에 걸쳐 차례로(쇠창살 닫히듯) + 쇠끼리 긁힘 + 무게 '쿵'. 보스 것은 한 점에 15ms로 겹친다."""
    sec = 0.48
    parts = [(crack(rng, sec, 1300, 8000, 0.0025, 1700, 0.35), 0.0, 1.0)]
    for i, at in enumerate((0.0, 0.004, 0.009, 0.014, 0.019, 0.024)):
        parts.append((steel(rng, sec - at, 760 * (0.92, 1.04, 0.97, 1.1, 0.88, 1.0)[i], 0.07), at, 0.3))
    grind = scrape(rng, 0.25, 1200, 650, 80.0, 5.0) * D.env_exp(0.25, 0.08, 0.01)
    parts += [(grind, 0.03, 0.3), (sub(sec, 110, 46, 0.07, 2.0), 0.0, 0.45),
              (body(rng, sec, 170, 0.04, 1100), 0.0, 0.9), (thud(rng, sec, 380, 0.04), 0.0, 0.45)]
    return mix(sec, *parts)


@sound('mut_fan', 'swing', -12.0, 0.44, event='부채 베기·휘도는 검: 여섯 자루가 넓게 되쓸음', borrowed='origin_fan')
def fan(rng, v):
    """넓고 낮은 바람 '부웅'(몸통 100Hz) + 쇠 울림 여섯이 0.1초에 걸쳐 퍼짐 (높은 '싱' 없이). 보스 부채(높은 칼날 '싱' 여섯 + 결정 울림)와 갈린다."""
    sec = 0.44
    parts = [(air(rng, sec, 180, 1100, peak=0.3, q=0.9, start=0.44, end_f=300, body=0.6, body_hz=90), 0.0, 1.0),
             (thud(rng, sec - 0.12, 380, 0.04, 'brown'), 0.12, 0.45)]
    for i, at in enumerate((0.0, 0.02, 0.04, 0.06, 0.08, 0.1)):
        parts.append((steel(rng, sec - at, 620 * (0.92, 1.0, 1.08, 0.96, 1.12, 1.03)[i], 0.05), at, 0.16))
    parts += [(sub(sec, 100, 50, 0.05, 1.4), 0.0, 0.35), (body(rng, sec, 150, 0.04, 800), 0.0, 0.4)]
    return mix(sec, *parts)


@sound('mut_guard', 'material', -13.0, 0.24, variants=3, event='검 방패: 떠 있는 검이 날아온 투사체를 쳐냄', borrowed='origin_blade_hit')
def guard(rng, v):
    """짧은 '챙': 낮은 칼날 '싱' + 쇠 울림 + 작은 불꽃 딱딱. 보스 방벽 막기보다 가볍다."""
    sec, k = 0.24, S.VK[v]
    return mix(sec,
               (crack(rng, sec, 2000, 9000, 0.0015, 3000 * k, 0.35), 0.0, 0.85),
               (shing(rng, sec, HK * 1.1 * k, 0.07, 0.35), 0.0, 0.55),
               (steel(rng, sec, 900 * k, 0.05), 0.0, 0.4),
               (body(rng, sec, 300 * k, 0.012, 1800), 0.0, 0.5),
               (D.crackle(sec, rng, 700 * np.exp(-D.tvec(sec) / 0.035) + 1, 0.0006, 5000), 0.004, 0.22))


# ======================= W3 새 증강 =======================
@sound('mut_recall', 'swing', -13.0, 0.32, event='검 거두기: 박힌 검이 뽑혀 주인공에게 돌아옴', borrowed='origin_blade_fly')
def recall(rng, v):
    """칼날이 뽑히는 '스릉'(띠가 오름) + 가까워지는 바람(점점 커짐) + 제자리 '착'."""
    sec = 0.32
    return mix(sec,
               (tick(rng, sec, 2000), 0.0, 0.4),
               (scrape(rng, 0.12, 900, 2400, 120.0, 4.0) * D.env_exp(0.12, 0.05, 0.01), 0.0, 0.5),
               (air(rng, sec, 700, 3200, peak=0.85, q=1.4, start=0.3, end_f=900) * swell(sec, 0.2, 1.4), 0.0, 0.8),
               (steel(rng, sec - 0.26, 820, 0.04), 0.26, 0.35))


@sound('mut_veil_up', 'gauge', -15.0, 0.36, event='검 장막: E를 켜자 검이 몸 앞에 섬', borrowed='origin_blade_fly')
def veil_up(rng, v):
    """낮은 쇠 울림 셋이 위로 차례로 (검이 줄지어 섬) + 짧은 바람."""
    sec = 0.36
    return mix(sec,
               (tick(rng, sec, 1800), 0.0, 0.4),
               (steel(rng, sec, 620, 0.12), 0.0, 0.4),
               (steel(rng, sec - 0.05, 780, 0.12), 0.05, 0.4),
               (steel(rng, sec - 0.1, 980, 0.14), 0.1, 0.45),
               (air(rng, sec, 600, 2400, peak=0.25, q=1.2, start=0.2, end_f=1200), 0.0, 0.5))


@sound('mut_veil_block', 'material', -11.0, 0.40, event='검 장막이 한 대를 막음', borrowed='origin_blade_hit')
def veil_block(rng, v):
    """무겁게 막는 '쾅챙': 쇠 울림 여럿이 한꺼번에 + 몸통 + 낮은 '쿵' + 긴 쇠 꼬리."""
    sec = 0.40
    return mix(sec,
               (crack(rng, sec, 1500, 9000, 0.002, 2200, 0.4), 0.0, 1.0),
               (steel(rng, sec, 700, 0.18), 0.0, 0.6),
               (steel(rng, sec, 930, 0.14), 0.002, 0.45),
               (shing(rng, sec, HK, 0.1, 0.3), 0.0, 0.35),
               (body(rng, sec, 220, 0.03, 1400), 0.0, 0.9),
               (sub(sec, 120, 50, 0.06, 2.0), 0.0, 0.45))


@sound('mut_air_reset', 'jump', -16.0, 0.22, event='구름 밟기: 공중 적중으로 2단 점프가 다시 참', borrowed='double_jump')
def air_reset(rng, v):
    """발밑 바람 '훅'이 위로 + 작은 쇠 '띵' (철파이프와 같은 낮은 쇠)."""
    sec = 0.22
    return mix(sec,
               (tick(rng, sec, 1500), 0.0, 0.35),
               (air(rng, sec, 400, 1800, peak=0.25, q=1.0, start=0.2, end_f=900), 0.0, 1.0),
               (steel(rng, sec, 470, 0.05), 0.0, 0.25))


@sound('mut_seek', 'shot', -16.0, 0.22, event='유도 도탄: 튕긴 총알이 적 쪽으로 꺾임', borrowed='impact_pistol')
def seek(rng, v):
    """짧은 '틱'(벽) + 위로 꺾이는 휘파람 (총알이 방향을 바꿈)."""
    sec = 0.22
    return mix(sec,
               (crack(rng, sec, 2500, 10000, 0.0012, 3500, 0.3), 0.0, 0.8),
               (whistle(sec, 2600, 4200, 0.006, tau=0.06), 0.005, 0.45),
               (air(rng, sec, 2500, 6000, peak=0.2, q=2.0, start=0.15, end_f=3000, color='white'), 0.0, 0.3))


@sound('mut_hover', 'jump', -17.0, 0.26, event='반동 체공: 공중 사격 반동으로 떠오름', borrowed='dash')
def hover(rng, v):
    """아래로 미는 짧은 바람 '푸' + 낮은 몸통 (반동으로 몸이 뜸)."""
    sec = 0.26
    return mix(sec,
               (tick(rng, sec, 1200), 0.0, 0.3),
               (air(rng, sec, 900, 260, peak=0.15, q=0.9, start=0.24, end_f=200), 0.0, 1.0),
               (body(rng, sec, 140, 0.03, 800), 0.0, 0.4))


@sound('mut_vent', 'big', -10.0, 0.80, room='hall', wet=0.2, event='방열 주먹: 게이지를 태워 몸 둘레로 터짐', borrowed='overload_zap')
def vent(rng, v):
    """압력이 빠지는 '치익'(밝은 잡음이 내려감) + 낮은 '쿵' + 몸통 + 잔불 딱딱."""
    sec = 0.80
    hiss = D.sweep_bandpass(D.white(sec, rng), D.curve(sec, 6000, 1200, 'log'), 1.2) * D.env_exp(sec, 0.25, 0.01)
    return mix(sec,
               (crack(rng, sec, 1200, 8000, 0.003, 1500, 0.3), 0.0, 0.9),
               (nz(hiss), 0.0, 0.7),
               (sub(sec, 110, 40, 0.12, 2.2), 0.0, 0.7),
               (body(rng, sec, 160, 0.05, 1000), 0.0, 0.8),
               (D.crackle(sec, rng, 400 * np.exp(-D.tvec(sec) / 0.2) + 1, 0.0008, 4000), 0.05, 0.25))


@sound('mut_rebound', 'impact', -12.0, 0.34, event='되튐: 벽에 부딪힌 적이 튕겨 나옴', borrowed='impact_gauntlet')
def rebound(rng, v):
    """벽 '쿵' + 튀어나오는 짧은 바람 (몸이 되돌아옴)."""
    sec = 0.34
    return mix(sec,
               (crack(rng, sec, 900, 5000, 0.003, 900, 0.3), 0.0, 0.8),
               (thud(rng, sec, 420, 0.05, 'brown'), 0.0, 0.9),
               (body(rng, sec, 150, 0.04, 900), 0.0, 0.8),
               (sub(sec, 90, 40, 0.06, 2.0), 0.0, 0.5),
               (air(rng, sec - 0.06, 500, 1600, peak=0.3, q=1.0, start=0.25, end_f=600), 0.06, 0.5))


@sound('mut_link_pull', 'swing', -15.0, 0.30, event='끌어 맞대기: 묶인 사슬이 팽팽해지며 적을 끎', borrowed='chain_cinch')
def link_pull(rng, v):
    """사슬 고리가 촤르륵 감김 + 팽팽해지는 낮은 긁힘."""
    sec = 0.30
    links = D.crackle(sec, rng, 260 * swell(sec, 0.4, 1.0) + 1, 0.001, 3000)
    return mix(sec,
               (tick(rng, sec, 2400), 0.0, 0.3),
               (nz(links), 0.0, 0.6),
               (scrape(rng, sec, 400, 900, 60.0, 3.0) * swell(sec, 0.3, 1.2), 0.0, 0.5))


@sound('mut_link_slam', 'impact', -11.0, 0.40, event='끌어 맞대기: 끌려온 적끼리 부딪힘', borrowed='impact_gauntlet')
def link_slam(rng, v):
    """두 몸이 맞부딪는 둔한 '퍽'(두 겹 6ms 차이) + 사슬 짤랑 + 낮은 '쿵'."""
    sec = 0.40
    return mix(sec,
               (crack(rng, sec, 900, 5000, 0.003, 900, 0.3), 0.0, 0.8),
               (body(rng, sec, 170, 0.04, 1000), 0.0, 1.0),
               (body(rng, sec - 0.006, 200, 0.035, 1100), 0.006, 0.8),
               (sub(sec, 100, 42, 0.07, 2.0), 0.0, 0.5),
               (D.crackle(sec, rng, 600 * np.exp(-D.tvec(sec) / 0.06) + 1, 0.0008, 3500), 0.01, 0.3))


@sound('mut_leech', 'gauge', -15.0, 0.42, event='흡혈: 체력이 참 (불길 포식·피 거름·처형의 숨)', borrowed='potion')
def leech(rng, v):
    """낮고 젖은 '후읍'(띠가 오르는 숨) + 맥박 두 번 (쿵-쿵). 물약 소리(유리병)와 갈린다."""
    sec = 0.42
    breath = D.sweep_bandpass(D.pink(sec, rng), D.curve(sec, 300, 1300, 'log'), 2.5) * swell(sec, 0.15, 1.3) * \
        np.clip((sec - D.tvec(sec)) / 0.12, 0, 1)
    return mix(sec,
               (tick(rng, sec, 900), 0.0, 0.3),
               (nz(breath), 0.0, 0.7),
               (sub(sec, 75, 50, 0.05, 1.4), 0.08, 0.7),
               (sub(sec - 0.24, 70, 48, 0.05, 1.4), 0.24, 0.55))


# ======================= 굽기 =======================
def file_names(name):
    k = SOUNDS[name]['variants']
    return [name] + [f'{name}_v{i}' for i in range(2, k + 1)]


def render(name, v=0):
    saved = S.SOUNDS
    S.SOUNDS = SOUNDS                    # S5의 마무리(길이·잔향·크기·앞 무음)를 그대로 쓴다
    try:
        s = SOUNDS[name]
        rng = D.make_rng('w3', name, v)
        x = np.asarray(s['fn'](rng, v), dtype=float)
        x = pad(x, s['sec'])
        x = D.highpass(x, 28)
        if s['room'] != 'dry':
            wet = s['wet'] if s['wet'] is not None else K4.ROOMS[s['room']]['wet']
            if s['variants'] > 1:
                wet *= 0.6
            x = D.reverb(x, K4.room_ir(s['room']), wet)
        x[:max(1, int(S.RATE * 0.0002))] *= np.linspace(0.0, 1.0, max(1, int(S.RATE * 0.0002)))
        x = D.fade(x, 0.0, min(0.04, s['sec'] * 0.2))
        y = D.master(x, s['target'], S.CEILING_DB)
        lead = 1.0 if s['group'] in S.QUICK else 5.0
        if M.measure(y)['lead_ms'] > lead:
            a = np.abs(y)
            j = int(np.argmax(a > a.max() * 0.03))
            y = D.master(pad(x[max(0, j - 5):], s['sec']), s['target'], S.CEILING_DB)
        return y
    finally:
        S.SOUNDS = saved


def manifest_entry(name):
    s = SOUNDS[name]
    return dict(group=s['group'], target=s['target'], length=s['sec'], variants=s['variants'], files=file_names(name),
                origin='w3_synth', sources=[SRC + '#' + name], situation=s['event'], borrowed=s['borrowed'], design=s['design'])


def bake(out=OUT, write_manifest=True):
    os.makedirs(out, exist_ok=True)
    done = []
    for name in SOUNDS:
        for v, f in enumerate(file_names(name)):
            G.write_wav(os.path.join(out, f + '.wav'), render(name, v))
            done.append(f)
    if write_manifest and out == OUT:
        path = os.path.join(OUT, 'MANIFEST.json')
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        for name in SOUNDS:
            doc['sounds'][name] = manifest_entry(name)
        doc['w3_names'] = list(SOUNDS)
        if 'W3' not in doc['about']:
            doc['about'] += ' W3(2026-12-11, tools/make_sfx_w3.py): 주인공 증강 소리 mut_* (origin w3_synth = 코드 합성).'
        with open(path, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    return done


def check():
    """빌려 쓰던 소리와의 스펙트럼 거리 (S5 기준 4 넘게면 다른 소리로 들린다), 크기·밝기."""
    import tempfile
    tmp = tempfile.mkdtemp()
    bake(tmp, False)
    print(f"{'이름':<16}{'빌린 소리':<20}{'거리':>6}{'크기dB':>8}{'피크dB':>8}{'앞ms':>6}")
    for name, s in SOUNDS.items():
        m = M.measure_file(os.path.join(tmp, name + '.wav'))
        y = M.read_wav(os.path.join(tmp, name + '.wav'))[0]
        path = os.path.join(OUT, s['borrowed'] + '.wav')
        dist = '-'
        if os.path.exists(path):
            dist = f"{M.spectrum_distance(y, M.read_wav(path)[0]):.1f}"
        print(f"{name:<16}{s['borrowed']:<20}{dist:>6}{m['loud_db']:>8.1f}{m['peak_db']:>8.1f}{m['lead_ms']:>6.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.check:
        check()
        return
    done = bake(a.out)
    print(f'W3 {len(SOUNDS)}종, 파일 {len(done)}개 -> {a.out}')


if __name__ == '__main__':
    main()
