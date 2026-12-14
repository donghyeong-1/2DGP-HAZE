"""B1 (2026-12-11) 원형의 검(주인공 무기) 새 기술 효과음: 공중 '검 쏘기', 강화 1단계 '모여 터지기', 2단계 '검 폭풍', 궁극기 '진홍 심판'.

사용자 (12/11) "궁극기랑 강화단계에 따른 스킬들의 차별점을 만들어라", "이펙트도 좀더 있어야할듯". 그림만이 아니라 소리도 단계마다 갈린다:
1단계는 짧게 모였다가 한 번 '쾅', 2단계는 0.6초 동안 도는 바람 + 베기 네 번 + 끝 '쾅', 궁극기는 하늘에 맺히는 울림 -> 쏟아짐 -> 대검.
W3(tools/make_sfx_w3.py)와 같은 길: 전부 코드 합성(numpy), 외부 음원·ElevenLabs 없음. 주인공 검의 낮은 쇠 울림(steel, HK)을 쓴다.

사용:
  python tools/make_sfx_b1.py               (assets/sfx_v6/b1_*.wav 굽기 + assets/sfx_v6/MANIFEST.json에 항목, 'b1_names')
  python tools/make_sfx_b1.py --out <폴더>   (다른 폴더에만, MANIFEST는 건드리지 않는다)
결정적: 다시 돌리면 같은 파일.
Z2(2026-12-14): b1_* 9종은 tools/make_sfx_z2.py(묶음 4)가 녹음 재료로 다시 만들었다. 이 도구를 돌리면 B1 합성판으로 되돌아간다
(예전 판 파일은 assets/sfx_v6_s5에도 있다).
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_sfx_s5 as S  # noqa: E402
import make_sfx_w3 as W  # noqa: E402
from make_sfx_s5 import D, K4, M, G, nz, pad, shing, crack, sub, thud, body, air, whistle, scrape, swell, tick, mix  # noqa: E402,F401
from make_sfx_w3 import steel, HK  # noqa: E402

OUT = S.OUT
SRC = 'code:tools/make_sfx_b1.py'
SOUNDS = {}


def sound(name, group, target, sec, variants=1, room='room', wet=None, event='', borrowed='', note=''):
    def deco(fn):
        assert name not in SOUNDS, name
        SOUNDS[name] = dict(fn=fn, group=group, target=target, sec=sec, variants=variants, room=room, wet=wet,
                            event=event, borrowed=borrowed, note=note, design=(fn.__doc__ or '').strip())
        return fn
    return deco


@sound('b1_air_shot', 'swing', -14.0, 0.28, event='공중 평타 검 쏘기: 여섯 자루가 조준한 쪽으로 잇달아 쏘아짐', borrowed='origin_blade_fly')
def air_shot(rng, v):
    """'틱' 여섯이 18ms 간격으로(자루마다 출발) + 앞으로 뻗는 '슈웅'(띠가 내려감) + 짧은 쇠 울림. 검 비(오름->내림)와 달리 한 방향."""
    sec = 0.28
    parts = [(air(rng, sec, 2600, 900, peak=0.25, q=1.3, start=0.26, end_f=700), 0.0, 1.0)]
    for i in range(6):
        parts.append((tick(rng, sec - 0.018 * i, 1700 + 120 * i), 0.018 * i, 0.32))
    parts += [(steel(rng, sec, 820, 0.06), 0.0, 0.3), (body(rng, sec, 180, 0.02, 900), 0.0, 0.3)]
    return mix(sec, *parts)


@sound('b1_enh1_gather', 'swing', -15.0, 0.16, event='강화 1단계: 여섯 자루가 조준점 둘레로 흩어져 모임', borrowed='origin_volley_out')
def enh1_gather(rng, v):
    """짧게 빨려 드는 '스읍'(잡음 띠가 올라가며 커짐) + 높은 쇠 울림 하나가 맺힘. 0.13초 뒤 터짐으로 이어진다."""
    sec = 0.16
    rise = air(rng, sec, 600, 3600, peak=0.95, q=1.6, start=0.16, end_f=3000) * swell(sec, 0.9, 1.8)
    return mix(sec, (nz(rise), 0.0, 1.0), (steel(rng, sec - 0.06, 1180, 0.08), 0.06, 0.3), (tick(rng, sec, 2400), 0.0, 0.25))


@sound('b1_enh1_burst', 'impact', -10.0, 0.50, event='강화 1단계 모여 터지기: 한가운데로 꽂히며 한 번 터짐', borrowed='swing_critical')
def enh1_burst(rng, v):
    """여섯 '탁'이 6ms 안에 한 점으로(거의 한 소리) + 맑은 칼날 '싱'(보라: 조금 높고 짧다) + 낮은 '쿵' + 몸통. 한 방에 끝난다."""
    sec = 0.50
    parts = [(crack(rng, sec, 1400, 9000, 0.002, 2200, 0.4), 0.0, 1.0)]
    for i in range(6):
        parts.append((steel(rng, sec, 900 * (0.94, 1.0, 1.06, 0.97, 1.1, 1.02)[i], 0.09), 0.001 * i, 0.22))
    parts += [(shing(rng, sec, HK * 1.3, 0.12, 0.35), 0.0, 0.45), (sub(sec, 120, 48, 0.08, 2.0), 0.0, 0.6),
              (body(rng, sec, 190, 0.04, 1300), 0.0, 0.9), (thud(rng, sec, 420, 0.04), 0.0, 0.4)]
    return mix(sec, *parts)


@sound('b1_storm_spin', 'swing', -13.0, 0.66, event='강화 2단계 검 폭풍: 여섯 자루가 조준점 둘레를 두 바퀴 돎', borrowed='swing_enh3')
def storm_spin(rng, v):
    """낮은 바람이 두 바퀴 울렁임(0.27초 주기로 커졌다 작아짐, 띠도 함께 오르내림) + 쇠 긁힘이 얇게. 1단계의 짧은 '스읍'과 갈린다."""
    sec = 0.66
    t = D.tvec(sec)
    wob = 0.55 + 0.45 * np.sin(2 * np.pi * t / 0.27 - np.pi / 2) ** 2
    wind = D.sweep_bandpass(D.pink(sec, rng), 500 + 900 * wob, 1.4) * wob * np.clip((sec - t) / 0.08, 0, 1) * np.clip(t / 0.03, 0, 1)
    grind = scrape(rng, sec, 1300, 900, 70.0, 3.0) * wob * 0.6
    return mix(sec, (nz(wind), 0.0, 1.0), (grind, 0.0, 0.25), (body(rng, sec, 130, 0.06, 600), 0.0, 0.3))


@sound('b1_storm_cut', 'material', -15.0, 0.20, variants=3, event='검 폭풍: 도는 검이 한 번 벰 (네 번)', borrowed='origin_blade_hit')
def storm_cut(rng, v):
    """짧고 가벼운 '챙' (쇠 울림 + 작은 딱). 네 번 이어도 흐려지지 않게 꼬리가 없다."""
    sec, k = 0.20, S.VK[v]
    return mix(sec,
               (crack(rng, sec, 2200, 9000, 0.0012, 3200 * k, 0.3), 0.0, 0.8),
               (steel(rng, sec, 860 * k, 0.04), 0.0, 0.5),
               (body(rng, sec, 260 * k, 0.012, 1600), 0.0, 0.35))


@sound('b1_storm_end', 'big', -10.0, 0.70, room='hall', wet=0.18, event='검 폭풍 끝: 여섯 자루가 한가운데로 꽂히며 크게 터짐', borrowed='swing_critical')
def storm_end(rng, v):
    """여섯 '탁'이 30ms에 걸쳐 차례로 조여 듦 + 금빛 쇠 울림 넷(길게) + 깊은 '쿵' + 바람이 빠져나감."""
    sec = 0.70
    parts = [(crack(rng, sec, 1200, 8000, 0.003, 1800, 0.4), 0.03, 1.0)]
    for i, at in enumerate((0.0, 0.006, 0.012, 0.018, 0.024, 0.03)):
        parts.append((crack(rng, sec - at, 1600, 7000, 0.0015, 2400, 0.2), at, 0.3))
    for f, g in ((700, 0.45), (1050, 0.35), (1400, 0.25), (520, 0.4)):
        parts.append((steel(rng, sec, f, 0.22), 0.03, g))
    parts += [(sub(sec, 100, 40, 0.12, 2.2), 0.03, 0.75), (body(rng, sec, 160, 0.05, 1000), 0.03, 0.9),
              (air(rng, sec - 0.05, 1600, 300, peak=0.1, q=0.9, start=0.5, end_f=250), 0.05, 0.4)]
    return mix(sec, *parts)


@sound('b1_ult_swell', 'big', -12.0, 0.62, room='hall', wet=0.25, event='궁극기: 머리 위 하늘에 수십 자루가 맺힘', borrowed='origin_prison')
def ult_swell(rng, v):
    """쇠 울림 열둘이 아래에서 위로 40ms 간격으로 겹쳐 쌓임(합창처럼) + 커지는 바람 + 낮은 웅. N-00 감옥(한 점 '착')과 갈린다."""
    sec = 0.62
    parts = [(air(rng, sec, 300, 2400, peak=0.9, q=1.0, start=0.6, end_f=2000) * swell(sec, 0.6, 1.5), 0.0, 0.8),
             (sub(sec, 70, 90, 0.4, 1.0) * swell(sec, 0.5, 1.2), 0.0, 0.4)]
    for i in range(12):
        at = 0.04 * i
        parts.append((steel(rng, sec - at, 560 * (1.06 ** i), 0.18), at, 0.13))
    return mix(sec, *parts)


@sound('b1_ult_rain', 'impact', -12.0, 0.42, event='궁극기: 하늘의 검이 화면 안 적 모두에게 한 번 쏟아짐 (네 번)', borrowed='origin_blade_hit')
def ult_rain(rng, v):
    """빽빽한 '타타타탁'(80ms 안에 열 번쯤) + 바닥 '툭' 여럿 + 쇠 울림 낮게. 한 번에 여러 자루가 꽂힌다."""
    sec = 0.42
    rate = 140 * np.exp(-D.tvec(sec) / 0.05) + 1
    return mix(sec,
               (D.crackle(sec, rng, rate, 0.0015, 5000), 0.0, 0.9),
               (crack(rng, sec, 1300, 7000, 0.002, 1700, 0.35), 0.0, 0.7),
               (thud(rng, sec, 480, 0.03), 0.0, 0.6),
               (steel(rng, sec, 680, 0.08), 0.0, 0.35),
               (sub(sec, 130, 60, 0.05, 1.8), 0.0, 0.35))


@sound('b1_ult_great', 'big', -9.0, 1.10, room='hall', wet=0.25, event='궁극기 마무리: 주인공의 대검이 떨어져 꽂히고 빛기둥이 섬', borrowed='origin_great_impact')
def ult_great(rng, v):
    """무거운 '콰앙': 날카로운 터짐 + 아주 낮은 '쿵'(긴 꼬리) + 낮은 쇠 울림 셋이 길게 + 바닥이 갈라지는 잔해. N-00 대검보다 한 옥타브 낮은 쇠."""
    sec = 1.10
    return mix(sec,
               (crack(rng, sec, 900, 9000, 0.004, 1500, 0.5), 0.0, 1.0),
               (sub(sec, 80, 30, 0.3, 2.4), 0.0, 1.0),
               (body(rng, sec, 120, 0.08, 800), 0.0, 0.9),
               (steel(rng, sec, 430, 0.45), 0.0, 0.45),
               (steel(rng, sec, 640, 0.35), 0.004, 0.35),
               (steel(rng, sec, 910, 0.25), 0.008, 0.25),
               (K4.debris(rng, sec, 10, 600, 3200, 0.05, 0.5, 0.006), 0.03, 0.35))


# ======================= 굽기 (W3와 같은 마무리) =======================
def file_names(name):
    k = SOUNDS[name]['variants']
    return [name] + [f'{name}_v{i}' for i in range(2, k + 1)]


def render(name, v=0):
    saved = S.SOUNDS
    S.SOUNDS = SOUNDS
    try:
        s = SOUNDS[name]
        rng = D.make_rng('b1', name, v)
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
                origin='b1_synth', sources=[SRC + '#' + name], situation=s['event'], borrowed=s['borrowed'], design=s['design'])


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
        doc['b1_names'] = list(SOUNDS)
        if 'B1' not in doc['about']:
            doc['about'] += ' B1(2026-12-11, tools/make_sfx_b1.py): 원형의 검 새 기술 소리 b1_* (origin b1_synth = 코드 합성).'
        with open(path, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()
    done = bake(a.out)
    print(f'B1 {len(SOUNDS)}종, 파일 {len(done)}개 -> {a.out}')


if __name__ == '__main__':
    main()
