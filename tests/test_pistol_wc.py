"""W-C 쌍권총 개편 (2026-11-29 사용자 요청). 창 없이: python tests/test_pistol_wc.py

- 조준: 총알은 총구에서 마우스(조준점) 쪽으로 나간다. 카메라가 어디 있든, 어느 각도든 (예전: 몸 가운데->마우스 방향을
  총구에서 평행하게 쏘아 옆 겨눔이면 총알이 조준점보다 46px 위로 지나갔다).
- 장전: 탄창 14발(방아쇠 한 번 = 한 발). 다 쓰면 저절로 장전, 장전 키(기본 R, 패드 십자 아래가 아닌 별도 버튼)로 언제든.
  저스트 대시(완벽 회피)면 장전이 바로 끝난다. 증강 '대시 장전'이 있으면 아무 대시로도 바로 끝난다.
- 2차 강화: 화면 끝까지 매우 빠르게 꿰뚫는 한 발 + 총구 블러 + 흔들림.
- 궁극기: 제자리에서 마우스 쪽으로 난사, 쏠 때마다 총구 블러, 탄은 에너지 기 탄(시트 bullet-ki).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import camera  # noqa: E402
import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import mutations as mu  # noqa: E402
import test_combat as tc  # noqa: E402


def _effects(name):
    return [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == name]


def _bullets():
    return _effects('Bullet')


def _armed(gauge=35, *mids):
    room, p = tc.make_world(600.0)
    p.give_weapon('pistol')
    tc.set_gauge(p, gauge)
    for m in mids:
        mu.give(p, m)
    return room, p


def _shoot(p):
    p.weapon.cooldown = 0
    return p.weapon.try_attack()


def _angle_between(ax, ay, bx, by):
    d = math.degrees(math.atan2(ay, ax) - math.atan2(by, bx))
    return abs((d + 180) % 360 - 180)


# ----- 조준 -----
def test_bullet_flies_from_the_muzzle_to_the_cursor_at_any_angle_and_camera():
    for cam in ((0.0, 0.0), (137.0, 61.0), (-40.0, 222.0)):
        for deg in (0, 15, 30, 50, 75, 100, 135, 170, 185, -20, -45, -70, -110, -160):
            room, p = _armed()
            camera.x, camera.y = cam
            cx, cy = p.center
            wx, wy = cx + math.cos(math.radians(deg)) * 380, cy + math.sin(math.radians(deg)) * 380
            p.mouse_screen = camera.to_screen(wx, wy)               # 화면 좌표 마우스 -> 카메라를 거쳐 월드로
            p._sync_mouse()
            assert _shoot(p)
            (b,) = _bullets()
            want = (p.mouse_x - b.x, p.mouse_y - b.y)
            assert _angle_between(b.dx, b.dy, *want) < 1.0, (cam, deg, (b.dx, b.dy), want)
    camera.x = camera.y = 0.0


def test_both_guns_aim_at_the_cursor():
    room, p = _armed()
    p.mouse_x, p.mouse_y = p.x + 300, p.center[1] - 20
    for _ in range(2):                                              # 앞손·뒷손 번갈아
        game_world.clear()
        game_world.add_object(p, game_world.LAYER_PLAYER)
        assert _shoot(p)
        (b,) = _bullets()
        assert _angle_between(b.dx, b.dy, p.mouse_x - b.x, p.mouse_y - b.y) < 1.0


def test_cursor_on_top_of_the_gun_falls_back_to_body_aim():
    room, p = _armed()
    mx, my = p.pistol_muzzle()
    p.mouse_x, p.mouse_y = mx + 3, my - 2                           # 총구에 거의 겹친다: 방향이 튀지 않게 몸 기준
    assert _shoot(p)
    (b,) = _bullets()
    ax, ay = p.aim_vector()
    assert _angle_between(b.dx, b.dy, ax, ay) < 1.0


def test_aimed_shot_hits_a_small_enemy_level_with_the_cursor():
    room, p = _armed()
    e = tc.freeze(tc.add_enemy('hound', p.x + 420, room, p))
    e.hp = e.max_hp = 999
    p.mouse_x, p.mouse_y = e.center
    assert _shoot(p)
    tc.step(20)
    assert e.hp < e.max_hp                                          # 조준점에 있는 낮은 적이 맞는다 (예전에는 머리 위로 지나갔다)


# ----- 장전 -----
def test_magazine_holds_fourteen_then_reloads_by_itself():
    room, p = _armed()
    w = p.weapon
    assert config.PISTOL_MAG == 14 and w.ammo == 14
    for i in range(14):
        assert _shoot(p), i
    assert w.ammo == 0 and w.reloading
    assert not _shoot(p)                                            # 빈 탄창: 쏘지 못한다
    tc.step(int(config.PISTOL_RELOAD * 60) - 6)
    assert w.reloading and not _shoot(p)
    tc.step(10)
    assert not w.reloading and w.ammo == config.PISTOL_MAG
    assert _shoot(p)


def test_zone_volley_still_costs_one_round():
    room, p = _armed(95)                                            # 위험 구간 3발 부채꼴도 탄은 하나
    assert _shoot(p)
    assert len(_bullets()) == 3 and p.weapon.ammo == config.PISTOL_MAG - 1


def test_reload_key_starts_a_reload_any_time():
    import keybinds
    import sdl2
    assert keybinds.DEFAULTS['reload'][0] == sdl2.SDLK_r
    room, p = _armed()
    w = p.weapon
    assert not p.request_reload()                                   # 가득 찼으면 장전하지 않는다
    for _ in range(3):
        _shoot(p)
    assert p.request_reload() and w.reloading
    assert not _shoot(p)                                            # 장전하는 동안 쏘지 못한다
    tc.step(int(config.PISTOL_RELOAD * 60) + 4)
    assert w.ammo == config.PISTOL_MAG and not w.reloading


def test_reload_key_through_keyboard_event_and_gamepad():
    import gamepad
    import keybinds
    import pause_mode
    import sdl2
    room, p = _armed()
    for _ in range(2):
        _shoot(p)

    class Ev:
        type, key = sdl2.SDL_KEYDOWN, sdl2.SDLK_r
    p.handle_event(Ev())
    assert p.weapon.reloading
    room, p = _armed()
    _shoot(p)
    button = next(b for b, a in gamepad.PLAY_BUTTONS.items() if a == 'reload')
    t = gamepad.Translator()
    acts = t.play(gamepad.PadState({button}, 0, 0, 0, 0), 1 / 60)
    gamepad.apply_play(p, acts, (0, 0))
    assert p.weapon.reloading
    assert any('장전' in d for _k, d in pause_mode.controls())
    assert any('장전' in d for _k, d in pause_mode.pad_controls())
    assert keybinds.NAMES['reload']


def test_other_weapons_ignore_the_reload_key():
    room, p = tc.make_world(600.0)
    assert p.weapon.weapon_id == 'pipe' and not p.request_reload()


def test_just_dash_finishes_the_reload():
    room, p = _armed()
    w = p.weapon
    for _ in range(14):
        _shoot(p)
    assert w.reloading
    p.request_dash()
    tc.step(1)
    assert w.reloading                                              # 그냥 대시로는 끝나지 않는다
    assert p.try_just_dash()
    assert not w.reloading and w.ammo == config.PISTOL_MAG


def test_plain_dash_reload_needs_the_augment():
    assert mu.MUTATIONS['dshot_reload']['family'] == 'pistol_dash'
    room, p = _armed(35, 'dshot_reload')
    w = p.weapon
    for _ in range(5):
        _shoot(p)
    assert p.request_reload() and w.reloading
    p.request_dash()
    tc.step(2)
    assert not w.reloading and w.ammo == config.PISTOL_MAG


def test_enhanced_shot_and_ultimate_do_not_need_rounds():
    room, p = _armed(65)
    w = p.weapon
    for _ in range(14):
        _shoot(p)
    assert w.ammo == 0
    assert p.request_enhance()
    assert _shoot(p)                                                # E 강화 한 발은 게이지로 쏜다 (탄과 따로)
    assert any(b.big for b in _bullets())


# ----- 2차 강화 -----
def test_second_stage_shot_is_a_very_fast_piercing_round_to_the_screen_edge():
    room, p = _armed(90)
    assert p.request_enhance() and p.request_enhance()
    effects.trauma = 0.0
    assert _shoot(p)
    (b,) = [b for b in _bullets() if b.big]
    assert b.rail and b.pierce
    assert b.speed >= 4 * config.PISTOL_SPEED and b.reach >= config.SCREEN_W
    assert effects.trauma >= 0.3                                    # 쏠 때 흔들림
    assert _effects('BlurSmear')                                    # 총구 블러
    assert _effects('RailTrail')


def test_rail_round_does_not_skip_enemies_between_frames():
    room, p = _armed(90)
    foes = []
    for gap in (200, 330, 470, 700):
        e = tc.freeze(tc.add_enemy('hound', p.x + gap, room, p))
        e.hp = e.max_hp = 9999
        foes.append(e)
    assert p.request_enhance() and p.request_enhance()
    p.mouse_x, p.mouse_y = p.x + 1400, foes[0].center[1]             # 멀리, 적들과 같은 높이
    assert _shoot(p)
    for _ in range(30):
        effects.hit_stop_left = 0.0
        tc.step(1)
    assert all(e.hp < e.max_hp for e in foes)                       # 한 프레임에 200px 넘게 가도 사이의 적을 모두 꿰뚫는다


def test_first_stage_shot_stays_the_old_big_round():
    room, p = _armed(65)
    assert p.request_enhance()
    assert _shoot(p)
    (b,) = [b for b in _bullets() if b.big]
    assert not b.rail


# ----- 타격감 -----
def test_every_shot_kicks_camera_and_body_and_drops_a_casing():
    room, p = _armed()
    effects.reset()
    p.mouse_x, p.mouse_y = p.x + 400, p.center[1]
    assert _shoot(p)
    kx, ky = effects.kick_offset()
    assert kx < 0                                                   # 오른쪽으로 쏘면 화면이 반동으로 왼쪽으로 밀린다
    assert p.weapon.kick_px < 0                                     # 몸(그림)이 반동으로 뒤로 살짝
    assert _effects('ShellCasing')
    tc.step(10)
    assert p.weapon.kick_px == 0


# ----- 궁극기 -----
def _cast(gaps, aim=(400, 0)):
    sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
    import test_ultimate as tu
    room, p, foes = tu.stacked(90, 3, gaps, player_x=1300.0)
    tu.give(p, 'pistol')
    p.mouse_x, p.mouse_y = p.x + aim[0], p.center[1] + aim[1]
    assert p.request_attack() and tu.ultimates()
    return tu, room, p, foes, tu.ultimates()[0]


def test_ultimate_sprays_toward_the_cursor_and_stays_in_place():
    tu, room, p, (a, b, behind), u = _cast([180, 520, -400])
    x0, y0 = p.x, p.y
    p.right = True                                                  # 걸으려 해도 제자리
    bolts, blurs = set(), [0]

    def watch():
        for o in _effects('KiBolt'):
            bolts.add(id(o))
            assert o.dx > 0.9                                       # 마우스 쪽(오른쪽)으로
        blurs[0] = max(blurs[0], len(_effects('BlurSmear')))
    tu.run_out_ultimate(each=watch)
    assert u.shots == config.PISTOL_ULT_SHOTS and bolts
    assert blurs[0] >= 1
    assert abs(p.x - x0) < 4 and abs(p.y - y0) < 4                  # 제자리
    assert abs((a.max_hp - a.hp) - tu.budget(p)) < 1e-3             # 줄 위의 적은 궁극기 피해 합 그대로
    assert abs((b.max_hp - b.hp) - tu.budget(p)) < 1e-3
    assert behind.hp == behind.max_hp                               # 등 뒤는 맞지 않는다 (예전 록온과 다르다)


def test_ultimate_follows_the_cursor_while_spraying():
    tu, room, p, (a, back), u = _cast([300, -320])
    seen = []

    def watch():
        if u.time > 0.45:
            p.mouse_x, p.mouse_y = p.x - 500, p.center[1] + 330     # 도중에 왼쪽 위로 돌린다
        for o in _effects('KiBolt'):
            seen.append((o.dx, o.dy))
    tu.run_out_ultimate(each=watch)
    assert max(dy for _dx, dy in seen) > 0.4 and min(dx for dx, _dy in seen) < -0.6   # 돌린 쪽으로 쏜 탄이 있다
    assert a.hp < a.max_hp                                          # 처음 겨눈 오른쪽 적도 맞았다


def test_ki_bolt_sheet_exists_with_32_directions():
    import json
    path = os.path.join(HERE, '..', 'assets', 'effects', 'bullet-ki.json')
    info = json.load(open(path, encoding='utf-8'))
    assert info['directions'] == 32 and info.get('loop')


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
