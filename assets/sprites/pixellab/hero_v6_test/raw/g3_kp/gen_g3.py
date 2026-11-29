"""G3 무기별 동작 뼈대 (2026-11-29): 철파이프 동작 그림의 추정 뼈대에서 '무기를 든 팔'만 바꿔, 동작은 같고 무기만 다른 그림을 만든다.

- 건틀릿·사슬: 앞팔(RIGHT ELBOW/ARM)을 그 무기 기준 그림(base_*)의 어깨 기준 위치로 고정한다 (run96에서 파이프를 낮게 잡은 방법).
  달리기는 팔이 조금 흔들리게 x를 ±0.015 움직인다.
- 쌍권총: 두 팔을 앞으로 겨눈다 (v3_kp/gen_pistol.aim 0도). 피격·죽음은 파이프 그림의 팔 그대로.
- z_index는 기준 그림처럼 오른쪽(앞) 0, 왼쪽(뒤) -4로 맞춘다 (점프 2·4번 추정은 앞뒤가 뒤집혀 있었다).
결과: g3_<무기>_<동작>.json = {"first": 기준 그림 뼈대, "frames": [...]}. 실행: python gen_g3.py
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.join(os.path.dirname(HERE), 'v3_kp')
sys.path.insert(0, V3)
sys.path.insert(0, HERE)
from gen_chain import BASE as CHAIN_BASE  # noqa: E402
from gen_pistol import aim  # noqa: E402
from pipe_src_raw import skeleton  # noqa: E402

PISTOL = json.load(open(os.path.join(V3, 'pistol_src.json')))
GAUNTLET = json.load(open(os.path.join(V3, 'gauntlet_src.json')))
FIRST = {'pistol': PISTOL['base'], 'gauntlet': GAUNTLET['base'], 'chain': CHAIN_BASE}
Z = {'NOSE': -2, 'NECK': -2, 'RIGHT SHOULDER': 0, 'RIGHT ELBOW': 0, 'RIGHT ARM': 0, 'LEFT SHOULDER': -4, 'LEFT ELBOW': -4,
     'LEFT ARM': -4, 'RIGHT HIP': -1, 'RIGHT KNEE': -1, 'RIGHT LEG': -1, 'LEFT HIP': -3, 'LEFT KNEE': -3, 'LEFT LEG': -3,
     'RIGHT EYE': -1, 'LEFT EYE': -3, 'RIGHT EAR': 0, 'LEFT EAR': -4}
MOTIONS = {'run': None,                                             # pistol_src.json의 run (run96 8장)
           'jump': ['jump96/0', 'jump96/2', 'jump96/4', 'jump96/5'],  # 도약·상승·정점·낙하 (게임은 2·3·4번)
           'dash': ['dash96/2', 'dash96/3', 'dash96/3'],             # 게임은 1·2번 (skeleton v3는 3장부터)
           'hurt_death': ['hurt96/0', 'hurt96/1', 'death96/2', 'death96/4', 'death96/7']}


def arm_offset(base):
    k = {p['label']: p for p in base}
    s = k['RIGHT SHOULDER']
    return [(k[j]['x'] - s['x'], k[j]['y'] - s['y']) for j in ('RIGHT ELBOW', 'RIGHT ARM')]


def hold(points, base, sway=0.0):
    """앞팔을 기준 그림과 같은 어깨 기준 위치로."""
    k = {p['label']: dict(p) for p in points}
    sx, sy = k['RIGHT SHOULDER']['x'], k['RIGHT SHOULDER']['y']
    for j, (dx, dy) in zip(('RIGHT ELBOW', 'RIGHT ARM'), arm_offset(base)):
        k[j].update(x=round(sx + dx + sway * (0.5 if j == 'RIGHT ELBOW' else 1.0), 4), y=round(sy + dy, 4))
    return [k[p['label']] for p in points]


def fix_z(points):
    return [dict(p, z_index=Z[p['label']]) for p in points]


def frames_of(motion):
    if motion == 'run':
        return PISTOL['run']
    return [fix_z(skeleton(key)) for key in MOTIONS[motion]]


def main():
    for wid in ('pistol', 'gauntlet', 'chain'):
        for motion in MOTIONS:
            src = frames_of(motion)
            if wid == 'pistol':
                if motion == 'run':
                    continue                                 # 쌍권총 달리기는 G1의 v3_pistol_run (달리며 겨누기) 그대로
                frames = src if motion == 'hurt_death' else [aim(f, 0) for f in src]
            elif motion == 'hurt_death':
                frames = src                                 # 피격·죽음은 파이프 그림의 팔 그대로 (무기는 손에 그대로 그려진다)
            else:
                n = len(src)
                frames = [hold(f, FIRST[wid], 0.015 * math.sin(2 * math.pi * i / n) if motion == 'run' else 0.0)
                          for i, f in enumerate(src)]
            out = {'first': FIRST[wid], 'frames': frames}
            with open(os.path.join(HERE, f'g3_{wid}_{motion}.json'), 'w') as fp:
                json.dump(out, fp, separators=(',', ':'))
            print(wid, motion, len(frames))


if __name__ == '__main__':
    main()
