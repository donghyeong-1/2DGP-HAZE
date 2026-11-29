"""G3: 뼈대 json을 도구 호출에 넣기 좋게 줄여 찍는다 (소수 셋째 자리). python show.py g3_chain_run.json"""
import json
import sys

d = json.load(open(sys.argv[1]))
r = lambda fr: [{'label': p['label'], 'x': round(p['x'], 3), 'y': round(p['y'], 3), 'z_index': p['z_index']} for p in fr]
print(json.dumps(r(d['first']), separators=(',', ':')))
print(json.dumps([r(f) for f in d['frames']], separators=(',', ':')))
