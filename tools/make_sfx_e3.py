"""효과음 v6 다시 만들기 E3 (2026-11-30). 사용자: "권총은 합격, 파이프랑 건틀릿 기본공격은 합격 나머지는 불합격이다.
사슬 기본공격은 무슨 무겁고 둔탁한 사슬로 내려 찍는 느낌이 아니라 목걸이 체인 흔들리는 소리가 난다. 다른 무기들 대쉬 공격도
너무 작고, 타격감도 안좋고 궁극기도 너무 웅장하지도 않고 전체적으로 문제가 있음. 다시 제작바람"

이 도구는 API를 부르지 않는다(원본 만들기는 tools/elevenlabs_gen.py --e3). 하는 일:
- KEEP(합격 소리와 그 사건에 겹쳐 나는 공통 소리)은 assets/sfx_v6의 파일을 바이트 그대로 둔다(MANIFEST 항목도 그대로).
- 나머지는 E3 원본(assets/sfx_src/elevenlabs_e3/<이름>__<겹>__<n>.wav, 커밋하지 않음)에서 고르고 겹쳐 굽는다.
  - 고르기(들을 수 없어 수치로): E2 점수(앞 무음·창 밖 에너지·사건 수·목소리 주기성·잘림)에 무게감 점수를 더한다.
    무게감 = 1kHz 아래 에너지 비율(weight), 4kHz 위 비율(high), 앞 40ms 안에 최대값이 오는지(attack).
    무거운 소리(heavy)는 weight가 낮거나 high가 크면(목걸이 짤랑처럼 고역만 있는 소리) 크게 깎는다.
  - 겹 쌓기: 겹 a(얼굴) + 겹 b(몸통, 있으면) 를 소리가 시작되는 곳에 맞춰 더하고, 필요하면 코드 합성 저음 붐(sub)을 아래에 깐다.
    궁극기·큰 타격은 합성 잔향(verb, 넓은 홀)을 더해 꼬리를 길게.
  - 마무리: 게임 길이로 자르고 꼬리 페이드, 목표 크기(가장 큰 50ms RMS)·최대 -1.25dBFS (v4~v6와 같은 dsp.master).
- 덮어쓰기 전에 E2판을 assets/sfx_v6_e2/로 남긴다(다시 만든 이름만, 효과음 듣기 V로 비교).

사용:
  python tools/make_sfx_e3.py --check            (표가 맞는지: 모든 이름이 KEEP 또는 프롬프트 표에 있는지)
  python tools/make_sfx_e3.py --backup           (E2판을 assets/sfx_v6_e2/로 복사, 한 번만)
  python tools/make_sfx_e3.py --only chain_crack chain_swing_1
  python tools/make_sfx_e3.py                    (원본이 있는 다시 만들 이름 모두 + MANIFEST.json)
  python tools/make_sfx_e3.py --report --only chain_crack   (후보 수치만)
필요: numpy, scipy (게임 실행에는 필요 없다)
"""
import argparse
import csv
import glob
import json
import os
import re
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
E2_KEEP = os.path.join(ROOT, 'assets', 'sfx_v6_e2')
RAW = os.path.join(ROOT, 'assets', 'sfx_src', 'elevenlabs_e3')
PROMPTS = os.path.join(ROOT, 'docs', 'elevenlabs', 'prompts_e3.csv')
RATE = G.RATE
CEILING_DB = G.CEILING_DB

# ----- 지킬 것 (바이트 그대로). 이름 -> 까닭 -----
_PISTOL = ('shot', 'shot_fade', 'shot_awake', 'shot_critical', 'shot_big', 'shot_rail', 'impact_pistol', 'pistol_reload',
           'pistol_reload_done', 'pistol_shell', 'charge_pistol', 'charge_land_pistol', 'pistol_dive_volley', 'pistol_dive_shot',
           'ult_ki_sight', 'ult_ki_seed', 'ult_ki_gather', 'ult_ki_shot', 'ult_ki_lance', 'ult_ki_burst', 'ult_final_pistol',
           'exec_pistol_seeds', 'exec_pistol_pop')
_MATERIAL = ('enemy_hit', 'hit_flesh', 'hit_beast', 'hit_small', 'hit_armor', 'hit_mech', 'hit_armor_crystal', 'hit_crystal',
             'hit_ethereal', 'hit_boss_metal', 'hit_boss_crystal', 'hit_organic')
KEEP = {**{n: '쌍권총 전용 소리 (합격)' for n in _PISTOL},
        **{n: '철파이프 평타 1·2·3타와 명중 (합격)' for n in ('swing_1', 'swing_2', 'swing_3', 'impact_pipe', 'impact_pipe_heavy')},
        **{n: '건틀릿 평타 1·2·3타와 명중 (합격)' for n in ('punch_1', 'punch_2', 'punch_3', 'impact_gauntlet')},
        **{n: '적 재질 소리: 합격한 쌍권총·평타 명중에 늘 겹쳐 난다(enemy.take_damage)' for n in _MATERIAL},
        **{n: '강화 명중: 쌍권총 강화 탄과 쌍권총 처형(DashExecution.on_hit)에서 난다'
           for n in ('impact_enh1', 'impact_enh2', 'impact_enh3')},
        'ult_cast': '궁극기 시전 공통: 쌍권총 궁극기에서 난다. 다른 세 무기는 E3 새 이름 ult_cast_<무기>',
        'ult_hit': '처형 첫 일격 공통(FinisherCut): 쌍권총 처형에서도 난다. 다른 무기는 위에 무기 소리를 겹친다',
        'charge_start': '차징 게이지 공통: 쌍권총 차징에서 난다',
        'charge_full': '차징 게이지 공통: 쌍권총 차징에서 난다',
        'charge_dive': '점프 차징 낙하 공통: 쌍권총 찍기에서 난다',
        'charge_land': '점프 차징 착지 공통: 쌍권총 찍기(Pistols.charge_land가 공통을 부른다)에서 난다. 철파이프는 위에 charge_land_pipe',
        **{f'mark_{k}': '대시 공격 표식 공통: 쌍권총 대시 공격에서 난다' for k in (1, 2, 3)},
        'dash': '주인공 대시 공통: 쌍권총 대시 공격에서 난다(무기마다 대시 공격 소리를 위에 겹친다)'}
V5_ONLY = ('impact_knife', 'ult_final_knife')        # 예전 식칼(지금 무기에 없다): 그대로 v5 합성

# ----- E3 새 이름: 쌍권총과 같이 쓰던 공통 소리를 다른 세 무기만 바꾸려고 나눈다 (src/weapon.py play_new, 쌍권총은 공통 소리) -----
NEW = {**{f'ult_cast_{w}': dict(group='boss', situation=f'{k} 궁극기 시전(E3): 모으기 상승음 -> 터지는 강타 -> 긴 꼬리 (쌍권총은 공통 ult_cast)')
          for w, k in (('pipe', '철파이프'), ('gauntlet', '건틀릿'), ('chain', '사슬'))},
       **{f'exec_hit_{w}': dict(group='impact', situation=f'{k} 대시 3타 처형 둘째 일격의 몸통 쾅(E3, 쌍권총은 공통 impact_enh2)')
          for w, k in (('pipe', '철파이프'), ('gauntlet', '건틀릿'), ('chain', '사슬'))}}

# ----- 한 원본에서 음 높이를 올려 만드는 소리 (E2와 같은 사다리, 표식은 지킨다) -----
LADDER = {k: v for k, v in G.LADDER.items() if not k.startswith('mark_')}

# ----- 우선순위 (사용자 지시 순서: 사슬 평타 -> 대시 공격 -> 궁극기 -> 나머지) -----
P1 = ('chain_swing_1', 'chain_swing_2', 'chain_swing_3', 'chain_swing_air', 'chain_crack', 'chain_crack_ground', 'chain_cinch',
      'chain_latch', 'chain_latch_heavy', 'chain_clash', 'chain_throw', 'chain_throw_fade', 'chain_throw_awake',
      'chain_throw_critical', 'chain_throw_enhanced', 'charge_chain', 'chain_serpent', 'chain_bite', 'chain_squeeze',
      'chain_spread', 'chain_reel_in', 'charge_land_chain', 'chain_quake')
P2 = ('chain_sweep', 'chain_reel', 'exec_chain_wrap', 'exec_chain_cinch', 'exec_hit_chain', 'swing_dash', 'impact_pipe_dash',
      'exec_start', 'exec_pipe_clang', 'exec_hit_pipe', 'gauntlet_rush', 'gauntlet_burst', 'gauntlet_wall', 'exec_gauntlet_pulse',
      'exec_gauntlet_uppercut', 'exec_hit_gauntlet')
P3 = ('ult_cast_pipe', 'ult_cast_gauntlet', 'ult_cast_chain', 'pipe_ult_blink', 'pipe_ult_surge', 'ult_final_pipe',
      'ult_gauntlet_gather', 'ult_gauntlet_pulse_1', 'ult_gauntlet_pulse_3', 'ult_gauntlet_rush', 'ult_gauntlet_punch',
      'ult_gauntlet_crash', 'ult_gauntlet_combo_2', 'ult_gauntlet_wall', 'ult_final_gauntlet', 'ult_gauntlet_collapse',
      'ult_chain_unbind', 'ult_chain_release', 'ult_chain_volley', 'ult_chain_pull', 'ult_chain_gather', 'ult_final_chain')
# 4번(그 밖의 나머지) 가운데 크레딧이 빠듯하면 마지막에 만드는 것
P4_LAST = ('amb_drip', 'amb_steam', 'amb_wind', 'amb_forge', 'ark_field', 'ui_title_move', 'ui_value', 'ui_back', 'ui_start')


# 공용 몸통 층(겹 쌓기 재료): 프롬프트 표에서 이름이 '_'로 시작하는 줄. 여러 소리가 나눠 쓴다(크레딧 절약)
POOLS = ('_thud', '_boom', '_lowwhoosh', '_clunk', '_crunch', '_steelring', '_energy', '_ulttail')


def priority(name):
    if name in POOLS:
        return 0, POOLS.index(name)
    for i, p in enumerate((P1, P2, P3)):
        if name in p:
            return i + 1, p.index(name)
    return (5 if name in P4_LAST else 4), 0


# ----- 굽는 법. 이름 -> 바꿀 값 (없으면 v5 MANIFEST의 길이·목표 크기, kind는 무리에서) -----
# kind: heavy(무거운 타격·폭발), hwhoosh(무거운 휘두르기·던지기: 타격 없이 무게), plain(무게 검사 없음)
# sub: 코드 합성 저음 붐 (시작 Hz, 끝 Hz, 시간 상수 s, 크기 0~1)   verb: 합성 잔향 (꼬리 시간 상수 s, 젖은 양)
# b: 겹 b의 크기 (겹 a 최대값 기준)   hp: 덜어 낼 낮은 음(Hz)
SUB_HIT = (95, 40, 0.09, 0.55)
SUB_BIG = (70, 30, 0.22, 0.6)
SUB_ULT = (60, 26, 0.45, 0.65)
VERB_HALL = (0.9, 0.35)
VERB_ROOM = (0.35, 0.18)
SPEC = {
    # 1. 사슬 평타·차징·처형·찍기: 굵은 쇠사슬
    'chain_swing_1': dict(length=0.3, target=-14.5, kind='hwhoosh'),
    'chain_swing_2': dict(length=0.3, target=-14.5, kind='hwhoosh'),
    'chain_swing_3': dict(length=0.5, target=-13.0, kind='hwhoosh'),
    'chain_swing_air': dict(length=0.3, target=-14.5, kind='hwhoosh'),
    'chain_crack': dict(length=0.32, target=-9.5, kind='heavy', b=0.7, sub=SUB_HIT),
    'chain_crack_ground': dict(length=0.42, target=-9.0, kind='heavy', sub=SUB_HIT),
    'chain_cinch': dict(length=0.42, target=-9.5, kind='heavy', sub=SUB_HIT),
    'chain_latch': dict(length=0.3, target=-10.0, kind='heavy', sub=SUB_HIT),
    'chain_latch_heavy': dict(length=0.4, target=-9.0, kind='heavy', sub=SUB_HIT),
    'chain_clash': dict(length=0.4, target=-9.5, kind='heavy'),
    'chain_throw': dict(length=0.36, target=-13.0, kind='hwhoosh'),
    'chain_throw_fade': dict(length=0.36, target=-15.0, kind='hwhoosh'),
    'chain_throw_awake': dict(length=0.36, target=-13.0, kind='hwhoosh'),
    'chain_throw_critical': dict(length=0.36, target=-12.5, kind='hwhoosh'),
    'chain_throw_enhanced': dict(length=0.4, target=-12.0, kind='hwhoosh'),
    'charge_chain': dict(length=0.6, target=-11.0, kind='hwhoosh'),
    'chain_serpent': dict(length=0.7, target=-11.0, kind='heavy'),
    'chain_bite': dict(length=0.32, target=-9.5, kind='heavy', sub=SUB_HIT),
    'chain_squeeze': dict(length=0.5, target=-9.5, kind='heavy'),
    'chain_spread': dict(length=0.55, target=-11.0, kind='hwhoosh'),
    'chain_reel_in': dict(length=0.45, target=-10.0, kind='heavy'),
    'charge_land_chain': dict(length=0.5, target=-11.0, kind='heavy'),
    'chain_quake': dict(length=0.9, target=-8.5, kind='heavy', sub=SUB_BIG, verb=VERB_ROOM),
    # 2. 대시 공격(철파이프·건틀릿·사슬): 크고 날카로운 앞소리 + 두꺼운 몸통 + 짧은 꼬리
    'chain_sweep': dict(length=0.4, target=-12.0, kind='hwhoosh'),
    'chain_reel': dict(length=0.5, target=-10.0, kind='heavy', sub=SUB_HIT),
    'exec_chain_wrap': dict(length=0.35, target=-12.0, kind='hwhoosh'),
    'exec_chain_cinch': dict(length=0.6, target=-8.5, kind='heavy', sub=SUB_BIG),
    'exec_hit_chain': dict(length=0.6, target=-8.5, kind='heavy', sub=SUB_BIG, verb=VERB_ROOM),
    'swing_dash': dict(length=0.26, target=-13.5, kind='hwhoosh'),
    'impact_pipe_dash': dict(length=0.34, target=-8.5, kind='heavy', b=0.7, sub=SUB_HIT),
    'exec_start': dict(length=0.35, target=-12.5, kind='plain'),
    'exec_pipe_clang': dict(length=0.75, target=-8.0, kind='heavy', sub=SUB_BIG, verb=VERB_ROOM),
    'exec_hit_pipe': dict(length=0.6, target=-8.5, kind='heavy', sub=SUB_BIG, verb=VERB_ROOM),
    'gauntlet_rush': dict(length=0.38, target=-11.5, kind='hwhoosh', sub=SUB_HIT),
    'gauntlet_burst': dict(length=0.42, target=-9.0, kind='heavy', sub=SUB_HIT),
    'gauntlet_wall': dict(length=0.4, target=-10.0, kind='heavy', sub=SUB_HIT),
    'exec_gauntlet_pulse': dict(length=0.35, target=-11.5, kind='heavy'),
    'exec_gauntlet_uppercut': dict(length=0.9, target=-8.0, kind='heavy', sub=SUB_BIG, verb=VERB_ROOM),
    'exec_hit_gauntlet': dict(length=0.6, target=-8.5, kind='heavy', sub=SUB_BIG, verb=VERB_ROOM),
    # 3. 궁극기(철파이프·건틀릿·사슬): 깊은 붐 + 넓은 잔향 + 긴 꼬리
    'ult_cast_pipe': dict(length=1.6, target=-9.5, kind='heavy', start='window', sub=SUB_ULT, verb=VERB_HALL, at='peak'),
    'ult_cast_gauntlet': dict(length=1.6, target=-9.5, kind='heavy', start='window', sub=SUB_ULT, verb=VERB_HALL, at='peak'),
    'ult_cast_chain': dict(length=1.6, target=-9.5, kind='heavy', start='window', sub=SUB_ULT, verb=VERB_HALL, at='peak'),
    'pipe_ult_blink': dict(length=0.3, target=-11.0, kind='heavy'),
    'pipe_ult_surge': dict(length=1.0, target=-10.0, kind='heavy', start='window', verb=VERB_HALL),
    'ult_final_pipe': dict(length=2.4, target=-7.5, kind='heavy', sub=SUB_ULT, verb=VERB_HALL),
    'ult_gauntlet_gather': dict(length=0.7, target=-10.5, kind='plain'),
    'ult_gauntlet_pulse_1': dict(length=0.3, target=-12.0, kind='heavy'),
    'ult_gauntlet_pulse_2': dict(length=0.32, target=-11.5, kind='heavy'),
    'ult_gauntlet_pulse_3': dict(length=0.55, target=-9.5, kind='heavy', sub=SUB_BIG),
    'ult_gauntlet_rush': dict(length=0.6, target=-10.0, kind='hwhoosh', sub=SUB_HIT),
    'ult_gauntlet_punch': dict(length=1.2, target=-7.5, kind='heavy', sub=SUB_ULT, verb=VERB_HALL),
    'ult_gauntlet_crash': dict(length=0.4, target=-9.5, kind='heavy', sub=SUB_HIT),
    'ult_gauntlet_combo_2': dict(length=0.35, target=-15.0, kind='plain'),
    'ult_gauntlet_combo_3': dict(length=0.35, target=-14.5, kind='plain'),
    'ult_gauntlet_combo_4': dict(length=0.35, target=-14.0, kind='plain'),
    'ult_gauntlet_combo_5': dict(length=0.35, target=-13.5, kind='plain'),
    'ult_gauntlet_wall': dict(length=1.0, target=-8.0, kind='heavy', sub=SUB_BIG, verb=VERB_HALL),
    'ult_final_gauntlet': dict(length=2.4, target=-7.5, kind='heavy', sub=SUB_ULT, verb=VERB_HALL),
    'ult_gauntlet_collapse': dict(length=1.4, target=-8.5, kind='heavy', verb=VERB_HALL),
    'ult_chain_unbind': dict(length=0.4, target=-12.0, kind='hwhoosh'),
    'ult_chain_release': dict(length=1.2, target=-8.0, kind='heavy', sub=SUB_BIG, verb=VERB_HALL),
    'ult_chain_volley': dict(length=0.3, target=-10.5, kind='heavy'),
    'ult_chain_pull': dict(length=0.6, target=-9.5, kind='heavy'),
    'ult_chain_gather': dict(length=0.9, target=-8.5, kind='heavy', sub=SUB_BIG, verb=VERB_HALL),
    'ult_final_chain': dict(length=2.4, target=-7.5, kind='heavy', sub=SUB_ULT, verb=VERB_HALL),
    # 4. 그 밖: 무게가 필요한 것만 고친다 (나머지는 v5 길이·크기)
    'swing_plunge': dict(kind='hwhoosh'),
    'swing_enh1': dict(kind='hwhoosh'), 'swing_enh2': dict(kind='hwhoosh'), 'swing_enh3': dict(kind='hwhoosh'),
    'impact_pipe_air': dict(kind='heavy', target=-10.0),
    'impact_pipe_plunge': dict(length=0.6, target=-8.5, kind='heavy', sub=SUB_BIG),
    'charge_pipe': dict(kind='hwhoosh'),
    'charge_pipe_smash': dict(length=0.75, target=-8.0, kind='heavy', sub=SUB_BIG, verb=VERB_ROOM),
    'charge_land_pipe': dict(length=0.65, target=-10.0, kind='heavy'),
    'charge_gauntlet': dict(length=0.5, target=-11.5, kind='hwhoosh', sub=SUB_HIT),
    'charge_land_gauntlet': dict(length=0.8, target=-8.0, kind='heavy', sub=SUB_BIG, verb=VERB_ROOM),
    'hit': dict(kind='heavy'),
    'enemy_die': dict(kind='heavy'),
    'kill_last': dict(length=1.2, target=-9.0, kind='heavy', verb=VERB_HALL),
    'overload': dict(length=1.3, target=-7.5, kind='heavy', sub=SUB_BIG, verb=VERB_HALL),
    'death': dict(length=1.3, target=-8.5, kind='heavy', start='onset', verb=VERB_HALL),
    'enhance_3': dict(length=1.0, kind='plain'),
    'ark_roar': dict(length=1.0, kind='plain'),
    'ark_burst': dict(length=0.8, kind='heavy'),
}
# 끌기·긁기(긴 중고역 잡음이 몸통을 덮는 사슬 소리): 1.5kHz 위를 더 덜고 쇠고리 쿵·둔탁한 쿵을 크게
DRAG = dict(shelf=(1500, -9.0), pool=[('_clunk', 0.8), ('_thud', 1.0)], want=(0.4, 0.25))   # 긁는 결은 원래 중음이라 기준을 조금 낮춘다
for _n in ('chain_squeeze', 'chain_reel_in', 'charge_land_chain', 'chain_serpent', 'chain_reel', 'ult_chain_pull', 'chain_bite'):
    SPEC[_n] = dict(SPEC.get(_n, {}), **DRAG)
BIG_FACE = ('ult_gauntlet_punch', 'ult_gauntlet_wall', 'ult_chain_release', 'ult_chain_gather', 'exec_pipe_clang',
            'exec_gauntlet_uppercut', 'exec_chain_cinch', 'ult_gauntlet_collapse', 'pipe_ult_surge')
for _n in [n for n in SPEC if n.startswith(('ult_final_', 'ult_cast_', 'exec_hit_'))] + list(BIG_FACE):
    SPEC[_n] = dict(SPEC[_n], sub=None)       # 얼굴이 이미 저음 붐이라 합성 붐은 더하지 않는다
LONG_OK = 2.5        # 궁극기·큰 소리는 꼬리를 길게 (E2까지 1초 상한, E3 사용자 "궁극기도 너무 웅장하지도 않고")
GAIN = {             # config.SFX_GAIN_V6 (재생 배율): 대시 공격·처형·궁극기는 게임 안에서 확실히 크게 (파일 최대값 규칙은 그대로)
    'impact_pipe_dash': 1.3, 'swing_dash': 1.2, 'gauntlet_rush': 1.25, 'gauntlet_burst': 1.25, 'chain_sweep': 1.2,
    'chain_reel': 1.2, 'exec_hit_pipe': 1.3, 'exec_hit_gauntlet': 1.3, 'exec_hit_chain': 1.3, 'exec_pipe_clang': 1.25,
    'exec_gauntlet_uppercut': 1.25, 'exec_chain_cinch': 1.25, 'chain_crack': 1.2, 'chain_crack_ground': 1.2,
    'chain_cinch': 1.2, 'ult_cast_pipe': 1.3, 'ult_cast_gauntlet': 1.3, 'ult_cast_chain': 1.3, 'ult_final_pipe': 1.4,
    'ult_final_gauntlet': 1.4, 'ult_final_chain': 1.4, 'ult_gauntlet_punch': 1.35, 'ult_chain_release': 1.3,
    'ult_gauntlet_wall': 1.25, 'ult_chain_gather': 1.25, 'pipe_ult_surge': 1.2, 'ult_gauntlet_collapse': 1.25}
HEAVY_GROUPS = ('impact', 'big')
HP = {'heavy': 28, 'hwhoosh': 45}
# 무게 기준: 합격한 소리(E2 그대로 남긴 impact_pipe·impact_gauntlet·swing_1·punch_1·shot·impact_pistol)의 값
#   1kHz 아래(weight) 0.47~0.84, 4kHz 위(high) 0.03~0.11. E2의 사슬 소리는 high 0.73~0.98(목걸이 짤랑)이었다.
WANT = {'heavy': (0.6, 0.15), 'hwhoosh': (0.55, 0.2)}
# 소리 다듬기(tone): 사슬은 음을 내리고(크고 굵은 쇠사슬로 들리게) 4kHz 위를 덜어 짤랑을 줄인다. 다른 무거운 소리는 고역만 조금.
CHAIN_PREFIX = ('chain_', 'charge_chain', 'charge_land_chain', 'exec_chain', 'exec_hit_chain', 'ult_chain', 'ult_cast_chain',
                'ult_final_chain')
TONE_CHAIN = {'heavy': dict(pitch=-2.0, shelf=(3500, -9.0)), 'hwhoosh': dict(pitch=-3.0, shelf=(3000, -9.0)),
              'plain': dict(pitch=-2.0, shelf=(3500, -6.0))}
TONE_HEAVY = dict(pitch=0.0, shelf=(5000, -4.0))


def v5_manifest():
    return G.v5_manifest()


def prompt_rows():
    """[(이름, 겹, 길이, 영향, 영어 프롬프트)] 표 순서."""
    with open(PROMPTS, encoding='utf-8-sig') as f:
        return [(r['name'], r['layer'], float(r['duration']), float(r['influence']), r['prompt_en']) for r in csv.DictReader(f)]


def remade_names():
    """다시 만들 이름(사다리 포함) = v5 이름 + 새 이름 - 지킬 것 - 식칼."""
    man = v5_manifest()
    return [n for n in list(man) + list(NEW) if n not in KEEP and n not in V5_ONLY]


def spec_of(name):
    """이름의 굽는 값: v5 MANIFEST(또는 NEW) 위에 SPEC."""
    if name in POOLS:
        return dict(group='impact', length=1.0, target=-10.0, variants=1, situation='공용 몸통 층', kind='plain', start='onset',
                    pitch=0.0, shelf=None)
    man = v5_manifest()
    base = dict(man[name]) if name in man else dict(NEW[name], variants=1, length=SPEC[name]['length'], target=SPEC[name]['target'])
    s = dict(group=base['group'], length=base['length'], target=base['target'], variants=base.get('variants', 1),
             situation=base['situation'])
    s['kind'] = 'heavy' if s['group'] in HEAVY_GROUPS else 'plain'
    s.update(SPEC.get(name, {}))
    if name == 'step':
        s['variants'] = 6
    s.setdefault('start', 'onset' if s['group'] in G.QUICK or s['kind'] == 'heavy' else 'window')
    if name.startswith(CHAIN_PREFIX):
        tone = TONE_CHAIN[s['kind']]
    elif s['kind'] in ('heavy', 'hwhoosh'):
        tone = TONE_HEAVY
    else:
        tone = dict(pitch=0.0, shelf=None)
    for k, v in tone.items():
        s.setdefault(k, v)
    s.setdefault('pool', default_pool(name, s))
    return s


def default_pool(name, s):
    """겹 쌓기 기본값 [(공용 층, 크기)]: 사슬 타격 = 굵은 쇠고리 쿵 + 둔탁한 쿵, 사슬 휘두르기 = 낮은 휙,
    큰 타격(처형·궁극기·폭발) = 큰 붐, 궁극기 마무리 = 긴 꼬리. 그 밖의 무거운 소리 = 둔탁한 쿵."""
    chain = name.startswith(CHAIN_PREFIX)
    ult = name.startswith(('ult_final_', 'ult_cast_'))
    if ult or name.startswith('exec_hit_') or name in BIG_FACE:
        # 큰 소리의 얼굴(ElevenLabs '거대한 붐')은 거의 저음뿐이었다(120Hz 아래 97%, 4kHz 위 0%): 작은 스피커에서도 들리게
        # 중고역 겹(파열음·쇠 종소리·방전)을 얹고, 궁극기는 긴 꼬리를 깐다
        w = 'pipe' if 'pipe' in name else ('gauntlet' if 'gauntlet' in name else 'chain')
        top = {'pipe': [('_steelring', 1.0), ('_crunch', 0.8)], 'gauntlet': [('_crunch', 0.9), ('_energy', 0.7)],
               'chain': [('_clunk', 1.0), ('_crunch', 0.8)]}[w]
        return top + ([('_ulttail', 0.3)] if ult else [])
    if s['kind'] == 'hwhoosh':
        return [('_lowwhoosh', 0.7)] + ([('_clunk', 0.35)] if chain else [])
    if s['kind'] != 'heavy':
        return []
    big = s['length'] >= 0.55 or s['target'] >= -8.5
    if chain:
        own = 'b' in s                                   # 제 몸통 겹이 있으면 공용 쿵은 빼고 쇠고리만
        return [('_clunk', 0.55)] + ([] if own else [('_boom' if big else '_thud', 0.6)])
    # 무거운 타격의 얼굴도 저음 쪽으로 쏠려 나왔다: 파열음(앞소리·중고역)을 얹고 둔탁한 쿵은 작게
    return [('_crunch', 0.6), ('_boom' if big else '_thud', 0.35)]


def shape(x, s):
    """음 높이 내리기(pitch 반음, 다시 뽑기라 길어진다) + 고역 덜기(shelf: 그 Hz 위를 dB만큼)."""
    x = np.asarray(x, float)
    if s.get('pitch'):
        x = G.pitch(x, s['pitch'])
    if s.get('shelf'):
        fc, gdb = s['shelf']
        x = x + (10 ** (gdb / 20) - 1) * D.highpass(x, fc, order=2)
    return x


def check():
    """모든 이름이 지킬 것·사다리·프롬프트 표 가운데 하나에 있는지, 표에 모르는 이름이 없는지."""
    rows = prompt_rows()
    have = {r[0] for r in rows}
    need = [n for n in remade_names() if n not in LADDER]
    missing = [n for n in need if n not in have]
    extra = sorted(have - set(need) - set(POOLS))
    assert not missing, ('프롬프트가 없다', missing)
    assert not extra, ('표에 모르는 이름', extra)
    for n in KEEP:
        assert os.path.exists(os.path.join(OUT, n + '.wav')), n
    return len(need), len(KEEP)


# ----- 수치 -----
def bands(x):
    """에너지 비율: sub(<120Hz), weight(<1kHz), high(>4kHz)."""
    x = np.asarray(x, float)
    s = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    tot = float(s.sum()) or 1.0
    return dict(sub=float(s[f < 120].sum() / tot), weight=float(s[f < 1000].sum() / tot), high=float(s[f > 4000].sum() / tot))


def weight_metrics(x):
    """무게감 지표 (비교판·표에 쓰는 값): bands + 앞 40ms 안의 최대값 비율(attack, 1이면 가장 큰 순간이 앞에 있다) + RMS."""
    x = np.asarray(x, float)
    b = bands(x)
    a = np.abs(x)
    peak = a.max() + 1e-12
    b['attack'] = float(a[:int(RATE * 0.04)].max() / peak)
    b['loud_db'] = M.measure(x)['loud_db']
    return {k: round(v, 3) for k, v in b.items()}


def score(name, x, clipped, s):
    """작을수록 좋다. E2 점수 + 무게감."""
    m = G.analyse(name, x, clipped, min(s['length'], 1.0), s['group'])
    sc = m['score'] - max(0.0, m['low'] - 0.9) * 10          # E2의 '저음 쏠림' 벌점은 무거운 소리에는 빼고 아래에서 따로
    m['base'] = round(sc + (max(0.0, m['low'] - 0.9) * 10 if s['kind'] not in WANT else 0.0), 3)
    y = D.highpass(shape(x, s), HP.get(s['kind'], 40))        # 다듬은 뒤의 무게로 고른다
    st = G.onset(y)
    body = y[st:st + int(RATE * max(0.2, s['length']))]
    w = weight_metrics(body)
    if s['kind'] in WANT:
        lo, hi = WANT[s['kind']]
        sc += max(0.0, lo - w['weight']) * 8 + max(0.0, w['high'] - hi) * 8
        if s['kind'] == 'heavy' and s['start'] == 'onset':
            sc += max(0.0, 0.6 - w['attack']) * 2
    else:
        sc += max(0.0, m['low'] - 0.9) * 10
    m.update(w)
    m['score'] = round(sc, 3)
    return m


def raw_files(name, layer):
    return sorted(glob.glob(os.path.join(RAW, f'{name}__{layer}__*.wav')),
                  key=lambda q: int(re.search(r'__(\d+)\.wav$', q).group(1)))


def ranked(name, layer, s):
    rows = []
    for p in raw_files(name, layer):
        x, clipped = G.load_raw(p)
        rows.append((score(name, x, clipped, s), p, x))
    rows.sort(key=lambda r: r[0]['score'])
    return rows


def sub_boom(sec, f0, f1, tau, amp):
    """코드 합성 저음 붐: 빠르게 내려가는 사인 + 부드러운 포화 (v5 kit.sub와 같은 생각, 길이만 길게 쓸 수 있다)."""
    n = D.n_of(sec)
    t = D.tvec(n)
    f = f1 + (f0 - f1) * np.exp(-t / max(0.02, tau * 0.5))
    x = np.sin(D.phase_of(f)) * np.exp(-t / tau) * np.clip(t / 0.002, 0, 1)
    return amp * np.tanh(x * 1.6) / np.tanh(1.6)


def trim(x, s, hp):
    y = D.highpass(shape(x, s), hp)
    st = G.onset(y) if s['start'] == 'onset' else G.window(y, min(s['length'], 1.0), s['group'])
    return y[max(0, st - int(RATE * 0.0002)):]


def peak_at(x):
    """가장 큰 10ms 묶음의 시작(초): 모으기 -> 터짐 소리에서 터지는 순간."""
    h = int(RATE * 0.01)
    k = len(x) // h
    e = (x[:k * h].reshape(k, h) ** 2).sum(axis=1)
    return int(np.argmax(e)) * h / RATE


def _layer(x, s, hp, at=0.0):
    """겹 하나: 다듬고(음 높이·고역) 소리가 시작되는 곳부터, 최대값 1. at초 뒤에 놓는다."""
    y = trim(x, dict(s, start='onset'), hp)
    y = y / (np.abs(y).max() + 1e-9)
    return np.concatenate([np.zeros(int(at * RATE)), y])


def _add(x, y, gain):
    m = max(len(x), len(y))
    return np.pad(x, (0, m - len(x))) + gain * np.pad(y, (0, m - len(y)))


def build(name, s, a, b=None, pools=()):
    """겹 a(얼굴) + 겹 b(제 몸통) + 공용 층(pools: [(배열, 크기)]) + 합성 붐 + 잔향 -> 게임 길이 -> 목표 크기."""
    hp = HP.get(s['kind'], G.HIGHPASS.get(s['group'], G.HIGHPASS_DEFAULT))
    n = int(round(RATE * s['length']))
    x = trim(a, s, hp)
    x = x / (np.abs(x).max() + 1e-9)
    at = peak_at(x[:n]) if s.get('at') == 'peak' else 0.0       # 모으기 -> 터짐: 몸통·붐을 터지는 순간에
    if b is not None:
        x = _add(x, _layer(b, s, hp), s.get('b', 0.6))
    for y, g in pools:
        x = _add(x, _layer(y, s, hp, at), g)
    if s.get('sub'):
        f0, f1, tau, amp = s['sub']
        boom = sub_boom(tau * 6 + 0.05, f0, f1, tau, amp)
        x = _add(x, np.concatenate([np.zeros(int(at * RATE)), boom]), float(np.abs(x).max()))
    if s.get('verb'):
        decay, wet = s['verb']
        rng = D.make_rng('e3', name)
        ir = D.make_ir(min(3.0, decay * 4), rng, decay, tone=3500, early_gain=0.35)
        x = D.reverb(x, ir, wet=wet, extend=max(0.0, s['length'] - len(x) / RATE))
    x = np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]
    fi = max(1, int(RATE * 0.0002))
    x[:fi] *= np.linspace(0.0, 1.0, fi)
    fo = int(min(max(0.02, 0.35 * s['length']), 0.6 if s['length'] > 1.0 else 0.12) * RATE)
    x[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    y = D.master(x, s['target'], CEILING_DB)
    lead = 1.0 if s['group'] in G.QUICK else 5.0
    if M.measure(y)['lead_ms'] > lead:                       # 앞이 작게 시작하면 그 앞을 자른다 (테스트의 앞 무음 규칙)
        q = np.abs(y)
        j = int(np.argmax(q > q.max() * 0.03))
        x = np.concatenate([x[max(0, j - 5):], np.zeros(j)])[:n]
        x[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
        y = D.master(x, s['target'], CEILING_DB)
    return y


_pool_cache = {}


def pool_takes(pool):
    """공용 층의 원본들 [(경로, 배열)] (앞 무음·여러 번 남이 적은 순)."""
    if pool not in _pool_cache:
        rows = []
        for p in raw_files(pool, 'a'):
            x, clipped = G.load_raw(p)
            m = G.analyse(pool, x, clipped, 0.5, 'impact')
            rows.append((m['score'], p, x))
        rows.sort(key=lambda r: r[0])
        _pool_cache[pool] = [(p, x) for _, p, x in rows]
    return _pool_cache[pool]


def pools_for(name, s, v):
    """변주 v에 쓸 공용 층 [(경로, 배열, 크기)]: 이름·변주마다 다른 원본을 돌려 쓴다(정해진 순서, 다시 돌려도 같다)."""
    import zlib
    out = []
    for pool, g in s.get('pool', []):
        takes = pool_takes(pool)
        if takes:
            p, x = takes[(zlib.crc32(name.encode()) + v) % len(takes)]
            out.append((p, x, g))
    return out


def penalty(w, kind, want=None):
    """다 겹친 결과의 무게 벌점 (합격 소리의 값을 기준으로, WANT. 이름마다 want로 바꿀 수 있다)."""
    if kind not in WANT:
        return 0.0
    lo, hi = want or WANT[kind]
    # 120Hz 아래가 85%를 넘으면 작은 스피커에서 얼굴(앞소리·쇠 울림)이 묻힌다 (합격한 impact_pipe가 0.67)
    # 1kHz 위(중고역)가 8%도 안 되면 얼굴이 없다 (합격한 impact_pipe 0.17, impact_gauntlet 0.53)
    return (max(0.0, lo - w['weight']) * 8 + max(0.0, w['high'] - hi) * 8 + max(0.0, w['sub'] - 0.85) * 6
            + max(0.0, 0.08 - (1 - w['weight'])) * 15)


def choose(name, s):
    """[(겹 a 경로, 겹 b 경로|None, 결과, 수치)] 변주 수만큼, 서로 다른 것. 얼굴(겹 a) 후보마다 다 겹쳐 구운 뒤의
    무게로 점수를 다시 매긴다(얼굴의 E2 점수 + 결과의 무게 벌점)."""
    k = s['variants']
    ra = ranked(name, 'a', s)
    rb = ranked(name, 'b', s)
    cands = []
    for i, (m, p, x) in enumerate(ra):
        bb = rb[i % len(rb)] if rb else None
        pl = pools_for(name, s, i)
        y = build(name, s, x, bb[2] if bb else None, [(q[1], q[2]) for q in pl])
        w = weight_metrics(y)
        total = m['base'] + penalty(w, s['kind'], s.get('want'))
        cands.append((total, p, bb[1] if bb else None, y, dict(m, final=w, total=round(total, 3),
                                                              pools=[rel(q[0]) for q in pl])))
    cands.sort(key=lambda c: c[0])
    picked = []
    for lim in (G.MIN_DIFF, 0.16):
        for total, p, pb, y, m in cands:
            if any(q[0] == p for q in picked):
                continue
            if all(M.spectrum_distance(y, q[2]) > lim for q in picked):
                picked.append((p, pb, y, m))
            if len(picked) == k:
                return picked, cands
    return picked, cands


def rel(p):
    return os.path.relpath(p, ROOT).replace('\\', '/') if p else None


def backup():
    """E2판(다시 만들 이름의 파일)을 assets/sfx_v6_e2/로 한 번 복사한다. 이미 있으면 그대로."""
    if os.path.isdir(E2_KEEP) and os.listdir(E2_KEEP):
        return 0
    os.makedirs(E2_KEEP, exist_ok=True)
    with open(os.path.join(OUT, 'MANIFEST.json'), encoding='utf-8') as f:
        doc = json.load(f)
    sounds = {n: s for n, s in doc['sounds'].items() if n not in KEEP}
    count = 0
    for s in sounds.values():
        for f in s['files']:
            shutil.copy2(os.path.join(OUT, f + '.wav'), os.path.join(E2_KEEP, f + '.wav'))
            count += 1
    about = ('E2판 v6(2026-11-30 E2, tools/make_sfx_v6.py) 가운데 E3에서 다시 만든 이름의 파일을 그대로 남긴 것. '
             '효과음 듣기의 V로 E3판과 비교한다(config.SFX_CHAIN["v6e2"]). 지킨 이름은 assets/sfx_v6와 같아 여기 없다.')
    with open(os.path.join(E2_KEEP, 'MANIFEST.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(about=about, sounds=sounds), f, ensure_ascii=False, indent=1)
        f.write('\n')
    return count


def bake(only=None, report=False):
    with open(os.path.join(OUT, 'MANIFEST.json'), encoding='utf-8') as f:
        doc = json.load(f)
    sounds = doc['sounds']
    done, missing = [], []
    chosen = {}
    names = [n for n in remade_names() if n not in LADDER]
    names.sort(key=priority)
    for name in names:
        if only and name not in only and not any(LADDER.get(o, (None,))[0] == name for o in only):
            continue
        s = spec_of(name)
        picked, ra = choose(name, s)
        if report:
            print(name, s['kind'], s['length'], s['target'])
            for total, p, pb, _, m in ra:
                print('   ', os.path.basename(p), 'total', m['total'], 'base', m['base'], 'face', {k: m[k] for k in ('weight', 'high')},
                      'final', m['final'], m['pools'])
            continue
        if len(picked) < s['variants']:
            missing.append(name)
            continue
        files = G.file_names(name, len(picked))
        if name == 'step':
            files = ['step'] + [f'step_v{i}' for i in range(2, 7)]
        for f, (pa, pb, y, m) in zip(files, picked):
            G.write_wav(os.path.join(OUT, f + '.wav'), y)
        old = sounds.get(name, {})
        for f in old.get('files', []):                          # 변주 수가 줄었으면 남는 파일을 지운다
            if f not in files and os.path.exists(os.path.join(OUT, f + '.wav')):
                os.remove(os.path.join(OUT, f + '.wav'))
        chosen[name] = picked[0]
        sounds[name] = dict(group=s['group'], target=s['target'], length=s['length'], variants=len(picked), files=files,
                            origin='elevenlabs_e3', kind=s['kind'],
                            sources=[x for q in picked for x in [rel(q[0]), rel(q[1])] + q[3]['pools'] if x],
                            layers=dict(b=s.get('b') if picked[0][1] else None, pool=s.get('pool'), sub=s.get('sub'),
                                        verb=s.get('verb'), pitch=s.get('pitch'), shelf=s.get('shelf')),
                            picked=[q[3] for q in picked], metrics=[weight_metrics(q[2]) for q in picked],
                            situation=s['situation'])
        done.append(name)
    for name, (base, semis) in LADDER.items():
        if report or (only and name not in only and base not in only):
            continue
        if base not in chosen:
            if base in done or (only and base not in only):
                pass
            missing.append(name) if base not in chosen and (not only or name in only) else None
            continue
        s = spec_of(name)
        pa, pb, _, m = chosen[base]
        bs = spec_of(base)
        x, _ = G.load_raw(pa)
        x = G.pitch(trim(x, dict(bs, start='onset'), 40), semis)
        y = build(name, dict(s, start='onset', sub=None, verb=None), x)
        G.write_wav(os.path.join(OUT, name + '.wav'), y)
        sounds[name] = dict(group=s['group'], target=s['target'], length=s['length'], variants=1, files=[name],
                            origin='elevenlabs_e3_derived', kind=s['kind'], sources=[rel(pa)], derived_from=base,
                            semitones=semis, metrics=[weight_metrics(y)], situation=s['situation'])
        done.append(name)
    if report:
        return done, missing
    doc['about'] = ('효과음 v6: ElevenLabs Sound Effects(elevenlabs.io)로 만든 원본을 다듬은 묶음. E2(2026-11-30, tools/make_sfx_v6.py) 위에 '
                    'E3(같은 날, tools/make_sfx_e3.py)가 합격 소리(쌍권총·철파이프/건틀릿 평타와 그 사건에 겹치는 공통 소리)만 남기고 '
                    '나머지를 다시 만들었다. origin elevenlabs_user/api/mixed/derived = E2 그대로(지킨 것), elevenlabs_e3 = E3 원본을 '
                    '겹쳐 구움(tools/elevenlabs_gen.py --e3), elevenlabs_e3_derived = E3 원본의 음 높이를 바꿈. E2판은 assets/sfx_v6_e2.')
    doc['e3_keep'] = sorted(KEEP)
    with open(os.path.join(OUT, 'MANIFEST.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    return done, missing


def weak(prio=None, limit=0.5):
    """고른 변주 가운데 점수가 limit을 넘는(무게가 모자라거나 앞 무음·여러 번 나는 등) 이름: 다시 만들 후보."""
    out = []
    for name in sorted((n for n in remade_names() if n not in LADDER), key=priority):
        if prio and priority(name)[0] not in prio:
            continue
        s = spec_of(name)
        if not raw_files(name, 'a'):
            continue
        picked, ra = choose(name, s)
        worst = max([q[3]['total'] for q in picked] or [9.0])
        if len(picked) < s['variants'] or worst > limit:
            out.append((name, round(worst, 2), len(picked), s['variants']))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weak', type=int, nargs='*', help='우선순위별로 무게가 모자란 이름만 찍는다')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--backup', action='store_true')
    a = ap.parse_args()
    if a.check:
        print('다시 만들 이름(사다리 빼고)', *check(), '= 다시 만들 수 / 지킬 수')
        return
    if a.weak is not None:
        for row in weak(set(a.weak) or None):
            print(*row)
        return
    if a.backup:
        print('E2판 남김 파일', backup())
        return
    done, missing = bake(set(a.only) if a.only else None, a.report)
    print('구움', len(done), '원본이 모자람', missing)


if __name__ == '__main__':
    main()
