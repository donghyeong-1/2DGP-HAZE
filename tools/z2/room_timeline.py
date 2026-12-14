"""Z2-fix (2026-12-15) 일반 방 싸움을 소리째 적는다: balance_sim.run_one(창 없음, 봇)을 돌리며 assets.play_sound가 낸 파일과 시각을
tools/z2_timeline.py와 같은 json(runs[].plays = [(시각, 파일)])으로 남긴다. tools/z2/mixdown.py가 그대로 섞는다.

지휘(12/15): "N-00 싸움과 일반 방 싸움의 최악 장면을 z2_timeline식으로 합쳐 재고, 0 dBFS를 넘지 않게".
소리는 게임 길 그대로(소리 수 제한·덕킹·Z2-fix 여유 맞추기 포함). 시계는 게임 시간.

  python tools/z2/room_timeline.py --out shots/review/Z2fix_rooms_timeline.json
  python tools/z2/room_timeline.py --scenario z1_big gatekeeper --weapon pipe gauntlet --seed 1 2 --out <json>
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

SCENARIOS = ('z1_big', 'z2_big', 'z3_big', 'gatekeeper', 'boss', 'ark')
WEAPONS = ('pipe', 'gauntlet', 'pistol', 'chain', 'blades')


def run(scenario, weapon, seed):
    import assets
    import balance_sim
    import config
    import options
    config.SFX_SET = 'v6'
    options.test_mode = True
    clock = [0.0]
    plays = []
    real_sound, real_clock, real_enabled, real_step = assets.sound, assets.sfx_clock, config.SOUND_ENABLED, balance_sim.bot_step
    real_play = getattr(assets, '_play_chunk', None)

    class Rec:
        def __init__(self, f):
            self.f = f

        def set_volume(self, v):
            pass

        def play(self):
            plays.append((round(clock[0], 4), self.f, 1.0))

    def step(p, bot, w, state):                    # 봇 한 걸음 = 게임 한 프레임: 게임 시각을 올린다
        clock[0] += balance_sim.DT
        return real_step(p, bot, w, state)

    def chunk(wav, gain):                          # Z2-fix 여유 맞추기 뒤 채널 크기까지 적는다
        plays.append((round(clock[0], 4), wav.f, round(gain, 4)))
        return len(plays)                          # 가짜 채널 번호
    try:
        config.SOUND_ENABLED = True
        assets.sfx_clock = lambda: clock[0]
        assets._recent.clear()
        assets._duck.clear()
        if hasattr(assets, '_live'):
            assets._live.clear()
        assets.sound = lambda name, sfx_set=None: Rec(name)
        if real_play is not None:
            assets._play_chunk = chunk
        balance_sim.bot_step = step
        random.seed(seed)
        r = balance_sim.run_one(scenario, weapon, 'dodge', seed)
    finally:
        assets.sound, assets.sfx_clock, config.SOUND_ENABLED, balance_sim.bot_step = real_sound, real_clock, real_enabled, real_step
        if real_play is not None:
            assets._play_chunk = real_play
        assets._recent.clear()
    return dict(seed=f'{scenario}/{weapon}/{seed}', scenario=scenario, weapon=weapon, result=r['result'], time=r['time'],
                phase_t={}, plays=plays)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scenario', nargs='*', default=list(SCENARIOS))
    ap.add_argument('--weapon', nargs='*', default=list(WEAPONS))
    ap.add_argument('--seed', type=int, nargs='*', default=[1])
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    runs = []
    for sc in a.scenario:
        for w in a.weapon:
            for s in a.seed:
                r = run(sc, w, s)
                print(r['seed'], r['result'], r['time'], len(r['plays']), flush=True)
                runs.append(r)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump({'about': 'Z2-fix 일반 방 싸움 소리 기록 (tools/z2/room_timeline.py)', 'runs': runs}, fh, ensure_ascii=False)


if __name__ == '__main__':
    main()
