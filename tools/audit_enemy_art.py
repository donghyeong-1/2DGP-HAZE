"""적·보스가 실제로 그리는 그림 파일을 모으는 감사 (창 없음, G2 2026-11-29).

그림 불러오기(sprites.path)를 가로채 경로를 기록하고, 그리기 함수는 아무것도 하지 않게 바꾼 뒤
적 종류마다 상태·기술·시간·속도·피격·정예 같은 값을 시드 고정 무작위 조합으로 수천 번 강제하고 draw()를 부른다.
그 밖에 쓰러짐(시체), 조각 처치·두 동강·처형 실루엣이 쓰는 그림(weapon.enemy_frame)도 같이 모은다.

v6 그림 = PixelLab 그림을 게임에 넣는 도구가 등록한 세트(skin_*.json의 frames, 주인공은 hero6.json).
그 밖의 세트(예전 Codex·unified 그림)를 부르면 '예전 그림'으로 보고한다.

실행: python tools/audit_enemy_art.py          (표를 출력, 예전 그림이 있으면 종료 코드 1)
"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))

# 일반 적 11종 (config.ENEMY_STATS에서 보스·심장 부위를 뺀 것) + 보스
BOSSES = ('crasher', 'ark', 'gatekeeper', 'heart', 'heart_hand')
SAMPLES = 2500


class _FakeImg:
    def __init__(self, w, h):
        self.w, self.h = w, h


def _install_fakes(record):
    """그림을 읽지 않고 크기만 재는 가짜 + 그리기 없음. record(path)로 불린 경로를 남긴다."""
    import assets
    import sprites
    from PIL import Image
    sizes = {}

    def size_of(rel):
        if rel not in sizes:
            full = os.path.join(assets.ASSET_DIR, rel)
            if os.path.exists(full):
                with Image.open(full) as im:
                    sizes[rel] = im.size
            else:
                sizes[rel] = None
        return sizes[rel]

    def fake(rel, *a, **k):
        s = size_of(rel)
        if s is None:
            record(rel, missing=True)
            return _FakeImg(1, 1)
        return _FakeImg(*s)

    real_path = sprites.path

    def path(name, n):
        rel = real_path(name, n)
        record(rel, name=name)
        return rel

    sprites.path = path
    assets.image = fake
    assets.silhouette = fake
    assets.outline_image = fake
    for fn in ('draw_image', 'draw_image_tinted', 'draw_image_added', 'draw_rect_color', 'draw_rect_image', 'draw_text',
               'draw_clip', 'play_sound', 'play_new'):
        if hasattr(assets, fn):
            setattr(assets, fn, lambda *a, **k: None)
    import effects
    for fn in ('draw_warn', 'draw_beam', 'draw_loop', 'draw_tint_sheet'):
        if hasattr(effects, fn):
            setattr(effects, fn, lambda *a, **k: None)


def _world():
    import balance_sim
    import config
    import effects
    import game_world
    from player import Player
    game_world.clear()
    effects.reset()
    room = balance_sim.arena()
    floor = float(2 * config.TILE)
    p = Player(6 * config.TILE, floor, room)
    game_world.add_object(p, game_world.LAYER_PLAYER)
    return room, p, floor


def _make(kind, room, p, floor):
    import ark
    import boss
    import enemy_kinds
    import gatekeeper
    import heart
    x = p.x + 300
    if kind == 'crasher':
        return boss.Boss(x, floor, room, p)
    if kind == 'ark':
        return ark.Ark(x, floor, room, p)
    if kind == 'gatekeeper':
        return gatekeeper.Gatekeeper(x, floor, room, p)
    if kind == 'heart':
        return heart.HeartCore(room, p)
    if kind == 'heart_hand':
        return heart.HeartHand(heart.HeartCore(room, p), 1)
    return enemy_kinds.make(kind, x, floor, room, p)


def _candidates(e):
    """이 적에게 넣어 볼 값들 (가진 속성만)."""
    stats = getattr(e, 'stats', {}) or {}
    moves = [m for m, _w in stats.get('moves', [])] + list(stats.get('frames', {}))
    for attr in ('patterns', 'PATTERNS'):
        moves += list(getattr(e, attr, []) or [])
    import ark
    import boss
    import config
    moves += list(getattr(boss, 'PATTERNS', []) or []) + ['combo', 'smash', 'slam', 'rubble', 'steam', 'charge', 'leap',
                                                          'slash', 'barrage', 'absorb', 'overcharge', 'field', 'bands',
                                                          'crystals', 'blink', 'cast', 'bite', 'pounce', 'bash', 'volley',
                                                          'lunge', 'swing', 'heavy', 'throw', 'grab', 'fire', 'call']
    moves += list(ark.POSE)
    times = [i * 0.04 for i in range(0, 90)]
    c = {
        'state': ['IDLE', 'CHASE', 'ATTACK', 'OPEN', 'HIT', 'DEAD'],
        'move': sorted(set(moves)),
        'pattern': sorted(set(moves)),
        'attack_time': times,
        'vx': [0.0, 0.0, 60.0, -60.0],
        'vy': [0.0, 300.0, -300.0],
        'on_ground': [True, True, False],
        'hit_left': [0.0, 0.05, 0.15],
        'flash': [0.0, 0.0, 0.1],
        'land_left': [0.0, 0.0, 0.2],
        'roar_left': [0.0, 0.0, 0.5],
        'backstep_cd': [0.0, 3.0],
        'teleported': [True, False],
        'dead_time': [0.0, 0.5, 2.0],
        'stunned_left': [0.0, 0.0, 0.5],
        'open_left': [0.0, 0.0, 1.0],
        'mode': ['idle', 'aim', 'fall', 'rest', 'warn', 'sweep', 'return', 'hover'],
        'stunned': [False, True],
        'timer': [0.0, 0.2, 0.5],
        'time': times,
        'anim_time': times,
        'walk_phase': [i * 0.5 for i in range(10)],
        'launched': [False, True],
        'shield': [0.0, 0.0, 20.0],
        'elite': [None, None] + list(config.ELITE_MODS),
        'face_dir': [1, -1],
        'returned': [True, False],
        'return_left': [0.0, 0.3],
        'alive': [True, True, False],
    }
    return {k: v for k, v in c.items() if hasattr(e, k)}


def collect(kinds=None, samples=SAMPLES, seed=7):
    """{적: {(상태 설명): set(경로)}} 와 {경로: 세트 이름} 를 돌려준다."""
    import config
    import enemy
    import weapon
    hits = {}
    names = {}
    current = {'key': None}

    def record(rel, name=None, missing=False):
        if current['key'] is None:
            return
        kind, state = current['key']
        hits.setdefault(kind, {}).setdefault(rel, set()).add(state)
        if name:
            names[rel] = name

    _install_fakes(record)
    if kinds is None:
        kinds = [k for k in config.ENEMY_STATS if k not in BOSSES and k != 'heart_hand'] + list(BOSSES)
    rng = random.Random(seed)
    for kind in kinds:
        room, p, floor = _world()
        e = _make(kind, room, p, floor)
        base = dict(e.__dict__)
        cand = _candidates(e)
        for i in range(samples):
            e.__dict__.update(base)
            for k, vals in cand.items():
                try:
                    setattr(e, k, rng.choice(vals))
                except AttributeError:                  # 값을 넣을 수 없는 속성(property)
                    pass
            if i < 40:                                  # 처음 몇 번은 아무것도 바꾸지 않은 '대기' 그대로
                e.__dict__.update(base)
                e.state = 'IDLE' if hasattr(e, 'state') else None
                e.vx = 0.0
            label = _label(e)
            current['key'] = (kind, label)
            try:
                e.draw()
            except Exception:                           # 말이 안 되는 조합(예: 공중에서 땅 기술)은 건너뛴다
                pass
            try:
                frame = weapon.enemy_frame(e)           # 조각 처치·두 동강·처형 실루엣·보스 컷인이 쓰는 그림
                if frame:
                    current['key'] = (kind, label + ' [조각·두 동강·실루엣]')
                    import sprites
                    sprites.path(*sprites.resolve(*frame))
            except Exception:
                pass
        # 쓰러짐 (시체)
        death = f'enemy_{kind}_death'
        import sprites
        corpse_names = [death, 'boss_crasher_death' if kind == 'crasher' else None,
                        'boss_gatekeeper_death' if kind == 'gatekeeper' else None,
                        'enemy_drone_wreck' if kind == 'drone' else None, 'enemy_cart_wreck' if kind == 'cart' else None]
        for cn in corpse_names:
            if cn and (cn in sprites.FRAMES or cn in sprites.SKIN):
                c = enemy.Corpse(cn, 100, 100, 1, 0)
                for t in (0.0, 0.2, 0.5, 1.0, 3.0):
                    c.time = t
                    current['key'] = (kind, 'DEAD 쓰러짐(시체)')
                    c.draw()
        current['key'] = None
    return hits, names


def _label(e):
    s = getattr(e, 'state', '?')
    parts = [str(s)]
    if s == 'ATTACK':
        parts.append(str(getattr(e, 'move', '') or getattr(e, 'pattern', '')))
    if getattr(e, 'mode', None):
        parts.append('mode=' + str(e.mode))
    if s in ('IDLE', 'CHASE') and getattr(e, 'vx', 0) == 0:
        parts.append('서 있음')
    return ' '.join(parts)


def v6_sets():
    """PixelLab v6 그림으로 등록된 세트 이름."""
    import sprites
    return set(sprites.SKIN_FRAMES) | set(sprites.HERO6)


def is_v6(rel, names):
    import sprites
    name = names.get(rel)
    if name is None:
        return False
    return name in v6_sets() and rel.startswith('sprites/unified/') and name in sprites.FRAMES


def old_uses(kinds=None, samples=SAMPLES):
    """[(적, 경로, 상태 예시 몇 개)] : v6 세트가 아닌 그림을 부른 곳."""
    hits, names = collect(kinds, samples)
    out = []
    for kind, paths in hits.items():
        for rel, states in sorted(paths.items()):
            if not is_v6(rel, names):
                out.append((kind, rel, sorted(states)))
    return out, hits, names


def main():
    out, hits, names = old_uses()
    print('적별로 부른 그림 세트 수:')
    for kind, paths in hits.items():
        sets = sorted({names.get(r, r) for r in paths})
        print(f'  {kind:11s} {len(paths):3d}장  {", ".join(sets)}')
    if not out:
        print('\n예전 그림 없음: 모든 적·보스가 PixelLab v6 그림만 부른다.')
        return 0
    print('\n| 적 | 상태 | 지금 쓰는 그림 |')
    print('|---|---|---|')
    for kind, rel, states in out:
        print(f'| {kind} | {"; ".join(states[:6])}{" ..." if len(states) > 6 else ""} | `{rel}` |')
    return 1


if __name__ == '__main__':
    sys.exit(main())
