"""움직이는 빛 (L2, 2026-12-09): 주인공 둘레의 빛 웅덩이와 무거운 기술이 터질 때의 번쩍임이 맵(바닥·벽·배경)을 밝힌다.

사용자(12/9): "주인공 주변이나 스킬 이펙트로 인한 광원 효과도 맵에 잘 나타나지?" 그 전에는 이펙트 그림만 빛나고 맵은 그대로였다.
pico2d에는 셰이더가 없어 그림자·방향 계산은 하지 않는다. 미리 구운 빛 그림(assets/light/pool_*, flash_*, tools/make_dyn_light.py)을
색을 곱해 더하기로 겹친다. 시트는 절반 크기로 구워 정수 2배로 그린다(실행 중 확대·축소·회전·흐림 계산 없음, 크기는 몇 단계 중에서 고른다).

- 웅덩이: 게이지 구간을 따라 색·크기가 바뀐다. 색은 그 구간의 오라·휘두르기 시트 색(새 색을 만들지 않는다). 숨 쉬듯 아주 조금 일렁인다.
  K4 (12/09 사용자 "주인공 오라가 안나올 때 주변에 광원 효과는 안나오도록 수정"): 주인공 오라가 그려질 때만 있다(보통 구간에는 없다).
  있는가 없는가는 오라와 같은 함수 effects.aura_names가 정한다. 켜지고 꺼질 때 POOL_FADE초 동안 세기를 잇는다.
- 번쩍임: 땅 강타·처치·폭발·오버로드·궁극기 마무리·보스 큰 착탄에서만 (effects.py의 공통 함수가 부른다). 기본 공격에는 없다.
  동시에 MAX_FLASHES개까지, 같은 자리에서 같은 순간에 겹치면 하나로 합친다. 번쩍임 줄이기면 켜지 않는다.
- 층: 타일 방은 타일·전경 다음, 적·주인공 앞(캐릭터와 이펙트를 뿌옇게 덮지 않는다).
  구운 방(ROOM_ART='baked')은 빛 지도(곱하기)로 어두워진 뒤에 더해야 보이므로 빛 지도 다음.
- config.DYN_LIGHT = False면 아무것도 하지 않는다 (그리기 기록이 L2 전과 같다, tests/test_dyn_light.py).
"""
import math
from collections import namedtuple

import assets
import config
import options

# ----- 웅덩이 -----
# 크기 단계: 구운 너비(화면 px). 페이드 0 · 보통 1 · 각성/위험/강화1 2 · 강화2 3 · 강화3 4
POOL_SIZES = (480, 640, 800, 960, 1120)
POOL_UP = 0.55               # 발 위로 뻗는 높이 (반너비 비율): 옆 벽이 머리 높이까지 빛을 받는다
POOL_DOWN = 0.38             # 발 아래로 (바닥 윗면이 받는 빛)
POOL_FOOT = tuple(int(round(w / 2 * POOL_DOWN / 2)) * 2 for w in POOL_SIZES)   # 시트 아래 끝에서 발까지 (화면 px, 짝수)
ZONE_STEP = {'FADE': 0, 'NORMAL': 1, 'AWAKE': 2, 'CRITICAL': 2, 'OVERLOAD': 2}
ENHANCED_STEP = {1: 2, 2: 3, 3: 4}
# 색: 오라·휘두르기 시트에 있는 그 구간의 색 (tests/test_dyn_light.py가 시트에서 찾는다)
ZONE_COLOR = {'FADE': (168, 101, 127),      # pipe-slash-fade
              'NORMAL': (46, 230, 214),     # pipe-slash (옅은 청록)
              'AWAKE': (63, 214, 164),      # aura-awake
              'CRITICAL': (236, 58, 72)}    # aura-critical·pipe-slash-critical
ENHANCED_COLOR = {1: (164, 107, 255),       # aura-enhanced
                  2: (255, 206, 92),        # config.ENHANCE_LEVEL_COLOR[2]
                  3: (255, 96, 110)}        # config.ENHANCE_LEVEL_COLOR[3]
# 세기 (더할 때의 투명도). 페이드는 흐릿하게
ZONE_ALPHA = {'FADE': 0.22, 'NORMAL': 0.4, 'AWAKE': 0.46, 'CRITICAL': 0.46, 'OVERLOAD': 0.46}
ENHANCED_ALPHA = {1: 0.46, 2: 0.5, 3: 0.54}
# 방 테마마다 세기 배율: 밝은 방(공장·황금방)은 하얗게 뜨지 않게 낮추고 어두운 방(슬럼·탑)은 "주인공이 빛을 낸다"가 읽히게
THEME_GAIN = {'cell': 1.0, 'haze': 1.0, 'boss': 0.9, 'foundry': 0.7, 'hideout': 0.75, 'gold': 0.6, 'shop': 0.8}
BAKED_GAIN = 0.8             # 구운 방은 빛 지도로 어두워진 뒤에 더한다. 캐릭터 위에도 얹히므로 조금 낮게
BREATH = 0.1                 # 일렁임 폭 (소품 빛 번짐 atmosphere._flicker의 ±15%와 같은 정도, 더 느리게)
BREATH_CALM = 0.035          # 번쩍임 줄이기
POOL_FADE = 0.18             # K4: 오라가 켜지고 꺼질 때 웅덩이 세기가 0과 제 세기 사이를 잇는 시간(초)

PoolSpec = namedtuple('PoolSpec', 'step color alpha')

# ----- 번쩍임 -----
FLASH_RADII = (400, 550, 700)          # 구운 반지름 (화면 px). 시트는 절반 크기(한 변 = 반지름)
FLASH_ALPHA = 0.42                     # 터지는 순간의 세기 (색을 곱해 더한다)
MAX_FLASHES = 6
MERGE_DIST = 160                       # 이 거리 안에서
MERGE_AGE = 0.06                       # 이 시간 안에 또 터지면 하나로 합친다
ORIGIN_RED = (255, 42, 90)             # N-00 원형의 진홍 (origin.LIGHT_COLOR와 같다, tests/test_o3_fix.py)
# 시트 이름 -> (반지름, 시간, 색). effects.spawn이 부른다. 색은 그 시트의 색
SHEET_FLASH = {
    'haze-blast': (400, 0.14, (46, 230, 214)),           # 폭발 (격발·강화 폭발·자폭·보스 폭발)
    'ult-nova-pipe': (700, 0.24, (92, 220, 255)),        # 궁극기 마무리 폭발
    'ult-nova-knife': (700, 0.24, (143, 176, 216)),
    'ult-nova-pistol': (700, 0.24, (124, 242, 216)),
    'ult-nova-gauntlet': (700, 0.24, (255, 150, 60)),
    'ult-nova-chain': (700, 0.24, (164, 107, 255)),
    'crasher-crash': (700, 0.22, (255, 106, 46)),        # 크래셔 돌진 충돌
    'crasher-slam-3': (550, 0.2, (255, 106, 46)),        # 크래셔 연타의 마지막 (바닥 균열)
    'gk-vault-land': (550, 0.2, (255, 170, 90)),         # E2-fx 문지기 뛰어올라 내려찍기 착지
    'crasher-stomp': (550, 0.2, (255, 130, 60)),         # E3 크래셔 땅 강타·발 구르기·분노 (쇳물)
    'crasher-land': (700, 0.22, (255, 130, 60)),         # E3 크래셔 도약 착지
    'gk-slam': (500, 0.18, (255, 190, 120)),             # E3 문지기 방패 내려찍기
    'cart-blast': (450, 0.16, (255, 150, 60)),           # E3 수레 폭발 (예전 haze-blast의 청록 대신 불빛)
    'volatile-blast': (450, 0.16, (120, 230, 200)),      # E3 폭발 정예 (헤이즈가 스며든다)
    # O3-fix 최종 보스 N-00 원형의 무거운 기술: 진홍(origin.LIGHT_COLOR). 검 비·조각 착지는 여러 발이 잇달아 깜빡거려 넣지 않는다
    'origin-shard-hit': (260, 0.08, ORIGIN_RED),         # O4: 날던 검이 벽·주인공에 닿는 순간 (작게: 바닥 전체를 물들이지 않게)
    'origin-burst': (700, 0.24, ORIGIN_RED),             # 오버로드 폭발
    'origin-great-impact': (700, 0.22, ORIGIN_RED),      # 대검 착지
    'origin-meteor-impact': (400, 0.16, ORIGIN_RED),     # 결정 낙하 착지 (다섯 발: 작게·짧게)
    'origin-phase': (550, 0.2, ORIGIN_RED),              # 페이즈 전환·동료 흡수
    'origin-death': (700, 0.25, ORIGIN_RED),             # 쓰러짐 (결정이 깨진다)
    'k4-pipe-erupt': (700, 0.22, (92, 220, 255)),        # K4 철파이프 궁극기 마무리의 바닥 분출
}
KILL_FLASH = (400, 0.14)
OVERLOAD_FLASH = (700, 0.25)

time = 0.0
flashes = []
_room_key = None
_pool = dict(level=0.0, spec=None, at=None)    # K4: 웅덩이 세기(0~1, 오라를 따라 POOL_FADE초에 오르내림)·마지막 모양·마지막으로 잰 시각


def pool_path(step):
    return f'light/pool_{step}.png'


def flash_path(radius):
    return f'light/flash_{radius}.png'


def pool_spec(gauge, stunned=False):
    """게이지(zone·enhanced·enhance_level) -> PoolSpec(크기 단계, 색, 세기). 죽었거나 주인공 오라가 그려지지 않는 상태면 None.
    오라가 있는가는 Player.draw와 같은 함수(effects.aura_names)로 정한다 (K4: 두 조건이 어긋나지 않게)."""
    zone = getattr(gauge, 'zone', None)
    if zone is None or zone == 'DEAD':
        return None
    import effects
    if not effects.aura_names(zone, getattr(gauge, 'enhanced', False), stunned, getattr(gauge, 'enhance_level', 1)):
        return None
    if stunned or zone == 'OVERLOAD':
        return PoolSpec(ZONE_STEP['CRITICAL'], ZONE_COLOR['CRITICAL'], ZONE_ALPHA['CRITICAL'])
    if getattr(gauge, 'enhanced', False):
        level = max(1, min(3, getattr(gauge, 'enhance_level', 1)))
        return PoolSpec(ENHANCED_STEP[level], ENHANCED_COLOR[level], ENHANCED_ALPHA[level])
    if zone not in ZONE_COLOR:
        return None
    return PoolSpec(ZONE_STEP[zone], ZONE_COLOR[zone], ZONE_ALPHA[zone])


def breath(t):
    """웅덩이 세기에 곱하는 일렁임 (1 둘레). 두 느린 사인을 섞어 규칙적으로 보이지 않게."""
    amp = BREATH_CALM if options.reduce_flash else BREATH
    return 1.0 + amp * (0.6 * math.sin(t * 1.9) + 0.4 * math.sin(t * 3.1 + 1.3))


class Flash:
    def __init__(self, x, y, radius, color, life):
        self.x, self.y, self.radius, self.color, self.life = x, y, radius, tuple(color), life
        self.age = 0.0

    def strength(self):
        """0~1: 터지는 순간 1, 빠르게 잦아든다."""
        return max(0.0, 1.0 - self.age / self.life) ** 2


def _pick_radius(radius):
    return min(FLASH_RADII, key=lambda r: abs(r - radius))


def flash(x, y, radius, color, life=0.18):
    """(x, y) 세계 좌표에서 맵을 밝히는 번쩍임 한 번. radius는 400~700px(구운 세 단계 중 가까운 것), life는 0.1~0.25초."""
    if not config.DYN_LIGHT or options.reduce_flash:
        return
    radius = _pick_radius(radius)
    life = max(0.1, min(0.25, life))
    for f in flashes:                                   # 같은 자리, 같은 순간(땅 강타 + 폭발 시트 등)은 하나로
        if f.age < MERGE_AGE and abs(f.x - x) < MERGE_DIST and abs(f.y - y) < MERGE_DIST:
            if radius > f.radius:
                f.radius, f.color = radius, tuple(color)
            f.life = max(f.life, life)
            return
    if len(flashes) >= MAX_FLASHES:                     # 상한: 가장 많이 식은 것을 뺀다
        flashes.remove(min(flashes, key=lambda f: f.strength()))
    flashes.append(Flash(x, y, radius, color, life))


def on_sheet(name, x, y):
    """effects.spawn이 시트를 띄울 때: 무거운 시트면 번쩍인다."""
    spec = SHEET_FLASH.get(name)
    if spec is not None:
        flash(x, y, spec[0], spec[2], spec[1])


def on_slam(x, floor_y, power, color):
    """effects.ground_slam: 세게 칠수록 넓게. 바닥에서 조금 위가 중심."""
    radius = 400 if power < 1.15 else 550 if power < 1.45 else 700
    flash(x, floor_y + 30, radius, color, 0.14 + 0.07 * min(1.0, power / 1.6))


def on_kill(x, y, color):
    flash(x, y, KILL_FLASH[0], color, KILL_FLASH[1])


def on_overload(x, y):
    flash(x, y, OVERLOAD_FLASH[0], config.ZONE_GLOW['OVERLOAD'], OVERLOAD_FLASH[1])


def clear():
    flashes.clear()
    reset_pool()


def note_room(key):
    """방이 바뀌면 앞 방에서 남은 번쩍임을 지운다. 이번 프레임에 새 방에서 생긴 것(아직 update를 안 거친 것)은 둔다."""
    global _room_key
    if key != _room_key:
        flashes[:] = [f for f in flashes if f.age <= 0.0]
    _room_key = key


def update(dt):
    global time
    time += dt
    for f in list(flashes):
        f.age += dt
        if f.age >= f.life:
            flashes.remove(f)


def _gain(room):
    if getattr(room, 'baked', None) is not None:
        return BAKED_GAIN
    return THEME_GAIN.get(getattr(room, 'theme', ''), 1.0)


def reset_pool():
    """웅덩이 잇기 상태를 처음으로 (새 판·시험)."""
    _pool.update(level=0.0, spec=None, at=None)


def _pool_level(spec):
    """오라를 따라 웅덩이 세기 0~1을 POOL_FADE초에 걸쳐 올리고 내린다. 꺼지는 동안은 마지막 모양(spec)을 쓴다.
    시간은 light.time(게임 시간)으로 잰다: 그리기가 몇 번 불리든 같은 프레임에서는 한 번만 움직인다."""
    dt = 0.0 if _pool['at'] is None else max(0.0, min(0.1, time - _pool['at']))
    _pool['at'] = time
    step = dt / POOL_FADE
    if spec is not None:
        _pool['spec'] = spec
        _pool['level'] = min(1.0, _pool['level'] + step)
    else:
        _pool['level'] = max(0.0, _pool['level'] - step)
        if _pool['level'] <= 0.0:
            _pool['spec'] = None
    return _pool['level'], _pool['spec']


def draw_pool(player, room):
    dead = getattr(player, 'state', '') == 'DEAD'
    spec = None if dead else pool_spec(getattr(player, 'gauge', None), getattr(player, 'stunned', False))
    level, spec = _pool_level(spec)
    if spec is None or level <= 0.0 or dead:
        return
    img = assets.image(pool_path(spec.step))
    left = int(player.x) // 2 * 2 - POOL_SIZES[spec.step] // 2         # 2px 격자에 맞춘다 (시트 한 칸 = 화면 2px)
    bottom = int(player.y) // 2 * 2 - POOL_FOOT[spec.step]
    k = level * level * (3 - 2 * level)                                  # 부드럽게 켜지고 꺼진다
    alpha = min(1.0, spec.alpha * _gain(room) * breath(time) * k)
    assets.draw_clip_added(img, 0, 0, img.w, img.h, left, bottom, '', 2, alpha, spec.color)


def draw_flashes():
    for f in flashes:
        img = assets.image(flash_path(f.radius))
        left = int(f.x) // 2 * 2 - f.radius
        bottom = int(f.y) // 2 * 2 - f.radius
        assets.draw_clip_added(img, 0, 0, img.w, img.h, left, bottom, '', 2, FLASH_ALPHA * f.strength(), f.color)


def draw_world(layer, room, player):
    """play_mode._apply_shake가 세계 층마다 부른다 (카메라·흔들림이 걸린 뒤). 그릴 층에서만 그린다."""
    if not config.DYN_LIGHT or room is None:
        return
    import game_world
    baked = getattr(room, 'baked', None) is not None and config.ROOM_LIGHTMAP
    if layer != (game_world.LAYER_EFFECT if baked else game_world.LAYER_ENEMY):
        return
    note_room(id(room))
    if player is not None and getattr(player, 'gauge', None) is not None:
        draw_pool(player, room)
    draw_flashes()
