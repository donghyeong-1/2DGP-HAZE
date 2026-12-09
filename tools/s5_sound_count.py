"""S5 N-00 효과음 봇 대결 집계 (2026-12-10). 창·소리 없이 N-00과 한 판을 끝까지 싸우고, 소리가 몇 번 났는지와 몇 겹 겹쳤는지 센다.

- 주인공은 테스트 모드(무적)라 판이 1~3페이즈(동료 지휘, 오버로드 폭발, 무릎, 쓰러짐)까지 다 간다. 봇은 balance_sim.bot_step.
- 소리는 실제 assets.play_sound 길을 그대로 지난다(소리 수 제한 config.SFX_LIMIT 포함). 시계(assets.sfx_clock)만 게임 시간으로 바꾸고,
  wav를 틀지 않고 (시각, 파일 이름)을 적는다. 겹침은 파일 길이로 센다.
- 마지막에 진짜 SDL_mixer(소리 장치 dummy)로 origin_* 파일을 모두 읽어 본다 (못 읽은 소리 0이어야 한다).

  python tools/s5_sound_count.py [--seed 0] [--out shots/review/S5_fight.json]
"""
import argparse
import json
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)

import ai_probe as AP  # noqa: E402
import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import options  # noqa: E402
import sfx_metrics as M  # noqa: E402
from player import Player  # noqa: E402
from room import Room  # noqa: E402

V6 = os.path.join(ROOT, 'assets', 'sfx_v6')


def base(f):
    return re.sub(r'_v\d$', '', f)


def assist_step(b, t, frames, assists):
    """봇이 막혀 판이 멈추지 않게 돕는다(0.5초마다, 주인공 게이지도 25~85%로 붙잡는다). 동료 지휘가 12초 넘게 이어지면 가장 가까운 동료를, 보스 상태가 25초 넘게
    그대로면 보스를 보통 피해 길(take_damage)로 때린다. 쓰러짐·부활·흡수 소리는 게임 코드가 평소처럼 낸다."""
    since = t - frames[-1][0]
    if b.state == 'COMMAND' and since > 12.0:
        allies = [e for e in game_world.world[game_world.LAYER_ENEMY] if e is not b and getattr(e, 'alive', False)
                  and getattr(e, 'hp', 0) > 0]
        if allies:
            e = min(allies, key=lambda e: abs(e.x - b.player.x))
            e.take_damage(30, b.player.x)
            assists['ally'] = assists.get('ally', 0) + 1
            return
    if since > 25.0 and b.state in ('CHASE', 'COMMAND'):
        b.take_damage(150, b.player.x)
        assists['boss'] = assists.get('boss', 0) + 1


def fight(seed=0, weapon='pipe', bot='dodge', limit=300.0, assist=True):
    import assets
    import balance_sim
    import gauge_orbs
    config.SFX_SET = 'v6'
    options.test_mode = True
    random.seed(seed)
    game_world.clear()
    effects.reset()
    info = AP.RoomInfo('boss_arena')
    room = Room.load('boss_arena')
    room.locked = True
    px, py = info.world(info.entry)
    p = Player(px, py, room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    gauge_orbs.attach(p)
    for _ in range(20):
        game_world.update(AP.DT)
    if weapon != 'pipe':
        p.give_weapon(weapon)
    p.attack_held = False

    clock = [0.0]
    plays, skips, frames, assists = [], {}, [], {}
    real_sound, real_limited, real_clock, real_enabled = assets.sound, assets.limited, assets.sfx_clock, config.SOUND_ENABLED

    class Rec:
        def __init__(self, f):
            self.f = f

        def set_volume(self, v):
            pass

        def play(self):
            plays.append((round(clock[0], 4), self.f))

    def lim(name):
        r = real_limited(name)
        if r:
            skips[name] = skips.get(name, 0) + 1
        return r
    try:
        config.SOUND_ENABLED = True
        assets.sfx_clock = lambda: clock[0]
        assets._recent.clear()
        assets.sound = lambda name, sfx_set=None: Rec(name)
        assets.limited = lim
        b = AP._make_origin(room, p, 1)
        b.rng = random.Random(seed)
        if b not in game_world.world[game_world.LAYER_ENEMY]:
            game_world.add_object(b, game_world.LAYER_ENEMY)
        state, t, result, last = {}, 0.0, 'timeout', None
        phase_t = {}
        while t < limit:
            balance_sim.bot_step(p, bot, weapon, state)
            game_world.update(AP.DT)
            p.gauge.tick(AP.DT, False)
            g = p.gauge
            if not 25.0 <= g.value <= 85.0:                           # 무적이어도 게이지 0%·100%면 쓰러진다: 판이 끝까지 가게 가운데로
                g.value = 50.0
                g.zone = g._zone_of(g.value)
            t += AP.DT
            clock[0] = t
            key = (b.state, getattr(b, 'pattern', None) if b.state == 'ATTACK' else None, b.phase)
            if key != last:
                frames.append((round(t, 4), *key))
                last = key
            if assist and int(t / 0.5) != int((t - AP.DT) / 0.5):
                assist_step(b, t, frames, assists)
            phase_t.setdefault(b.phase, round(t, 1))
            if not b.alive and not any(o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'Shatter'):
                result = 'win'
                for _ in range(int(2.0 / AP.DT)):                     # 쓰러진 뒤 부서지는 소리까지 본다
                    game_world.update(AP.DT)
                    t += AP.DT
                    clock[0] = t
                break
    finally:
        assets.sound, assets.limited, assets.sfx_clock, config.SOUND_ENABLED = real_sound, real_limited, real_clock, real_enabled
        assets._recent.clear()
    return dict(seed=seed, weapon=weapon, bot=bot, result=result, time=round(t, 1), phase_t=phase_t,
                plays=plays, skips=skips, frames=frames, assists=assists)


def length_of(f):
    p = os.path.join(V6, f + '.wav')
    if not os.path.exists(p):
        import assets
        p = assets.sfx_path(f, 'v6')
    return len(M.read_wav(p)[0]) / M.RATE if p else 0.0


def overlap(plays, keep=lambda f: True):
    """가장 많이 겹친 수와 그 시각 (파일 길이만큼 울린다고 본다)."""
    ev = []
    for t, f in plays:
        if keep(f):
            ev += [(t, 1), (t + length_of(f), -1)]
    ev.sort(key=lambda e: (e[0], e[1]))
    n = best = 0
    at = None
    for t, d in ev:
        n += d
        if n > best:
            best, at = n, t
    return best, at


def summary(r):
    counts = {}
    for _t, f in r['plays']:
        counts[base(f)] = counts.get(base(f), 0) + 1
    origin = {k: v for k, v in counts.items() if k.startswith('origin_')}
    same = {}
    for n in origin:
        same[n] = overlap(r['plays'], lambda f, n=n: base(f) == n)[0]
    return dict(counts=counts, origin=origin, same_name_overlap=same,
                origin_overlap=overlap(r['plays'], lambda f: f.startswith('origin_')),
                all_overlap=overlap(r['plays']))


def mixer_check():
    """진짜 SDL_mixer로 origin_* 파일을 모두 읽는다. (읽은 수, 못 읽은 이름들)."""
    import sfx_kit
    sfx_kit._open_mixer()
    import sdl2.sdlmixer as mix
    ok, bad = 0, []
    for f in sorted(os.listdir(V6)):
        if f.startswith('origin_') and f.endswith('.wav'):
            c = mix.Mix_LoadWAV(os.path.join(V6, f).encode('utf-8'))
            if c:
                ok += 1
                mix.Mix_FreeChunk(c)
            else:
                bad.append(f)
    return ok, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, nargs='*', default=[0, 1, 2])
    ap.add_argument('--weapon', default='pipe')
    ap.add_argument('--out', default=os.path.join(ROOT, 'shots', 'review', 'S5_fight.json'))
    a = ap.parse_args()
    runs = []
    for s in a.seed:
        r = fight(s, a.weapon)
        r['summary'] = summary(r)
        runs.append(r)
        sm = r['summary']
        print(f"시드 {s}: {r['result']} {r['time']}초, 페이즈 시작 {r['phase_t']}, N-00 소리 {sum(sm['origin'].values())}번 "
              f"({len(sm['origin'])}종), N-00끼리 최대 {sm['origin_overlap'][0]}겹, 전체 최대 {sm['all_overlap'][0]}겹, "
              f"제한으로 거른 것 {sum(r['skips'].values())}번, 도구가 대신 때린 것 {r['assists']}", flush=True)
    ok, bad = mixer_check()
    print(f'SDL_mixer로 읽은 origin_* 파일 {ok}개, 못 읽은 것 {len(bad)}개 {bad}')
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump(dict(runs=runs, mixer=dict(ok=ok, bad=bad)), fh, ensure_ascii=False)
    print('->', a.out)


if __name__ == '__main__':
    main()
