"""N1 (2026-12-11) N-00 싸움을 봇으로 여러 판 돌려 '받은 피해 합·싸움 길이·승률'을 잰다 (새 기술 검기 날리기 전후 비교).

tools/ai_probe.py의 boss_fight(balance_sim 봇이 보스방에서 실제로 싸운다)를 그대로 쓰고, 주인공이 받은 피해를 기술마다 더한다.
창 없이, 사용자 설정·저장 파일을 건드리지 않는다(options.test_mode).

  python tools/n1_fight.py --seeds 4 --save shots/n1/fight_before.json            처음부터 끝까지 (봇이 게이지로 일찍 죽는다)
  python tools/n1_fight.py --phase 2 --seeds 6 --save shots/n1/p2_before.json       2·3페이즈만: 체력·게이지를 붙잡아 두고
                                                                                    N-00 공격으로 받는 피해만 잰다 (분당 받은 피해, 처치 시간)
  python tools/n1_fight.py ... --compare <저장한 파일>
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

WEAPONS = ('pipe', 'pistol', 'gauntlet', 'chain')
BOTS = ('dodge',)


def run(seeds, weapons=WEAPONS, bots=BOTS):
    import ai_probe
    import player as player_module
    ai_probe.install()
    taken = {}
    orig = player_module.Player.take_hit

    def take_hit(self, damage=0, *a, **k):
        src = k.get('source')
        tag = getattr(src, 'pattern', None) or getattr(src, 'kind', None) or type(src).__name__
        before = self.hp
        out = orig(self, damage, *a, **k)
        taken[tag] = taken.get(tag, 0) + max(0, before - self.hp)
        return out
    player_module.Player.take_hit = take_hit
    rows = []
    try:
        for w in weapons:
            for bot in bots:
                for s in range(seeds):
                    taken.clear()
                    t0 = time.time()
                    r = ai_probe.boss_fight('origin', w, bot, s)
                    r['taken'] = dict(taken)
                    r['taken_total'] = sum(taken.values())
                    rows.append(r)
                    print(f'{w:<9}{bot:<6} 시드 {s}: {r["result"]:<7} {r["time"]:6.1f}초  받은 피해 {r["taken_total"]:4d}  '
                          f'페이즈 {r["phase_t"]}  ({time.time() - t0:.0f}초 걸림)', flush=True)
    finally:
        player_module.Player.take_hit = orig
    return rows


def run_phase(phase, seeds, weapons=WEAPONS, bot='dodge', limit=120.0, gauge=60.0):
    """phase(2·3)에서 시작하는 N-00 싸움. 주인공 체력은 줄지 않게 붙잡고(받은 피해는 더한다), 게이지도 gauge로 붙잡는다
    (봇이 게이지 관리를 못 해 죽는 것과 떼어 N-00 공격만 본다). 처치하거나 limit초까지."""
    import random

    import ai_probe
    import balance_sim
    import effects
    import game_world
    import gauge_orbs
    import options
    import player as player_module
    from player import Player
    from room import Room
    ai_probe.install()
    taken = {}
    orig = player_module.Player.take_hit

    def take_hit(self, damage=0, *a, **k):
        src = k.get('source')
        tag = getattr(src, 'pattern', None) or getattr(src, 'kind', None) or type(src).__name__
        before = self.hp
        out = orig(self, damage, *a, **k)
        taken[tag] = taken.get(tag, 0) + max(0, before - self.hp)
        return out
    player_module.Player.take_hit = take_hit
    import origin
    used = {}
    orig_start = origin.Origin.start_pattern

    def start_pattern(self, name):
        used[name] = used.get(name, 0) + 1
        return orig_start(self, name)
    origin.Origin.start_pattern = start_pattern
    rows = []
    try:
        for w in weapons:
            for s in range(seeds):
                taken.clear()
                used.clear()
                options.test_mode = False
                random.seed(s)
                game_world.clear()
                effects.reset()
                info = ai_probe.RoomInfo('boss_arena')
                room = Room.load('boss_arena')
                room.locked = True
                p = Player(*info.world(info.entry), room)
                game_world.add_object(p, game_world.LAYER_PLAYER)
                gauge_orbs.attach(p)
                for _ in range(20):
                    game_world.update(ai_probe.DT)
                if w != 'pipe':
                    p.give_weapon(w)
                b = ai_probe._make_origin(room, p, 3 if phase >= 3 else 1)
                if phase == 2:
                    b.phase, b.command_done = 2, True
                    b.hp = b.max_hp * (config_hp_split()[0] - 0.01)
                elif phase >= 3:
                    b.hp = b.max_hp * (config_hp_split()[1] - 0.01)
                b.rng = random.Random(s)
                if b not in game_world.world[game_world.LAYER_ENEMY]:
                    game_world.add_object(b, game_world.LAYER_ENEMY)
                hp0 = b.hp
                state, t = {}, 0.0
                while t < limit:
                    balance_sim.bot_step(p, bot, w, state)
                    game_world.update(ai_probe.DT)
                    p.hp = p.max_hp
                    p.gauge.value = gauge
                    t += ai_probe.DT
                    if not b.alive or (phase == 2 and b.phase >= 3):
                        break
                options.test_mode = True
                r = dict(weapon=w, seed=s, time=round(t, 1), taken=dict(taken), taken_total=sum(taken.values()),
                         dealt=round(hp0 - max(0.0, b.hp)), result='win' if (not b.alive or b.phase > phase) else 'timeout',
                         uses=dict(used))
                rows.append(r)
                print(f'P{phase} {w:<9} 시드 {s}: {r["result"]:<7} {r["time"]:6.1f}초  받은 피해 {r["taken_total"]:4d}  '
                      f'준 피해 {r["dealt"]}', flush=True)
    finally:
        player_module.Player.take_hit = orig
        origin.Origin.start_pattern = orig_start
    return rows


def config_hp_split():
    import config
    return config.ORIGIN['phases']


def summary(rows):
    n = len(rows)
    wins = [r for r in rows if r['result'] == 'win']
    out = dict(n=n, win=round(len(wins) / max(1, n), 2),
               time_mean=round(sum(r['time'] for r in rows) / max(1, n), 1),
               win_time=round(sum(r['time'] for r in wins) / len(wins), 1) if wins else None,
               taken_mean=round(sum(r['taken_total'] for r in rows) / max(1, n), 1),
               taken_per_min=round(sum(r['taken_total'] for r in rows) / max(1e-6, sum(r['time'] for r in rows)) * 60, 1))
    by = {}
    for r in rows:
        for k, v in r['taken'].items():
            by[k] = by.get(k, 0) + v
    out['taken_by'] = {k: round(v / max(1, n), 1) for k, v in sorted(by.items(), key=lambda kv: -kv[1])}
    uses = {}
    for r in rows:
        for k, v in r.get('uses', {}).items():
            uses[k] = uses.get(k, 0) + v
    if uses:
        out['uses'] = dict(sorted(uses.items(), key=lambda kv: -kv[1]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seeds', type=int, default=3)
    ap.add_argument('--weapons', nargs='*', default=list(WEAPONS))
    ap.add_argument('--phase', type=int, help='2 또는 3: 그 페이즈만 (체력·게이지를 붙잡는다)')
    ap.add_argument('--limit', type=float, default=120.0)
    ap.add_argument('--save')
    ap.add_argument('--compare')
    a = ap.parse_args()
    rows = run_phase(a.phase, a.seeds, a.weapons, limit=a.limit) if a.phase else run(a.seeds, a.weapons)
    s = summary(rows)
    print(json.dumps(s, ensure_ascii=False, indent=1))
    if a.save:
        os.makedirs(os.path.dirname(os.path.abspath(a.save)), exist_ok=True)
        json.dump(dict(summary=s, runs=rows), open(a.save, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if a.compare:
        base = json.load(open(a.compare, encoding='utf-8'))['summary']
        for k in ('win', 'time_mean', 'win_time', 'taken_mean', 'taken_per_min'):
            print(f'{k:<14} 전 {base[k]}  ->  후 {s[k]}')


if __name__ == '__main__':
    main()
