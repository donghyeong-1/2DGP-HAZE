"""B0 적·보스 조사 촬영 (2026-12-09): 실제 창에서 보스 패턴마다 예고·판정 순간, 일반 적의 기술마다 한 장, 끼임 사례를 찍는다.

게임의 play_mode.draw()를 그대로 그리고 렌더러 픽셀을 읽는다(tools/x4_shots.py의 Shooter: 설정·저장은 임시 폴더).
창은 --display(또는 HAZE_DISPLAY)의 모니터에 뜬다. 주인공은 테스트 모드(무적)로 서 있다. 게임 코드는 고치지 않는다:
보스·적이 이번에 쓸 기술만 이 도구 안에서 정해 준다(인스턴스의 _choose_pattern·_pick_move를 바꿔 끼운다).
그림은 원래 크기(1배)로 잘라 붙인다.

  python tools/b0_shots.py bosses  --out shots/b0 --review shots/review      # B0_boss_<이름>.png
  python tools/b0_shots.py enemies --out shots/b0 --review shots/review      # B0_enemies.png
  python tools/b0_shots.py stuck   --cases shots/review/b0/stuck_cases.json --review shots/review   # B0_stuck_<번호>.png
"""
import argparse
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

DT = 1 / 60
# 보스마다 찍을 패턴: (패턴, 페이즈, 주인공과의 거리)
BOSS_PLAN = {
    'gatekeeper': [('slam', 1, 220), ('charge', 1, 700), ('call', 1, 500), ('slam', 2, 220), ('charge', 2, 700)],
    'crasher': [('smash', 1, 200), ('combo', 1, 230), ('slam', 1, 450), ('charge', 1, 750), ('leap', 1, 500),
                ('rubble', 1, 450), ('steam', 1, 450), ('slam', 2, 450), ('pillars', 2, 500), ('pump', 2, 500)],
    'ark': [('barrage', 1, 450), ('slash', 1, 400), ('field', 1, 400), ('absorb', 2, 400), ('overcharge', 2, 400),
            ('bands', 2, 400), ('barrage', 3, 450), ('crystals', 3, 400)],
}
BOSS_STAGE = {'gatekeeper': 1, 'crasher': 2, 'ark': 3}
ENEMY_PLAN = [('slum', 'swing', 150), ('slum', 'combo', 150), ('slum', 'lunge', 260),
              ('thrower', 'throw', 600), ('thrower', 'volley', 600), ('thrower', 'lob', 600),
              ('hound', 'bite', 150), ('hound', 'pounce', 350),
              ('guard', 'swing', 170), ('guard', 'heavy', 170), ('guard', 'bash', 380),
              ('rat', 'bite', 120), ('rat', 'pounce', 300), ('knight', 'slash', 170), ('knight', 'blink', 600),
              ('drone', 'torch', 0), ('cart', 'arm', 250), ('eye', 'laser', 0), ('wraith', 'grab', 200),
              ('shaman', 'cast', 450)]


def _ui_stage(st):
    import game_world
    for o in game_world.world[game_world.LAYER_UI]:
        if hasattr(o, 'stage'):
            o.stage = st


def goto_stage(s, n, coord=None):
    """은신처에서 n번째 구역으로 넘어가 coord 방(없으면 보스·관문 방)에 들어간다. 보스 등장씬은 끈다."""
    import camera
    import config
    import play_mode
    import stage as stage_mod
    import transition
    config.BOSS_INTRO = False
    play_mode.enter()
    st = play_mode.stage
    for _ in range(n):
        st = stage_mod.next_stage(st)
    play_mode.stage = st
    _ui_stage(st)
    st.enter_room(coord or stage_mod.boss_room(st), 'L')
    play_mode.room = st.room
    s.p = play_mode.player
    camera.snap(s.p, st.room)
    transition.reveal(0.0)
    return st


def clear_cards():
    import game_world
    for layer in game_world.world:
        for o in list(layer):
            if type(o).__name__ in ('ZoneCard', 'BossCard'):
                game_world.remove_object(o)


def _crop(s, img, x0, y0, x1, y1, w, h):
    """두 세계 점의 가운데를 중심으로 w x h (1배) 잘라 낸다."""
    from x4_shots import crop_around
    return crop_around(s, img, (x0 + x1) / 2, min(y0, y1), w, h, up=0.72)


# ----- 보스 -----
def shoot_boss(s, kind):
    import game_world
    import options
    from x4_shots import label
    tiles = []
    for pattern, phase, dist in BOSS_PLAN[kind]:
        st = goto_stage(s, BOSS_STAGE[kind])
        options.test_mode = True
        b = st.boss
        p = s.p
        clear_cards()
        b.rng = random.Random(3)
        if phase > 1:
            b.phase = phase
            b.hp = b.max_hp * (0.45 if kind != 'ark' else (0.6 if phase == 2 else 0.3))
        p.x = max(120, b.x - dist)
        p.y = b.y
        if kind == 'gatekeeper':                     # 이번에 쓸 패턴을 먼저 정해 둔다 (첫 공격부터)
            b._pick_move = lambda d, dy, m=pattern: m
            b.since_call = 99.0
            b.called_p2 = True
        else:
            b._choose_pattern = lambda m=pattern: m
        b.cooldown = 0.6
        b.roar_left = 0.0
        s.step(10)
        if b.state == 'IDLE':
            b.see()
        n = 0
        while b.state != 'ATTACK' and n < 400:
            s.step()
            n += 1
        if b.state != 'ATTACK':
            print('경고: 공격이 시작되지 않았다', kind, pattern)
            continue
        windup = b._windup_time()
        bx0 = b.x
        shots = []
        while b.attack_time < windup * 0.6 and b.state == 'ATTACK':
            s.step()
        shots.append((s.grab(), '예고'))
        while b.attack_time < windup + 0.05 and b.state == 'ATTACK':
            s.step()
        shots.append((s.grab(), '판정 +0.05s'))
        s.step(15)
        shots.append((s.grab(), '판정 +0.3s'))
        s.step(24)
        shots.append((s.grab(), '판정 +0.7s'))
        for img, when in shots:
            tiles.append(label(_crop(s, img, bx0, b.y, p.x, p.y, 1100, 600), f'{kind} {pattern} {phase}P · {when}'))
    return tiles


# ----- 일반 적 -----
def practice_room(s):
    import camera
    import game_world
    import play_mode
    import transition
    random.seed(7)
    p = s.new_room(gauge=50)
    play_mode._go_stage('practice')
    for e in list(game_world.world[game_world.LAYER_ENEMY]):
        game_world.remove_object(e)
    clear_cards()
    room = play_mode.room
    p.x = room.width * 0.42
    s.step(20)
    camera.snap(p, room)
    transition.reveal(0.0)
    return p


def shoot_enemy(s, kind, move, dist):
    import enemy_kinds
    import game_world
    import options
    import play_mode
    from x4_shots import label
    p = practice_room(s)
    options.test_mode = True
    room = play_mode.room
    if kind == 'eye':
        x, y = room.width - 4 * 60, p.y
        p.x = room.width - 900
    else:
        x, y = p.x + dist, p.y
    if kind == 'shaman':
        ally = enemy_kinds.make('slum', p.x + 160, p.y, room, p)
        ally.stats = dict(ally.stats, speed=0.0, sight=0)
        game_world.add_object(ally, game_world.LAYER_ENEMY)
    e = enemy_kinds.make(kind, x, y, room, p)
    game_world.add_object(e, game_world.LAYER_ENEMY)
    e.rng = random.Random(5)
    if kind in ('slum', 'thrower', 'hound', 'guard', 'rat', 'knight'):
        e._pick_move = lambda d, dy, m=move: m
        e.attacks = 1
    e.cooldown = 0.0
    s.step(4)
    if e.state == 'IDLE':
        e.see()
    n = 0
    while e.state != 'ATTACK' and n < 360:
        s.step()
        n += 1
    if e.state != 'ATTACK':
        print('경고: 공격이 시작되지 않았다', kind, move)
        return []
    windup = e._windup_time() + (0.9 if move == 'blink' else 0.0)
    while e.attack_time < windup * 0.6 and e.state == 'ATTACK':
        s.step()
    a = s.grab()
    ax, ay = e.x, e.y
    while e.attack_time < windup + (0.12 if move not in ('lob', 'pounce', 'bash', 'lunge') else 0.25) and e.state == 'ATTACK':
        s.step()
    if move == 'lob':
        s.step(20)
    b = s.grab()
    up = 0.75 if kind not in ('drone', 'eye') else 0.85
    from x4_shots import crop_around
    w, h = (900, 420) if kind not in ('eye', 'drone', 'thrower') else (1100, 520)
    cx = (ax + p.x) / 2
    return [label(crop_around(s, a, cx, min(ay, p.y), w, h, up=up), f'{kind} {move} · 예고'),
            label(crop_around(s, b, cx, min(ay, p.y), w, h, up=up), f'{kind} {move} · 판정')]


def shoot_elite(s):
    """정예 폭발(쓰러진 뒤 조여 드는 고리)과 무당 보호막."""
    import enemy
    import enemy_kinds
    import game_world
    import options
    import play_mode
    from x4_shots import crop_around, label
    p = practice_room(s)
    options.test_mode = True
    e = enemy_kinds.make('slum', p.x + 200, p.y, play_mode.room, p)
    e.stats = dict(e.stats, speed=0.0, sight=0)
    e.make_elite('volatile')
    game_world.add_object(e, game_world.LAYER_ENEMY)
    e2 = enemy_kinds.make('guard', p.x - 220, p.y, play_mode.room, p)
    e2.stats = dict(e2.stats, speed=0.0, sight=0)
    e2.shield = 40.0
    game_world.add_object(e2, game_world.LAYER_ENEMY)
    s.step(10)
    a = s.grab()
    e.take_damage(9999)
    s.step(int(0.3 / DT))
    b = s.grab()
    _ = enemy
    return [label(crop_around(s, a, p.x, p.y, 900, 420), '정예 폭발(주황 테두리)·무당 보호막(하늘색)'),
            label(crop_around(s, b, p.x, p.y, 900, 420), '정예 폭발 고리 (쓰러진 뒤 0.3s)')]


# ----- 끼임 사례 -----
def use_template(s, name):
    """연습장의 방을 그 템플릿으로 바꾼다 (전투 중처럼 문이 잠긴다)."""
    import camera
    import game_world
    import play_mode
    import room as room_mod
    st = play_mode.stage
    game_world.remove_object(st.room)
    r = room_mod.Room.load(name, theme='cell')
    r.locked = True
    st.room = r
    play_mode.room = r
    game_world.add_object(r, game_world.LAYER_BACKGROUND)
    s.p.room = r
    camera.snap(s.p, r)
    return r


def shoot_case(s, case):
    """ai_probe 사건 하나를 실제 창에서 다시 일으켜 사건 시각 + after초에 찍는다."""
    import ai_probe as A
    import enemy_kinds
    import game_world
    import options
    import play_mode
    from x4_shots import crop_around, label
    practice_room(s)
    options.test_mode = True
    kind, seed = case['kind'], case['seed']
    info = A.RoomInfo(case['room'])
    if kind in A.BOSSES:
        st = goto_stage(s, BOSS_STAGE[kind])
        clear_cards()
        room = st.room
        b = st.boss
        b.rng = random.Random(seed)
        frac = A.BOSS_PHASE_HP[kind].get(case.get('phase') or 1, 1.0)
        b.hp = b.max_hp * frac
        if case.get('patterns'):                           # 패턴 순서를 정해 둔다 (창 게임은 ai_probe와 시작 시각이 달라 같은 순간이 안 온다)
            queue, orig = list(case['patterns']), b._choose_pattern
            b._choose_pattern = lambda: queue.pop(0) if queue else orig()
        cell = tuple(case['cell']) if case.get('cell') else info.spots()['entry']
    else:
        room = use_template(s, case['room'])
        cell = info.spots()[case['spot'] if case['spot'] != 'kite' else 'entry']
    p = s.p
    px, py = info.world(cell)
    p.x, p.y, p.vx, p.vy = px, py, 0.0, 0.0
    if kind not in A.BOSSES:
        rng = random.Random(f'probe:{case["room"]}:{kind}:{seed}')
        for i, (x, y, _k) in enumerate(room.enemy_spawns):
            k = 'slum' if (kind == 'shaman' and i > 0) else kind
            jx = rng.uniform(-24, 24) if seed else 0.0
            for e in enemy_kinds.make_pack(k, x + jx, y, room, p):
                e.rng = random.Random(f'{seed}:{i}:{e.x}')
                game_world.add_object(e, game_world.LAYER_ENEMY)
    pr = A.Probe(case['room'], kind, case['spot'], seed, 60)
    pr.player, pr.room, pr.rng = p, room, random.Random(seed)
    target = case['t'] + case.get('after', 1.0)
    t = 0.0
    while t < target:
        if case['spot'] == 'kite':
            pr.kite_step(t)
        else:
            p.left = p.right = False
            p.x, p.vx = px, 0.0
        s.step()
        t += DT
    img = s.grab()                                     # 카메라는 주인공을 따라가 있다 (찍은 뒤 옮기면 잘라 낼 자리가 어긋난다)
    ex, ey = case.get('x', p.x), case.get('y', p.y)
    h = int(max(640, abs(ey - p.y) + 460))
    return label(crop_around(s, img, (ex + p.x) / 2, (ey + p.y) / 2 + 90, 1200, h, up=0.5), case['title'])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('bosses', 'enemies', 'stuck'))
    ap.add_argument('--out', default='shots/b0')
    ap.add_argument('--review', default='shots/review')
    ap.add_argument('--display', type=int)
    ap.add_argument('--boss', nargs='*', default=list(BOSS_PLAN))
    ap.add_argument('--cases', help='stuck: 사건 목록 JSON [{room, kind, spot, seed, t, x, y, title, ...}]')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.review, exist_ok=True)
    from x4_shots import Shooter, sheet
    s = Shooter(a.display)
    import options
    options.test_mode = True
    if a.what == 'bosses':
        for kind in a.boss:
            tiles = shoot_boss(s, kind)
            path = os.path.join(a.review, f'B0_boss_{kind}.png')
            sheet(tiles, 4, path)
            print('모아 보기:', path)
    elif a.what == 'enemies':
        tiles = []
        for kind, move, dist in ENEMY_PLAN:
            tiles += shoot_enemy(s, kind, move, dist)
        tiles += shoot_elite(s)
        path = os.path.join(a.review, 'B0_enemies.png')
        sheet(tiles, 4, path)
        print('모아 보기:', path)
    else:
        cases = json.load(open(a.cases, encoding='utf-8'))
        for i, case in enumerate(cases, 1):
            img = shoot_case(s, case)
            path = os.path.join(a.review, f'B0_stuck_{i:02d}.png')
            img.save(path, optimize=True)
            print(path, case['title'])
    s.close()


if __name__ == '__main__':
    main()
