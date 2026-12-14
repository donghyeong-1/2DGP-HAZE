"""Z2 비교표: 새 소리 / 예전 합성판 / 기준(합격) 소리의 수치. python tools/z2/compare.py <새 폴더> [이름...]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import sfx_metrics as M, make_sfx_e4 as E4
ROOT = os.path.dirname(os.path.dirname(HERE))
V6 = os.path.join(ROOT, 'assets', 'sfx_v6')
OLD = os.path.join(ROOT, 'assets', 'sfx_v6_s5')

def row(tag, path):
    if not os.path.exists(path):
        return f'{tag:4} (없음)'
    x, _ = M.read_wav(path)
    m = E4.metrics(x); q = M.measure(x)
    return (f"{tag:4} len{m['length']:5.2f} pk{q['peak_db']:6.1f} loud{m['loud']:6.1f} fr{m['front']:6.1f} lead{q['lead_ms']:4.1f} "
            f"sub{m['sub']:.2f} lm{m['lowmid']:.2f} mid{m['mid']:.2f} hi{m['high']:.2f} cen{q['centroid']:5.0f}")

new = sys.argv[1]
names = sys.argv[2:] or sorted({f[:-4] for f in os.listdir(new) if f.endswith('.wav')})
for n in names:
    print(n)
    print('  ' + row('new', os.path.join(new, n + '.wav')))
    old = os.path.join(OLD, n + '.wav') if os.path.exists(os.path.join(OLD, n + '.wav')) else os.path.join(V6, n + '.wav')
    if os.path.abspath(old) != os.path.abspath(os.path.join(new, n + '.wav')):
        print('  ' + row('old', old))
