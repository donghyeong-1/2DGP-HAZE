"""E3 보스 공격 이펙트·터지는 적 폭발 (2026-12-10, 창 없이). 실행: python tests/test_e3_fx.py

사용자(2026-12-09): "보스들 공격 이펙트 넣어서 화려하게", "일반 몹 중에 폭발하는 경우 블러 효과와 함께 다른 이펙트로 좀 진짜 터지듯이",
"파이썬 코드로 쭈욱 이은 듯한 이펙트 효과 너무 별로".
여기서 지키는 것:
- 보스의 무거운 기술은 일반 quake-blast(가시 별)·dust-land 대신 보스마다 다른 시트(크래셔 쇳물, 문지기 방패·흙먼지, 아크 결정)를 쓴다.
- 휘두르기·이륙·던지기·시전처럼 예전에 아무것도 없거나 먼지 한 장이던 순간에도 시트가 있다.
- 이펙트 크기는 판정과 맞는다: 크래셔 연타 바닥 불길은 판정 상자 밖으로 나가지 않고(예전엔 35px쯤 넘었다), 폭발은 반경 170px.
- 폭발 예고 시트는 터지기까지 걸리는 시간과 같은 길이(예고 시간은 그대로), 그을음은 바닥에 놓인다.
- 블러(BlurSmear + postfx.pulse)는 번쩍임 줄이기를 켜면 나오지 않는다.
"""
import json
import os
import random
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import options  # noqa: E402
import test_e3_falls as F  # noqa: E402

E3_SHEETS = ('crasher-swing', 'crasher-swing-s', 'crasher-heave', 'crasher-stomp', 'crasher-land', 'crasher-takeoff',
             'rubble-impact', 'scrap-impact', 'gk-slam', 'gk-charge-dust', 'gk-takeoff', 'gk-wall',
             'ark-cast', 'ark-cast-violet', 'ark-cast-solar',
             'cart-blast', 'volatile-blast', 'blast-scorch', 'blast-warn-cart', 'blast-warn-volatile')
GENERIC = ('quake-blast', 'dust-land', 'puff', 'haze-blast')


class Spawns:
    """effects.spawn을 잠깐 가로채 띄운 시트 이름·자리를 적는다."""

    def __enter__(self):
        self.calls = []
        self._orig = effects.spawn

        def rec(name, x, y, flip=False, duration=0.35, variant=0):
            self.calls.append((name, x, y, flip))
            self._orig(name, x, y, flip, duration, variant)
        effects.spawn = rec
        return self

    def __exit__(self, *a):
        effects.spawn = self._orig

    def names(self):
        return [c[0] for c in self.calls]


def sheet(name):
    info = json.load(open(os.path.join(ROOT, 'assets', 'effects', name + '.json'), encoding='utf-8'))
    im = np.array(Image.open(os.path.join(ROOT, 'assets', 'effects', name + '.png')).convert('RGBA'))
    return info, im


def opaque_points(name, ground_band=None):
    """시트 모든 장의 칠한 칸을 기준점 기준 화면 px로 (x 오른쪽, y 위). ground_band를 주면 바닥에서 그 높이까지만."""
    info, im = sheet(name)
    fw, fh = info['frameSize']
    px, py = info['pivot']
    sc = info.get('scale', 2)
    xs_all, ys_all = [], []
    for i in range(info['frames']):
        c, r = i % info['columns'], i // info['columns']
        ys, xs = np.nonzero(im[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw, 3] > 0)
        X, Y = (xs - px) * sc, (py - ys) * sc
        if ground_band is not None:
            keep = Y <= ground_band
            X, Y = X[keep], Y[keep]
        xs_all.append(X)
        ys_all.append(Y)
    return np.concatenate(xs_all), np.concatenate(ys_all)


# ----------------------------------------------------------------------------------------------------------------
def test_e3_sheets_are_baked_with_light():
    for n in E3_SHEETS:
        for ext in ('png', 'json'):
            assert os.path.exists(os.path.join(ROOT, 'assets', 'effects', f'{n}.{ext}')), (n, ext)
    for n in ('crasher-stomp', 'crasher-land', 'gk-slam', 'cart-blast', 'volatile-blast', 'crasher-swing'):
        assert os.path.exists(os.path.join(ROOT, 'assets', 'light', f'glow_{n}.png')), n


def test_heavy_sheets_flash_the_map():
    import light
    for n in ('crasher-stomp', 'crasher-land', 'gk-slam', 'cart-blast', 'volatile-blast'):
        assert n in light.SHEET_FLASH, n


def test_crasher_heavy_attacks_use_molten_sheets():
    room, p, b = F.make_boss('crasher', (30, 17), (24, 17))
    b.face_dir = 1
    cases = {'slam': 'crasher-stomp', 'rubble': 'crasher-stomp', 'toss': 'crasher-heave', 'smash': 'crasher-swing'}
    for pattern, want in cases.items():
        with Spawns() as s:
            b.pattern = pattern
            b._begin_active()
        assert want in s.names(), (pattern, s.names())
        assert not set(s.names()) & {'quake-blast', 'dust-land'}, (pattern, s.names())
    with Spawns() as s:
        b.pattern = 'leap'
        b.struck = False
        b._leap_step(0.0)
    assert 'crasher-takeoff' in s.names(), s.names()
    with Spawns() as s:
        b._land()
    assert 'crasher-land' in s.names() and 'quake-blast' not in s.names(), s.names()
    with Spawns() as s:
        b._enter_phase2()
    assert 'crasher-stomp' in s.names() and 'quake-blast' not in s.names(), s.names()


def test_crasher_combo_swings_and_fire_stays_inside_the_hitbox():
    """세 번 내리치기: 한 방마다 망치 스미어, 바닥 불길(가로)은 그 방의 판정 상자 밖으로 10px 넘게 나가지 않는다."""
    import boss
    room, p, b = F.make_boss('crasher', (30, 17), (24, 17))
    for face in (1, -1):
        b.face_dir = face
        b.pattern = 'combo'
        b.hits_done = 0
        with Spawns() as s:
            for k in range(boss.COMBO_HITS):
                b._combo_step(k * boss.COMBO_GAP + 0.12)
        slams = [c for c in s.calls if c[0].startswith('crasher-slam-')]
        assert len(slams) == boss.COMBO_HITS, s.names()
        assert s.names().count('crasher-swing-s') == boss.COMBO_HITS, s.names()
        for k, (name, x, y, flip) in enumerate(slams):
            extra = 20 if k == boss.COMBO_HITS - 1 else 0
            x0 = b.x + face * b.hb_w / 2
            x1 = x0 + face * (b.stats['attack_range'] - b.hb_w / 2 + 25 + extra)
            lo, hi = min(x0, x1), max(x0, x1)
            X, _ = opaque_points(name, ground_band=40)
            X = X * (-1 if flip else 1) + x
            left, right = np.percentile(X, 2.5), np.percentile(X, 97.5)
            assert left >= lo - 10 and right <= hi + 10, (name, face, round(left), round(right), round(lo), round(hi))


def test_gatekeeper_heavy_attacks_use_shield_sheets():
    room, p, b = F.make_boss('gatekeeper', (30, 15), (22, 15))
    b.face_dir = 1
    with Spawns() as s:
        b.struck = False
        b._move_slam(0.0)
    assert 'gk-slam' in s.names() and not set(s.names()) & {'quake-blast', 'dust-land'}, s.names()
    with Spawns() as s:
        b._enter_phase2()
    assert 'gk-slam' in s.names() and 'quake-blast' not in s.names(), s.names()
    with Spawns() as s:
        b.struck = False
        b._move_vault(0.0)
    assert 'gk-takeoff' in s.names() and 'puff' not in s.names(), s.names()


def test_gatekeeper_charge_leaves_dust_and_hits_the_wall_with_iron():
    room, p, b = F.make_boss('gatekeeper', (36, 15), (22, 15))
    b.face_dir = 1
    b.pattern = 'charge'
    b.state = 'ATTACK'
    b.struck = False
    with Spawns() as s:
        for i in range(90):
            b.attack_time = b._windup_time() + i / 60
            b._move_charge(i / 60)
            b.x += b.vx / 60
            if b.stunned_left > 0:
                break
    names = s.names()
    assert names.count('gk-charge-dust') >= 3, names
    assert 'gk-takeoff' in names, names
    if b.stunned_left > 0:
        assert 'gk-wall' in names and 'puff' not in names, names


def test_ark_casts_have_crystal_bursts():
    room, p = F.make_player('boss_arena', (30, 17))
    from ark import Ark
    bx, by = F.info('boss_arena').world((24, 17))
    a = Ark(bx, by, room, p)
    a.on_ground = True
    a.rng = random.Random(1)
    game_world.add_object(a, game_world.LAYER_ENEMY)
    for pattern, want in (('absorb', 'ark-cast-violet'), ('overcharge', 'ark-cast-solar'), ('field', 'ark-cast'),
                          ('crystals', 'ark-cast')):
        with Spawns() as s:
            a.pattern = pattern
            a._begin_active()
        assert want in s.names() and 'puff' not in s.names(), (pattern, s.names())


def test_falling_scrap_shatters_instead_of_puffing():
    import projectile
    room, p = F.make_player('boss_arena', (30, 17))
    d = projectile.Debris(p.x + 300, p.y, 0.0, 10, 0, room, p)
    game_world.add_object(d, game_world.LAYER_EFFECT)
    with Spawns() as s:
        d._land()
    assert s.names() == ['rubble-impact'], s.names()
    for sheet_name, want in (('scrap-toss', 'scrap-impact'), ('scrap-spin', 'puff')):     # 투척병의 고철은 그대로
        lob = projectile.Lob(p.x + 300, p.y + 5, 0, -400, 10, room, p, sheet=sheet_name)
        game_world.add_object(lob, game_world.LAYER_EFFECT)
        with Spawns() as s:
            for _ in range(30):
                if lob not in game_world.world[game_world.LAYER_EFFECT]:
                    break
                lob.update(1 / 60)
        assert want in s.names(), (sheet_name, s.names())


def test_explosion_size_matches_the_blast_radius():
    """폭발 시트에서 칠한 칸 97%가 들어가는 반경이 판정 반경(170px)의 0.85~1.15배."""
    for name, radius in (('cart-blast', config.ENEMY_STATS['cart']['blast_r']), ('volatile-blast', config.ELITE_BURST_RADIUS)):
        X, Y = opaque_points(name)
        r97 = np.percentile(np.hypot(X, Y), 97)
        assert 0.85 * radius <= r97 <= 1.15 * radius, (name, round(r97), radius)


def test_blast_warnings_last_exactly_until_the_blast():
    import enemy_kinds
    for name, delay in (('blast-warn-cart', enemy_kinds.CART_DEATH_DELAY), ('blast-warn-volatile', config.ELITE_BURST_DELAY)):
        info, _ = sheet(name)
        assert abs(info['duration'] - delay) < 1e-6, (name, info['duration'], delay)


def test_cart_explosion_uses_the_new_blast_and_scorches_the_floor():
    import enemy_kinds
    room, p = F.make_player('boss_arena', (10, 17))
    cart = enemy_kinds.make('cart', p.x + 600, p.y, room, p)
    cart.on_ground = True
    game_world.add_object(cart, game_world.LAYER_ENEMY)
    floor = cart.y
    with Spawns() as s:
        cart.explode(10, 10)
    names = s.names()
    assert 'cart-blast' in names and 'haze-blast' not in names, names
    sc = [c for c in s.calls if c[0] == 'blast-scorch']
    assert sc and abs(sc[0][2] - floor) < 1, (sc, floor)


def test_broken_cart_and_volatile_elite_warn_with_baked_sheets():
    import enemy
    import enemy_kinds
    room, p = F.make_player('boss_arena', (10, 17))
    with Spawns() as s:
        cb = enemy_kinds.CartBlast(p.x + 600, p.y + 35, p, config.ENEMY_STATS['cart'], floor_y=p.y)
        game_world.add_object(cb, game_world.LAYER_EFFECT)
        for _ in range(int(enemy_kinds.CART_DEATH_DELAY * 60) + 2):
            cb.update(1 / 60)
    assert s.names()[0] == 'blast-warn-cart' and 'cart-blast' in s.names(), s.names()
    with Spawns() as s:
        eb = enemy.EliteBurst(p.x + 600, p.y + 50, p, floor_y=p.y)
        game_world.add_object(eb, game_world.LAYER_EFFECT)
        for _ in range(int(config.ELITE_BURST_DELAY * 60) + 2):
            eb.update(1 / 60)
    names = s.names()
    assert names[0] == 'blast-warn-volatile' and 'volatile-blast' in names and 'haze-blast' not in names, names
    assert 'blast-scorch' in names, names


def test_floating_volatile_elite_does_not_scorch_thin_air():
    import enemy
    room, p = F.make_player('boss_arena', (10, 17))
    with Spawns() as s:
        eb = enemy.EliteBurst(p.x + 600, p.y + 400, p, floor_y=None)
        game_world.add_object(eb, game_world.LAYER_EFFECT)
        for _ in range(int(config.ELITE_BURST_DELAY * 60) + 2):
            eb.update(1 / 60)
    assert 'volatile-blast' in s.names() and 'blast-scorch' not in s.names(), s.names()


def test_blur_is_skipped_with_reduce_flash():
    import enemy_fx
    import postfx
    pulses = []
    orig = postfx.pulse
    postfx.pulse = lambda *a, **k: pulses.append(a)
    saved = options.reduce_flash
    try:
        for flag, want in ((False, 1), (True, 0)):
            game_world.clear()
            effects.reset()
            pulses.clear()
            options.reduce_flash = flag
            enemy_fx.heavy_blur(400, 300, (255, 150, 60))
            smears = [o for layer in game_world.world for o in layer if isinstance(o, effects.BlurSmear)]
            assert len(smears) == want and len(pulses) == want, (flag, len(smears), len(pulses))
    finally:
        options.reduce_flash = saved
        postfx.pulse = orig


if __name__ == '__main__':
    passed = failed = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn()
                passed += 1
                print('통과', name)
            except Exception as e:  # noqa: BLE001
                failed += 1
                print('실패', name, type(e).__name__, e)
    print(f'{passed}개 통과, 실패 {failed}')
    sys.exit(1 if failed else 0)
