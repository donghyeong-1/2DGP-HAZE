"""G4 (2026-11-29): 쌍권총 피격 그림에서 총이 거의 안 보이던 것을 다시 그리는 뼈대.

G3의 g3_pistol_hurt_death.json은 철파이프 피격(hurt96 0·1)의 팔을 그대로 써서 총을 쥔 손이 허리 옆에 묻혔다.
여기서는 같은 피격 몸(머리·몸통·다리)에 두 팔만 앞아래로 내밀어(gen_pistol.aim) 총이 몸 밖으로 나오게 한다.
결과: g4_pistol_hurt.json = {"first": 기준 그림 뼈대, "frames": [피격0 -30도, 피격1 -30도, 피격1 -50도(예비)]}.
실행: python gen_g4.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'v3_kp'))
from gen_pistol import aim  # noqa: E402

src = json.load(open(os.path.join(HERE, 'g3_pistol_hurt_death.json')))
h0, h1 = src['frames'][0], src['frames'][1]
out = {'first': src['first'], 'frames': [aim(h0, -30), aim(h1, -30), aim(h1, -50)]}
with open(os.path.join(HERE, 'g4_pistol_hurt.json'), 'w') as fp:
    json.dump(out, fp, separators=(',', ':'))
print('g4_pistol_hurt', len(out['frames']))
