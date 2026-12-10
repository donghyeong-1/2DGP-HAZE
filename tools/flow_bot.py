"""W3 4.7 실제 판 흐름 봇: 실제 창(pico2d)에서 은신처 -> 구역 1 -> 2 -> 3을 봇이 돌며 증강을 직접 모은다 (2026-12-11).

지휘 지시(W3 4.7): "실제 게임 흐름으로 증강을 직접 모으는 봇 판. 카드 화면·보상·상점·방 이동을 실제로 거친다."
- 판은 play_mode.enter()로 은신처에서 시작해 출발 문을 지나 구역으로 간다 (W1 '들고 나감' 기록, 구역 넘김, 보스 등장씬까지 그대로).
- 싸움은 balance_sim의 dodge 봇과 같은 판단으로 player의 입력 값(left/right, request_attack·dash·jump)을 바꾼다.
- 카드 창(mutation_mode)은 가짜 키 입력(오른쪽 화살표 n번 + Enter)으로 고른다. 정비방·황금방 진열대와 이벤트 방은 걸어가서 F(상호작용).
- 무기 교체는 Tab 키 입력, 물약은 Q 키 입력. 등장씬·구역 카드는 Enter로 넘긴다.
- 방을 다 깨면 아직 안 간 방(갈림길에서 닫힌 길 빼고)으로, 다 갔으면 끝 방으로 걷는다. 오르기·떨어지기 길찾기는 단순해서
  6초 넘게 문에 다가가지 못하면 그 문 문턱으로 옮겨 준다('길 도움' 횟수로 센다. 문을 지나는 판정은 게임 그대로).
  가려던 문이 아닌 곳(바닥 구멍)으로 두 번 빠지면 그 문으로 1.5초에 한 번 옮긴다('잘못 빠짐', 길 도움에도 센다).
  15초 동안 적에게 피해를 못 주면 적 옆으로 옮긴다('전투 도움'). 같은 방 60초마다 상태를 notes에, 방 이동 40번을 trail에.
- 봇이 쓰러질 때(die)는 판을 끝내지 않고 '쓰러짐'으로 세고 체력을 채운다 (증강을 끝까지 모아 보려는 판이라서. 횟수는 출력에 적는다).
- 저장·설정은 임시 폴더 (사용자 저장 파일을 건드리지 않는다). 저장의 '원형의 검을 가졌음'은 임시 저장에만 켠다.

고르는 방식 (--policy)
  blades  원형의 검 카드 > 진화·합성 > 이미 가진 갈래 > 아무 카드 (저주는 피한다)
  swap    두 무기의 카드를 번갈아 (이번에 고를 무기의 카드 > 다른 무기 카드 > 공통), 무기는 --swap초마다 Tab으로 바꿔 든다

사용 (두 번째 모니터: HAZE_DISPLAY=2):
  python tools/flow_bot.py --weapons blades pipe --policy blades --seed 1
  python tools/flow_bot.py --weapons blades chain --policy swap --swap 5 --seed 4
  --frames 최대 프레임 (기본 90000 = 25분), --draw-every N (N프레임마다 그림, 기본 1), --shots <폴더> (카드 창·구역 시작을 PNG로)
"""
import argparse
import collections
import json
import os
import random
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.chdir(ROOT)

ap = argparse.ArgumentParser()
ap.add_argument('--weapons', nargs='+', default=['blades', 'pipe'])
ap.add_argument('--policy', choices=('blades', 'swap'), default='blades')
ap.add_argument('--swap', type=float, default=6.0, help='swap 방식: 몇 초마다 무기를 바꿔 드는가')
ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--frames', type=int, default=90000)
ap.add_argument('--draw-every', type=int, default=1)
ap.add_argument('--shots')
ap.add_argument('--json', help='결과를 JSON으로')
args = ap.parse_args()

import pico2d.pico2d as p2  # noqa: E402
import sdl2  # noqa: E402
from pico2d import close_canvas, open_canvas  # noqa: E402

import config  # noqa: E402
import game_framework  # noqa: E402
import game_world  # noqa: E402
import keybinds  # noqa: E402
import meta  # noqa: E402
import options  # noqa: E402

meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
meta.reset()
meta.state['blades'] = True                      # 임시 저장에만: N-00을 쓰러뜨려 원형의 검을 가진 사람
options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
options.test_mode = False
random.seed(args.seed)
open_canvas(config.SCREEN_W, config.SCREEN_H)
from window_place import place_window  # noqa: E402

place_window()

import curse  # noqa: E402
import events  # noqa: E402
import forms  # noqa: E402
import mutations as mu  # noqa: E402
import stage as stage_mod  # noqa: E402

rng = random.Random(args.seed)
DT = 1 / 60
KEY = {a: ks[0] for a, ks in keybinds.DEFAULTS.items()}
KEEP = {'pipe': 90, 'gauntlet': 70, 'chain': 240, 'pistol': 330, 'blades': 230}

inject = []                                      # 다음 프레임에 넣을 키 (KEYDOWN, 다음에 KEYUP)
log = collections.Counter()
picks = []                                       # [(구역, 고른 id, 내놓인 카드들)]
notes = []
trail = collections.deque(maxlen=40)          # 마지막 방 옮김 40번 (구역, 방, 들어선 자리)
state = dict(blocked=0, dodged=None, last_x=0.0, stuck_t=0.0, best=None, target=None, swap_t=0.0, want=0, open_age=0.0,
             visit_peds=set(), ev_done=set(), mode_t=0.0, enter_t=0.0, room=None, room_t=0.0, foe_hp=None, calm_t=0.0,
             bad=set(), wrong=collections.Counter(), wrong_cool=0.0)


def press(key):
    inject.append(key)


def bot_events():
    out = []
    while inject:
        k = inject.pop(0)
        for t in (sdl2.SDL_KEYDOWN, sdl2.SDL_KEYUP):
            e = p2.Event(t)
            e.key = k
            out.append(e)
    return out


_real_update_canvas = p2.update_canvas
shot_name = [None]


def shooting_update_canvas():
    if shot_name[0] and args.shots:
        import ctypes
        from PIL import Image
        w, h = ctypes.c_int(), ctypes.c_int()
        sdl2.SDL_GetRendererOutputSize(p2.renderer, ctypes.byref(w), ctypes.byref(h))
        W, H = w.value, h.value
        buf = (ctypes.c_ubyte * (W * H * 4))()
        sdl2.SDL_RenderReadPixels(p2.renderer, None, sdl2.SDL_PIXELFORMAT_RGBA32, buf, W * 4)
        im = Image.frombuffer('RGBA', (W, H), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB')
        im.save(os.path.join(args.shots, shot_name[0] + '.png'))
        shot_name[0] = None
    _real_update_canvas()


def patch():
    for mod in list(sys.modules.values()):
        f = (getattr(mod, '__file__', '') or '').replace(os.sep, '/')
        if '/src/' in f and getattr(mod, 'get_events', None) is not None and mod.get_events is not bot_events:
            mod.get_events = bot_events
        if args.shots and '/src/' in f and getattr(mod, 'update_canvas', None) is _real_update_canvas:
            mod.update_canvas = shooting_update_canvas


# ----- 판 시작 -----
def start():
    import play_mode
    game_framework.running = True
    game_framework.stack.clear()
    game_framework.stack.append(play_mode)
    play_mode.enter()
    p = play_mode.player
    w = args.weapons
    p.set_loadout(w[0], w[1] if len(w) > 1 else None)       # 은신처 무기 걸이에서 고른 것과 같다
    if len(w) > 1:
        p.swap_weapon(0, strike=False)                       # 첫 무기를 들고 나간다
    p.die = lambda: _down(p)
    log['runs'] += 1


def _down(p):
    """쓰러질 순간: 판을 끝내지 않고 센 뒤 체력을 채운다 (증강을 끝까지 모으는 판)."""
    g = p.gauge
    if g.zone == 'DEAD' or g.value <= 0:                # 게이지가 바닥났다 (0%에서 사망)
        log['downs_gauge'] += 1
        g.value = 30.0
        g.zone = g._zone_of(g.value)
    else:
        log['downs_hp'] += 1
    p.hp = p.max_hp
    p.invuln_left = max(getattr(p, 'invuln_left', 0.0), 1.0)


# ----- 길 -----
def path_dir(st):
    """다음에 나갈 문 방향 (없으면 None). 안 간 방 중 가장 가까운 곳으로, 다 갔으면 끝 방으로."""
    end = stage_mod.boss_room(st)
    start = st.coord
    prev = {start: None}
    queue = collections.deque([start])
    while queue:
        c = queue.popleft()
        for d in st.links_of(c):
            n = st.neighbour(c, d)
            if (c, d) in state['bad']:
                continue
            if n in st.layout and n not in prev and n not in st.sealed:
                prev[n] = (c, d)
                queue.append(n)

    def first_step(goal):
        c, step = goal, None
        while prev[c] is not None:
            c, step = prev[c][0], prev[c][1]
        return step
    skip_types = {'rift'} if st.player.hp < st.player.max_hp * 0.6 else set()
    goals = [c for c in prev if c != start and c not in st.visited and c != end and st.type_of(c) not in skip_types
             and not (st.type_of(c) == 'gold' and st.gold_rooms_left() > 0)]
    if goals:
        def dist(c):
            n, k = c, 0
            while prev[n] is not None:
                n, k = prev[n][0], k + 1
            return k
        return first_step(min(goals, key=dist))
    if end in prev and end != start:
        return first_step(end)
    return None


def door_point(room, d):
    c = room.door_center(d)
    if c is None:
        return None
    x, y = c
    half = config.PLAYER_HB_W / 2
    if d == 'R':
        return room.width - half + 4, y
    if d == 'L':
        return half - 4, y
    return x, y


def foes():
    return [e for e in game_world.world[game_world.LAYER_ENEMY] if getattr(e, 'alive', False) and hasattr(e, 'take_damage')]


def fight(p, es):
    ground = [f for f in es if not getattr(f, 'commanding', False)]
    e = min(ground or es, key=lambda f: abs(f.x - p.x) + abs(f.y - p.y) * 0.5)
    side = 1 if e.x >= p.x else -1
    dist = abs(e.x - p.x)
    ex, ey = e.center if hasattr(e, 'center') else (e.x, e.y + 60)
    p.mouse_x, p.mouse_y = ex, ey
    if p.on_ground:
        for o in game_world.world[game_world.LAYER_EFFECT]:
            if type(o).__name__ in ('Shockwave', 'GaugeWave') and abs(o.y - p.y) < 40 and 0 < (p.x - o.x) * o.dir < 130:
                p.request_jump()
                break
    wind = e.state == 'ATTACK' and hasattr(e, '_windup_time') and e.attack_time < e._windup_time()
    aid = (id(e), getattr(e, 'attacks', 0))
    if wind and dist < 520 and state['dodged'] != aid and e._windup_time() - e.attack_time < 0.22:
        state['dodged'] = aid
        p.mouse_x, p.mouse_y = p.x - side * 400, p.center[1]
        p.request_dash()
        p.mouse_x, p.mouse_y = ex, ey
        return
    keep = KEEP.get(p.weapon.weapon_id, 120)
    if ey - p.center[1] > 110 and dist < 160 and p.on_ground:
        p.request_jump()
    p.left = p.right = False
    if dist > keep + 20:
        p.right, p.left = side > 0, side < 0
        if p.on_ground and abs(p.x - state['last_x']) < 0.5:
            state['blocked'] += 1
            if state['blocked'] >= 8:
                p.request_jump()
                state['blocked'] = 0
        else:
            state['blocked'] = 0
    state['last_x'] = p.x
    if dist <= keep + 40:
        if rng.random() < 0.02 and p.dash_slots >= 2:
            p.request_dash()                            # 가끔 대시 공격 (대시 갈래가 걸리게)
        p.request_attack()
    if rng.random() < 0.01:
        p.request_enhance()                             # 강화(E): 쓸 수 없으면 아무 일도 없다


def walk_to(p, x, y, dt):
    """(x, y)로 걷는다. 높으면 뛰고, 6초 넘게 가까워지지 않으면 None을 돌려 길 도움을 부른다."""
    p.left = p.right = False
    p.attack_held = False
    dx = x - p.x
    if abs(dx) > 12:
        p.right, p.left = dx > 0, dx < 0
    d = abs(dx) + abs(y - p.y)
    if state['best'] is None or d < state['best'] - 20:
        state['best'], state['stuck_t'] = d, 0.0
    else:
        state['stuck_t'] += dt
    if (y - p.y > 40 or (p.on_ground and abs(p.x - state['last_x']) < 0.5 and abs(dx) > 12)) and rng.random() < 0.08:
        p.request_jump()
    state['last_x'] = p.x
    p.mouse_x, p.mouse_y = p.x + (1 if dx >= 0 else -1) * 200, p.center[1]
    return state['stuck_t'] < 6.0


def assist_to_door(p, room, d):
    """길 도움: 문 문턱으로 옮긴다 (문을 지나는 판정은 게임이 한다)."""
    pt = door_point(room, d)
    if pt is None:
        return
    x, y = pt
    if d == 'U':
        y = room.height - config.PLAYER_HB_H + 2
    elif d == 'D':
        y = 10
    p.x, p.y, p.vy = x, y, 0.0
    log['nav_assist'] += 1
    state['best'], state['stuck_t'] = None, 0.0


def explore(p, st, dt):
    """방을 다 깼다: 진열대·이벤트 -> 문."""
    room = st.room
    for ped in st.pedestals:
        if ped.gone or id(ped) in state['visit_peds']:
            continue
        price = getattr(ped, 'price', 0) or 0
        if ped.mode == 'shop' and price > p.shards:
            continue
        if ped.near(p):
            press(KEY['interact'])
            state['visit_peds'].add(id(ped))
            log['pedestal_' + ped.mode] += 1
            return
        if not walk_to(p, ped.x, ped.y, dt):
            state['visit_peds'].add(id(ped))
            state['best'], state['stuck_t'] = None, 0.0
        return
    ev = st.event
    if ev is not None and not ev.used and id(ev) not in state['ev_done']:
        if ev.near(p):
            press(KEY['interact'])
            state['ev_done'].add(id(ev))
            log['event'] += 1
            return
        if not walk_to(p, ev.x, ev.y, dt):
            state['ev_done'].add(id(ev))
        return
    d = path_dir(st)
    if d is None:
        p.left = p.right = False
        return
    if state['target'] != (st.coord, d):
        state['target'], state['best'], state['stuck_t'] = (st.coord, d), None, 0.0
    pt = door_point(room, d)
    if pt is None:
        return
    x, y = pt
    if d == 'U':
        y = room.height
    state['wrong_cool'] = max(0.0, state['wrong_cool'] - dt)
    if state['wrong'][(st.coord, d)] >= 2 and state['wrong_cool'] <= 0:     # 이 문으로 가다 두 번 딴 데로 빠졌다
        state['wrong_cool'] = 1.5
        assist_to_door(p, room, d)
        return
    if not walk_to(p, x, y, dt):
        assist_to_door(p, room, d)


# ----- 카드 고르기 -----
def score(p, mid, want_weapon):
    if mid.startswith(curse.CARD):
        return -100
    if mid.startswith(forms.CARD):                      # 형태 카드: 든 무기의 것 > 넘기기(조각) > 안 든 무기
        w = mid[len(forms.CARD):]
        return 5 if w in args.weapons else 3 if w == 'skip' else 0
    if mid.startswith(events.CARD):
        return 0
    m = mu.MUTATIONS.get(mid)
    if m is None:
        return 0
    fam = mu.FAMILIES.get(m['family'], {})
    w = fam.get('weapon')
    s = 0
    if args.policy == 'blades':
        s += 50 if w == 'blades' else 0
    else:
        s += 50 if w == want_weapon else 30 if w in args.weapons else 0
    s += {'duo': 25, 'evo': 20}.get(mu.tier(mid), 0)
    s += 8 * mu.family_count(p, m['family'])
    return s + rng.random()


def card_choice(p, mm):
    want = args.weapons[state['want'] % len(args.weapons)]
    ok = [i for i in range(len(mm.choices)) if mm.can_pick(i)]
    if not ok:
        return 0
    return max(ok, key=lambda i: score(p, mm.choices[i], want))


def handle_cards(p, mm, st):
    if mm.age < mm.OPEN_TIME + 0.15 or inject:
        return
    i = card_choice(p, mm)
    picked = mm.choices[i]
    if args.shots and log['shot_cards'] < 4 and any(mu.MUTATIONS.get(c, {}).get('family', '').startswith('blades') for c in mm.choices):
        log['shot_cards'] += 1
        shot_name[0] = f'flow_{args.policy}_{args.seed}_cards{log["shot_cards"]}'
    picks.append((st.name if st else '?', picked, list(mm.choices)))
    for _ in range((i - mm.selected) % len(mm.choices)):
        press(sdl2.SDLK_RIGHT)
    press(sdl2.SDLK_RETURN)
    m = mu.MUTATIONS.get(picked)
    if m and mu.FAMILIES.get(m['family'], {}).get('weapon') in args.weapons:
        state['want'] += 1                              # swap 방식: 다음 카드는 다른 무기 쪽으로


# ----- 한 프레임 -----
def watch(top, p, st):
    """멈춤 살피기: 같은 방에서 60초가 지날 때마다 그때 상태를 notes에 적는다 (봇이 왜 서 있는지 보려고)."""
    key = (getattr(top, '__name__', '?'), getattr(st, 'name', None), getattr(st, 'coord', None))
    if state.get('watch') != key[1:]:
        state['watch'], state['watch_t'] = key[1:], 0.0
        import play_mode
        trail.append((key[1], key[2], int(getattr(p, 'x', 0)), int(getattr(p, 'y', 0)),
                      path_dir(st) if top is play_mode and st is not None and st.name != 'hideout' else None))
        return
    state['watch_t'] += DT
    if state['watch_t'] < 60.0 or st is None or p is None:
        return
    state['watch_t'] = 0.0
    import play_mode
    es = foes()
    d = path_dir(st) if top is play_mode else None
    notes.append(f'멈춤 {key} 문={d} 잠김={st.room.locked} 적={[(type(e).__name__, int(e.x), int(e.y)) for e in es][:4]} '
                 f'보상대기={st.pending_reward} 끝보상={st.end_reward} 플레이어=({int(p.x)},{int(p.y)}) '
                 f'이웃={sorted(st.links_of(st.coord))} 끝방={stage_mod.boss_room(st)}')
    log['stall'] += 1


def bot_frame(top):
    import boss_intro
    import mutation_mode
    import play_mode
    import zone_card
    p, st = play_mode.player, play_mode.stage
    watch(top, p, st)
    if top is mutation_mode:
        handle_cards(p, mutation_mode, st)
        return
    if top is not play_mode:
        state['mode_t'] += DT
        if state['mode_t'] > 1.0 and not inject:
            press(sdl2.SDLK_ESCAPE if state['mode_t'] > 4 else sdl2.SDLK_RETURN)
            state['mode_t'] = 0.5
        return
    state['mode_t'] = 0.0
    if boss_intro.freezing or zone_card.freezing:
        state['enter_t'] += DT
        if state['enter_t'] > 0.8 and not inject:
            press(sdl2.SDLK_RETURN)
            state['enter_t'] = 0.0
        return
    if p is None or st is None:
        return
    if st.name == 'hideout':                          # 은신처: 무기는 이미 쥐었다 -> 출발 문(오른쪽)으로
        if not walk_to(p, st.room.width, p.y, DT):
            assist_to_door(p, st.room, 'R')
        return
    if args.policy == 'swap' and p.weapons[1] is not None:
        state['swap_t'] += DT
        if state['swap_t'] >= args.swap and p.swap_cool <= 0:
            state['swap_t'] = 0.0
            press(KEY['swap'])
            log['swaps'] += 1
    if p.hp < p.max_hp * 0.35 and getattr(p, 'potions', 0) > 0 and rng.random() < 0.05:
        press(KEY['potion'])
        log['potion'] += 1
    es = foes()
    if es and (st.room.locked or getattr(st, 'boss', None) is not None and st.boss.alive):
        state['best'], state['stuck_t'] = None, 0.0
        total = sum(e.hp for e in es)
        if state['foe_hp'] is None or total < state['foe_hp'] - 0.5:
            state['calm_t'] = 0.0
        else:
            state['calm_t'] += DT
        state['foe_hp'] = total
        if state['calm_t'] > 15.0:                      # 전투 도움: 15초 동안 피해를 못 줬다 (높은 곳·벽 뒤의 적) -> 적 옆으로
            e = min(es, key=lambda f: abs(f.x - p.x) + abs(f.y - p.y))
            p.x = max(40, min(st.room.width - 40, e.x - 90 * (1 if e.x > p.x else -1)))
            p.y, p.vy = e.y, 0.0
            state['calm_t'] = 0.0
            log['fight_assist'] += 1
            notes.append(f'전투 도움 {st.name} {st.coord} {type(e).__name__} ({int(e.x)},{int(e.y)})')
        fight(p, es)
        return
    state['foe_hp'], state['calm_t'] = None, 0.0
    if st.pending_reward is not None or st.end_reward:
        p.left = p.right = False
        return
    key = (st.name, st.coord)
    if state['room'] != key:
        tg = state['target']                          # 가려던 문이 아닌 곳(바닥 구멍 등)으로 빠졌다 -> 두 번째부터는 그 문으로 옮겨 준다
        if tg and state['room'] and state['room'][0] == st.name and tg[0] == state['room'][1] \
                and st.neighbour(tg[0], tg[1]) != st.coord:
            state['wrong'][tg] += 1
            log['wrong_exit'] += 1
        state['room'], state['room_t'] = key, 0.0
    state['room_t'] += DT
    if state['room_t'] > 30.0 and state['target'] and state['target'][0] == st.coord:   # 길 건너뛰기: 30초 넘게 이 문을 못 지난다
        state['bad'].add(state['target'])
        notes.append(f'길 건너뛰기 {st.name} {st.coord} {state["target"][1]} 플레이어 ({int(p.x)},{int(p.y)})')
        log['route_skip'] += 1
        state['room_t'], state['target'] = 0.0, None
    explore(p, st, DT)


def summary(p):
    own = list(mu.owned(p)) if p is not None else []
    blades = [m for m in own if mu.FAMILIES.get(mu.MUTATIONS[m]['family'], {}).get('weapon') == 'blades']
    by_w = collections.Counter(mu.FAMILIES.get(mu.MUTATIONS[m]['family'], {}).get('weapon') or '공통' for m in own)
    return dict(seed=args.seed, weapons=args.weapons, policy=args.policy, owned=own, blades_count=len(blades),
                by_weapon=dict(by_w), picks=len(picks), log=dict(log), notes=notes, trail=list(trail),
                save_blades_out=meta.state.get('blades_out'))


start()
frame = 0
crashes = 0
ended = None
while frame < args.frames:
    frame += 1
    patch()
    game_framework.frame_time = DT
    try:
        if not game_framework.running or not game_framework.stack:
            ended = 'quit'
            break
        top = game_framework.stack[-1]
        import play_mode
        if getattr(top, '__name__', '') == 'ending_mode':
            import ending_mode
            ended = getattr(ending_mode, 'result', 'end')
            break
        bot_frame(top)
        st = getattr(play_mode, 'stage', None)
        if st is not None and log.get('zone:' + st.name) is None:
            log['zone:' + st.name] = frame
            if args.shots:
                shot_name[0] = f'flow_{args.policy}_{args.seed}_{st.name}'
        game_framework._tick_gamepad(top)
        top.handle_events()
        if game_framework.stack:
            game_framework.stack[-1].update()
        if game_framework.stack and (frame % args.draw_every == 0 or shot_name[0]):
            game_framework.stack[-1].draw()
    except Exception:                                  # noqa: BLE001
        crashes += 1
        notes.append(traceback.format_exc()[-1500:])
        print(f'=== 튕김 frame={frame}', traceback.format_exc()[-1500:])
        if crashes >= 3:
            ended = 'crash'
            break
import play_mode  # noqa: E402

p = play_mode.player
out = summary(p)
out.update(frames=frame, ended=ended or 'frames', crashes=crashes,
           zone=getattr(play_mode.stage, 'name', None), hp=getattr(p, 'hp', None))
if args.shots and p is not None:
    shot_name[0] = f'flow_{args.policy}_{args.seed}_end'
    play_mode.draw()
close_canvas()
print(json.dumps({k: v for k, v in out.items() if k != 'notes'}, ensure_ascii=False))
print('고른 카드:', ' / '.join(f'{z}:{mu.MUTATIONS[m]["name"] if m in mu.MUTATIONS else m}' for z, m, _ in picks))
if args.json:
    with open(args.json, 'w', encoding='utf-8') as f:
        json.dump(dict(out, picks=picks), f, ensure_ascii=False, indent=1)
