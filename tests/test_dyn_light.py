"""L2 움직이는 빛 (2026-12-09): 주인공 둘레 빛 웅덩이와 무거운 기술의 번쩍임이 맵(바닥·벽·배경)을 밝힌다.
창 없이: python tests/test_dyn_light.py

사용자(12/9): "주인공 주변이나 스킬 이펙트로 인한 광원 효과도 맵에 잘 나타나지?" -> 지금은 이펙트 그림만 빛나고 맵은 그대로였다.
- 웅덩이: 게이지 구간을 따라 색·크기가 바뀐다(페이드 작고 흐릿, 보통 옅은 청록, 각성 더 크게, 위험 그 구간 색, 강화 단계마다 한 단계씩).
  색은 지금 오라·휘두르기 시트의 색이나 config에 있던 색만 쓴다(새 색을 만들지 않는다).
- 번쩍임: 무거운 순간(땅 강타·처치·폭발·오버로드·궁극기 마무리·보스 큰 착탄)에만. 기본 공격에는 없다. 동시에 최대 MAX_FLASHES개.
- 번쩍임 줄이기면 번쩍임은 끄고 웅덩이의 일렁임만 줄인다.
- config.DYN_LIGHT = False면 그리기 기록이 빛 훅이 없을 때와 같다.
- 층: 타일 방은 타일·전경 다음, 적·주인공 앞. 구운 방은 빛 지도(곱하기) 다음.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import light  # noqa: E402
import options  # noqa: E402
import test_combat as tc  # noqa: E402


class G:
    """게이지 흉내: zone·enhanced·enhance_level만."""

    def __init__(self, zone='NORMAL', enhanced=False, level=1):
        self.zone, self.enhanced, self.enhance_level = zone, enhanced, level


def _sheet_colors(name):
    path = os.path.join(ROOT, 'assets', 'effects', f'{name}.png')
    if not os.path.exists(path):
        return set()
    a = np.asarray(Image.open(path).convert('RGBA')).reshape(-1, 4)
    return {tuple(int(v) for v in px[:3]) for px in a[a[:, 3] > 0]}


# ----- 1. 웅덩이: 구간별 색·크기 -----
def test_pool_spec_follows_gauge_zone():
    fade, awake, crit = (light.pool_spec(G(z)) for z in ('FADE', 'AWAKE', 'CRITICAL'))
    e1, e2, e3 = (light.pool_spec(G('NORMAL', True, k)) for k in (1, 2, 3))
    assert light.pool_spec(G('DEAD')) is None
    # 크기 단계: 페이드가 가장 작고, 각성은 더 크고, 강화는 단계마다 한 단계씩 커진다
    assert fade.step < awake.step
    assert crit.step >= awake.step
    assert e1.step < e2.step < e3.step and e1.step > fade.step
    assert e3.step == len(light.POOL_SIZES) - 1
    # 세기: 페이드는 흐릿하다
    assert fade.alpha < awake.alpha
    # 구간마다 다른 색
    assert len({fade.color, awake.color, crit.color, e1.color, e2.color, e3.color}) == 6


# ----- K4 (12/09 사용자 "주인공 오라가 안나올 때 주변에 광원 효과는 안나오도록 수정") -----
def test_no_aura_no_pool():
    """오라가 그려지지 않는 상태(보통 구간, 기절 아닌 오버로드 순간)에서는 웅덩이도 없다."""
    assert effects.aura_names('NORMAL') == []
    assert light.pool_spec(G('NORMAL')) is None
    assert light.pool_spec(G('OVERLOAD')) is None


def test_aura_states_keep_the_l2_pool():
    """오라가 있는 상태의 웅덩이는 L2 그대로 (크기 단계·색·세기)."""
    S = light.PoolSpec
    assert light.pool_spec(G('FADE')) == S(0, light.ZONE_COLOR['FADE'], light.ZONE_ALPHA['FADE'])
    assert light.pool_spec(G('AWAKE')) == S(2, light.ZONE_COLOR['AWAKE'], light.ZONE_ALPHA['AWAKE'])
    assert light.pool_spec(G('CRITICAL')) == S(2, light.ZONE_COLOR['CRITICAL'], light.ZONE_ALPHA['CRITICAL'])
    for k in (1, 2, 3):
        assert light.pool_spec(G('NORMAL', True, k)) == S(light.ENHANCED_STEP[k], light.ENHANCED_COLOR[k], light.ENHANCED_ALPHA[k])
    assert light.pool_spec(G('OVERLOAD'), stunned=True) == S(2, light.ZONE_COLOR['CRITICAL'], light.ZONE_ALPHA['CRITICAL'])


def test_pool_and_aura_come_from_one_rule():
    """웅덩이가 있는가 = 오라가 그려지는가. 두 조건이 같은 함수(effects.aura_names)에서 나와 어긋나지 않는다."""
    for zone in ('FADE', 'NORMAL', 'AWAKE', 'CRITICAL', 'OVERLOAD'):
        for enh in (False, True):
            for lv in (1, 2, 3):
                for stunned in (False, True):
                    aura = effects.aura_names(zone, enh, stunned, lv)
                    assert (light.pool_spec(G(zone, enh, lv), stunned) is not None) == bool(aura), (zone, enh, lv, stunned)


def test_player_aura_names_match_what_draw_uses():
    """Player.aura_names()가 draw·draw_glow·웅덩이가 함께 쓰는 한 곳. 죽으면 없다."""
    room, p = tc.make_world()
    for value in (10, 30, 70, 95):
        p.gauge.value = value
        p.gauge.zone = p.gauge._zone_of(value)
        assert p.aura_names() == effects.aura_names(p.gauge.zone, p.gauge.enhanced, p.stunned, p.gauge.enhance_level)
    p.state = 'DEAD'
    assert p.aura_names() == []


def _pool_alpha_log(p, room, frames, dt=1 / 60):
    """draw_pool을 frames번(사이에 light.update) 부르며 웅덩이를 그린 세기를 모은다 (그리지 않았으면 0)."""
    import assets
    got = []
    old = assets.draw_clip_added, assets.image

    class Img:
        w, h = 100, 60
    assets.image = lambda path: Img()
    try:
        for _ in range(frames):
            seen = []
            assets.draw_clip_added = lambda img, l, b, w, h, x, y, f, s, a=1.0, c=None: seen.append(a)
            light.draw_pool(p, room)
            got.append(seen[0] if seen else 0.0)
            light.update(dt)
    finally:
        assets.draw_clip_added, assets.image = old
    return got


def test_pool_fades_in_and_out_with_the_aura():
    """오라가 켜지고 꺼질 때 빛이 툭 끊기지 않는다: POOL_FADE초 동안 0과 제 세기 사이를 잇는다(그 사이 세기는 L2 값을 넘지 않는다)."""
    room, p = tc.make_world()
    light.reset_pool()
    p.gauge.value = 70
    p.gauge.zone = p.gauge._zone_of(70)                     # 각성: 오라 있음
    n = int(light.POOL_FADE * 60) + 4
    on = _pool_alpha_log(p, room, n)
    full = light.ZONE_ALPHA['AWAKE'] * light._gain(room) * (1 + light.BREATH)
    assert 0 < on[1] < on[-1] and max(on) <= full + 1e-6
    assert all(b >= a - 0.02 for a, b in zip(on, on[1:]))  # 차오른다 (일렁임 폭 안에서)
    p.gauge.value = 30
    p.gauge.zone = p.gauge._zone_of(30)                     # 보통: 오라 없음 -> 남은 빛이 짧게 사그라든다
    off = _pool_alpha_log(p, room, n)
    assert off[0] > 0 and off[-1] == 0.0
    assert all(b <= a + 0.02 for a, b in zip(off, off[1:]))
    light.reset_pool()
    assert _pool_alpha_log(p, room, 3) == [0.0, 0.0, 0.0]   # 처음부터 오라가 없으면 그리지 않는다


def test_pool_colors_are_existing_zone_colors():
    """새 색을 만들지 않는다: 그 구간의 오라·휘두르기 시트에 있는 색이거나 config에 이미 있던 구간 색."""
    sheets = {'FADE': ('aura-fade', 'pipe-slash-fade'), 'AWAKE': ('aura-awake', 'pipe-slash-awake'),
              'CRITICAL': ('aura-critical', 'pipe-slash-critical')}
    for zone, names in sheets.items():
        allowed = set().union(*(_sheet_colors(n) for n in names)) | {config.ZONE_GLOW.get(zone)}
        assert light.pool_spec(G(zone)).color in allowed, zone
    for k, name in ((1, 'aura-enhanced'), (2, 'aura-enhanced2'), (3, 'aura-enhanced3')):
        allowed = _sheet_colors(name) | {config.ENHANCE_LEVEL_COLOR[k]}
        assert light.pool_spec(G('NORMAL', True, k)).color in allowed, k


def test_stunned_overload_uses_critical_color():
    assert light.pool_spec(G('OVERLOAD'), stunned=True).color == light.pool_spec(G('CRITICAL')).color


def test_pool_sheets_are_soft_wide_and_fade_to_zero():
    """원반처럼 보이면 실패: 가장자리는 0, 판판한 꼭대기가 없고, 가로로 넓고, 발밑이 가장 밝다."""
    for step in range(len(light.POOL_SIZES)):
        path = os.path.join(ROOT, 'assets', light.pool_path(step))
        a = np.asarray(Image.open(path).convert('RGBA'))[:, :, 3].astype(float)
        h, w = a.shape
        assert w * 2 == light.POOL_SIZES[step], step                       # 절반 크기로 구워 2배로 그린다
        assert w > h * 1.4, step                                           # 가로로 넓다
        assert a[0].max() == 0 and a[-1].max() == 0 and a[:, 0].max() == 0 and a[:, -1].max() == 0, step
        assert (a >= a.max() - 2).mean() < 0.01, step                      # 판판한 원반이 아니다
        assert len(np.unique(a)) > 120, step                               # 부드러운 기울기
        fy = h - 1 - light.POOL_FOOT[step] // 2                            # 발 높이 (그림 위가 0)
        peak_row = int(np.argmax(a.max(axis=1)))
        assert abs(peak_row - fy) <= max(3, h * 0.04), (step, peak_row, fy)   # 발밑이 가장 밝다 (발 위 몇 px 안)


def test_flash_sheets_exist_in_three_sizes():
    for r in light.FLASH_RADII:
        assert 400 <= r <= 700
        a = np.asarray(Image.open(os.path.join(ROOT, 'assets', light.flash_path(r))).convert('RGBA'))[:, :, 3]
        assert a.shape[1] * 2 == r * 2 and a[0].max() == 0 and a[:, 0].max() == 0


# ----- 2. 번쩍임 -----
def _fresh():
    tc.make_world()
    light.clear()


def test_flash_moments_are_hooked():
    _fresh()
    effects.ground_slam(500, 200, power=1.5, color=(255, 200, 140))
    assert len(light.flashes) == 1
    light.clear()
    effects.spawn_kill(500, 300, 1, 0, (255, 255, 255))
    assert len(light.flashes) == 1
    for name in ('haze-blast', 'ult-nova-pipe', 'ult-nova-gauntlet', 'crasher-crash', 'crasher-slam-3'):
        light.clear()
        effects.spawn(name, 600, 300)
        assert len(light.flashes) == 1, name
        f = light.flashes[0]
        assert 400 <= f.radius <= 700 and 0.1 <= f.life <= 0.25, name


def test_overload_pop_flashes():
    room, p = tc.make_world()
    light.clear()
    pop = effects.OverloadPop(p)
    game_world.add_object(pop, game_world.LAYER_EFFECT)
    assert light.flashes == []                                             # 모이는 동안은 없다
    for _ in range(200):
        pop.update(1 / 60)
        if pop.popped:
            break
    assert pop.popped and len(light.flashes) == 1 and light.flashes[0].radius == max(light.FLASH_RADII)


def test_light_moments_do_not_flash():
    """가벼운 기본 공격(죽지 않는 적을 때림)·작은 섬광·휘두르기 시트에는 번쩍임이 없다."""
    room, p = tc.make_world()
    e = tc.freeze(tc.add_enemy('slum', p.x + 110, room, p))
    e.hp = e.max_hp = 10000
    light.clear()
    for _ in range(3):
        effects.hit_stop_left = 0.0
        p.request_attack()
        tc.step(20)
    assert e.hp < e.max_hp
    assert light.flashes == []
    effects.spawn_flare(500, 300, (255, 255, 255), small=True)
    effects.spawn('pipe-slash', 500, 300)
    effects.spawn('hit-normal', 500, 300)
    effects.spawn('dust-land', 500, 300)
    assert light.flashes == []


def test_flash_cap_and_merge():
    light.clear()
    for i in range(12):
        light.flash(100 + i * 300, 300, 550, (255, 255, 255), 0.2)
    assert len(light.flashes) == light.MAX_FLASHES == 6
    light.clear()
    light.flash(500, 300, 400, (255, 0, 0), 0.15)                          # 같은 자리 같은 순간에 두 번: 하나로 합친다
    light.flash(520, 310, 700, (255, 0, 0), 0.2)
    assert len(light.flashes) == 1 and light.flashes[0].radius == 700


def test_flash_fades_and_disappears():
    light.clear()
    light.flash(500, 300, 550, (255, 255, 255), 0.2)
    k0 = light.flashes[0].strength()
    light.update(0.1)
    assert 0 < light.flashes[0].strength() < k0
    light.update(0.11)
    assert light.flashes == []


def test_reduce_flash_turns_flashes_off_and_calms_the_pool():
    old = options.reduce_flash
    try:
        options.reduce_flash = True
        light.clear()
        light.flash(500, 300, 550, (255, 255, 255), 0.2)
        effects.ground_slam(500, 200, power=1.5)
        assert light.flashes == []
        calm = max(abs(light.breath(t * 0.05) - 1) for t in range(400))
        options.reduce_flash = False
        full = max(abs(light.breath(t * 0.05) - 1) for t in range(400))
        assert 0 < calm < full * 0.5 and full <= 0.16                     # 소품 빛 번짐의 일렁임(±15%)과 같은 정도
    finally:
        options.reduce_flash = old


def test_dyn_light_off_is_a_no_op():
    old = config.DYN_LIGHT
    try:
        config.DYN_LIGHT = False
        light.clear()
        light.flash(500, 300, 550, (255, 255, 255), 0.2)
        effects.spawn_kill(500, 300, 1, 0, (255, 255, 255))
        assert light.flashes == []
    finally:
        config.DYN_LIGHT = old
    assert config.DYN_LIGHT is True


# ----- 3. 그리기 순서와 기록 -----
def _render_log(dyn, hook=True, baked=False):
    """방 하나를 세계 층까지 그린 호출 기록. hook=False면 빛 훅을 아예 뺀 것(L2 전과 같은 그림)."""
    import atmosphere
    import camera
    import play_mode
    from test_baked_room import TEMPLATE, THEME, _recorder
    import room as R
    old = config.DYN_LIGHT, config.ROOM_ART
    saved = play_mode.room, play_mode.player, light.draw_world
    try:
        config.DYN_LIGHT = dyn
        config.ROOM_ART = 'baked' if baked else 'tiles'
        room, p = tc.make_world()
        r = R.Room.load(TEMPLATE, {'L', 'R'}, False, THEME)
        p.room = r
        atmosphere.active = None
        camera.x, camera.y = 0, 0
        light.clear()
        light.time = 0.0
        p.gauge.value = 70                                   # K4: 웅덩이는 오라가 있을 때만 -> 각성 구간, 이미 켜져 있던 것으로
        p.gauge.zone = p.gauge._zone_of(70)
        light._pool.update(level=1.0, spec=None, at=None)
        light.flash(p.x, p.y, 550, (255, 200, 140), 0.2)
        play_mode.room, play_mode.player = r, p
        if not hook:
            light.draw_world = lambda *a, **k: None
        with _recorder() as rec:
            for layer in range(game_world.LAYER_UI):
                rec.log.append(('layer', layer))
                play_mode._apply_shake(layer)
                if layer == game_world.LAYER_TILES:
                    r.draw()
        return rec.log
    finally:
        config.DYN_LIGHT, config.ROOM_ART = old
        play_mode.room, play_mode.player, light.draw_world = saved


def _light_rows(log):
    return [i for i, e in enumerate(log) if len(e) > 1 and isinstance(e[1], str) and e[1].startswith('light/') and
            (e[1].startswith('light/pool_') or e[1].startswith('light/flash_'))]


def test_dyn_light_off_draws_exactly_like_before():
    assert _render_log(False) == _render_log(False, hook=False)
    assert _render_log(False, baked=True) == _render_log(False, hook=False, baked=True)


def test_pool_and_flash_draw_after_tiles_before_characters():
    log = _render_log(True)
    rows = _light_rows(log)
    assert rows, '빛이 그려지지 않았다'
    paths = [log[i][1] for i in rows]
    assert any(p.startswith('light/pool_') for p in paths) and any(p.startswith('light/flash_') for p in paths)
    assert all(log[i][0] == 'draw_clip_added' for i in rows)               # 더하기 섞기, 구운 시트를 정수 배로
    assert all(log[i][9] == 2 for i in rows)                               # scale 2 (절반 크기 시트)
    enemy_at = log.index(('layer', game_world.LAYER_ENEMY))
    player_at = log.index(('layer', game_world.LAYER_PLAYER))
    assert all(enemy_at < i < player_at for i in rows)
    fg = [i for i, e in enumerate(log) if len(e) > 1 and isinstance(e[1], str) and e[1].startswith('backgrounds/fg_')]
    assert all(i < rows[0] for i in fg)                                    # 전경 다음
    # 켰을 때와 뺐을 때의 차이는 빛 줄뿐
    off = _render_log(True, hook=False)
    assert [e for i, e in enumerate(log) if i not in set(rows)] == off


def test_baked_room_adds_light_like_tiles():
    """M2(2026-12-10): 구운 방의 빛 지도(곱하기)를 뺐으므로 구운 방도 타일 방처럼 적 층 앞에서 더한다."""
    log = _render_log(True, baked=True)
    rows = _light_rows(log)
    assert rows and not any(e[0] == 'draw_image_mod' for e in log)
    enemy_at = log.index(('layer', game_world.LAYER_ENEMY))
    player_at = log.index(('layer', game_world.LAYER_PLAYER))
    assert all(enemy_at < i < player_at for i in rows)


def test_hook_ignores_players_without_gauge():
    import play_mode

    class P:
        def draw_glow(self):
            pass
    light.draw_world(game_world.LAYER_ENEMY, None, None)
    light.draw_world(game_world.LAYER_ENEMY, None, P())


def test_room_change_clears_flashes():
    light.clear()
    light.note_room('a')
    light.flash(500, 300, 550, (255, 255, 255), 0.2)
    light.update(1 / 60)
    light.flash(900, 300, 550, (255, 255, 255), 0.2)                     # 새 방의 첫 프레임에 생긴 것은 남는다
    light.note_room('b')
    assert len(light.flashes) == 1 and light.flashes[0].x == 900


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
        print('통과', t.__name__)
    print(f'{len(tests)}개 통과')
