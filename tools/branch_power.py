"""무기 x 갈래 세기 표 (W3 2026-12-11). balance_sim의 1:1·보스 시나리오 전부를 봇 stand·dodge로 돌려
처치 시간의 기하평균을 낸다. 증강 없는 철파이프 = 1, 갈래 칸은 같은 무기 증강 없음 대비 (작을수록 빨리 잡는다 = 세다).
W2 보고의 표와 같은 방법이다 (docs/opus/TASKS.md W2 '숫자').

사용:
  python tools/branch_power.py                       # 다섯 무기 x 갈래 전부 (시드 8, 몇 분)
  python tools/branch_power.py --weapon blades       # 한 무기만
  python tools/branch_power.py --dash-mix 0.5        # 봇이 대시 공격을 섞어 쓴다 (맴도는 검 같은 대시 갈래를 잴 때)
  python tools/branch_power.py --json out.json
이긴 판이 없는 칸(시간 초과·사망)은 그 시나리오의 제한 시간을 처치 시간으로 센다.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault('PYTHONUTF8', '1')

import balance_sim as bs  # noqa: E402
import mutations as mu  # noqa: E402

WEAPONS = ('pipe', 'pistol', 'gauntlet', 'chain', 'blades')


def families_of(weapon):
    return [f for f, d in mu.FAMILIES.items() if d.get('weapon') == weapon]


def measure(weapon, muts, seeds, bots=('stand', 'dodge'), scenarios=None):
    """(처치 시간 기하평균, 잃은 HP 평균, 사망률)."""
    bs.GIVE_MUTS[:] = bs.muts_of(muts)
    logs, lost, dead, n = [], 0.0, 0, 0
    for sc in scenarios or list(bs.SCENARIOS):
        limit = bs.SCENARIOS[sc][1]
        for b in bots:
            runs = [bs.run_one(sc, weapon, b, seed) for seed in range(seeds)]
            s = bs.summarize(runs)
            logs.append(math.log(s['ttk'] if s['ttk'] else limit))
            lost += s['hp_lost']
            dead += s['dead']
            n += 1
    bs.GIVE_MUTS[:] = []
    return math.exp(sum(logs) / len(logs)), lost / n, dead / n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--weapon', nargs='*', default=list(WEAPONS))
    ap.add_argument('--seeds', type=int, default=8)
    ap.add_argument('--family', nargs='*', help='이 갈래만 (없으면 그 무기의 갈래 전부)')
    ap.add_argument('--muts', nargs='*', default=[], help='모든 칸에 더 얹을 증강 (예: 흡혈 갈래)')
    ap.add_argument('--dash-mix', type=float, default=0.0, help='봇이 대시 공격을 쓰는 비율 (0~1)')
    ap.add_argument('--no-base', action='store_true', help='철파이프 기준 칸을 다시 재지 않는다 (1로 둔다)')
    ap.add_argument('--json')
    a = ap.parse_args()
    bs.DASH_MIX = a.dash_mix
    out = {}
    ref = None if a.no_base else measure('pipe', a.muts, a.seeds)[0]
    print(f'시드 {a.seeds}, 대시 공격 비율 {a.dash_mix}, 얹은 증강 {a.muts or "-"}')
    print(f"{'무기':<10}{'갈래':<18}{'절대(철파이프=1)':>16}{'같은 무기 대비':>14}{'잃은 HP':>9}{'사망':>6}")
    for w in a.weapon:
        t0, l0, d0 = measure(w, a.muts, a.seeds)
        rel0 = t0 / ref if ref else 1.0
        print(f"{w:<10}{'(증강 없음)':<18}{rel0:>16.3f}{1.0:>14.3f}{l0:>9.1f}{d0:>6.0%}", flush=True)
        out[w] = {'none': {'abs': round(rel0, 3), 'hp_lost': round(l0, 1), 'dead': round(d0, 3)}}
        for fam in a.family or families_of(w):
            if mu.FAMILIES[fam].get('weapon') != w:
                continue
            t, l, d = measure(w, a.muts + [fam], a.seeds)
            out[w][fam] = {'abs': round(t / ref if ref else t / t0, 3), 'rel': round(t / t0, 3), 'hp_lost': round(l, 1), 'dead': round(d, 3)}
            print(f"{'':<10}{mu.FAMILIES[fam]['name'] + ' (' + fam + ')':<18}{out[w][fam]['abs']:>16.3f}{t / t0:>14.3f}{l:>9.1f}{d:>6.0%}",
                  flush=True)
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
