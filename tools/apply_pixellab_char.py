"""v6 적·보스(PixelLab)를 게임 그림으로 적용한다 (2026-11-23, docs/plan_v6.md). 주인공은 tools/apply_pixellab_hero.py.

캐릭터마다 assets/sprites/pixellab/<캐릭터>_v6/raw/ 에 base.png(첫 프레임·색 기준)와 동작 폴더(frame_N.png)가 있다.
1. 알파 0/255, 몸과 떨어진 흰 궤적 제거, 색을 base의 색으로만 다시 칠한다.
2. 'loop' 동작은 몸 가로 중심을 구간 평균에 맞춰 흔들림을 없앤다. 나머지는 원본 위치 그대로(base와 같은 좌표).
3. 최근접 2배로 키워 assets/sprites/unified/<접두>_<동작>_<번호>.png 로 쓴다.
4. assets/sprites/unified/skin_<캐릭터>.json 에 {"frames": {세트: [장수, 기준점 x, y]}, "skin": {기존 이름: 세트}}.
   src/sprites.py가 읽어 기존 이름(enemy_guard_walk 등)을 새 그림으로 바꿔 그린다. 게임 코드는 그대로.
공격처럼 적 코드가 장수로 타이밍을 잡는 동작은 기존과 같은 장수를 고른다 (src/sprites.py FRAMES의 기존 장수).
선택 옵션 (2026-11-25, 적 5종): 'clean' = 이 세트들은 PixelLab이 그려 넣은 효과(충격 별·불티·피)를 지운다(base 색이 아닌 칸과
작은 떨어진 조각 제거). 'clean_body' = 같은 일을 하되 가장 큰 덩어리(몸)만 남긴다: 탄환·궤적처럼 큰 효과가 떨어져 그려진 세트에.
'palette_extra' = base에 없지만 써야 하는 색이 있는 프레임(렌즈가 하얗게 달아오름, 경고등)의 색을 더한다.

실행: python tools/apply_pixellab_char.py [캐릭터 ...]   (없으면 원본이 있는 캐릭터 전부)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_pixellab_hero import foot_row, lock_palette, palette_of, remove_white_arcs, shift_x  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIX = os.path.join(ROOT, 'assets', 'sprites', 'pixellab')
DST = os.path.join(ROOT, 'assets', 'sprites', 'unified')
SCALE = 2


def _f(src, numbers):
    return [(src, n) for n in numbers]


# 캐릭터: {'prefix': 새 세트 접두, 'sets': {세트 꼬리: (프레임 목록, 맞추기)}, 'skin': {기존 이름: 세트 꼬리}}
# 프레임 번호는 PixelLab 결과를 본 뒤 정한다 (shots/pixellab_test/<캐릭터>_v6_<동작>.png).
CHARS = {
    # 간수 (2026-11-23, shots/pixellab_test/guard_all.png). 적 공격 그림은 1 예고·2 타격·3 회수 (src/enemy.py _attack_frame)
    'guard': {
        'prefix': 'v6_guard',
        'sets': {
            'idle': ([('base.png', None)], 'none'),                 # 서 있기 = 확정 그림
            'walk': (_f('walk', range(0, 8)), 'loop'),
            'swing': (_f('swing', [1, 3, 5]), 'none'),             # 곤봉 젖힘 -> 앞으로 내지름 -> 회수 (4번은 궤적이 그려져 뺌)
            'heavy': (_f('heavy', [1, 3, 4]), 'none'),             # 머리 위로 듦 -> 내려찍음 -> 회수
            'bash': (_f('bash', [1, 3]), 'none'),                  # 방패 웅크림 -> 밀치기
            'hurt': (_f('hurt', [0, 1]), 'none'),
            'death': (_f('death', [2, 5, 7]), 'none'),             # 무릎 -> 쓰러짐 -> 누움
        },
        # 'enemy_guard_idle'은 게임이 쓰는 정지 그림 이름(config 'sprite'). 빠져 있어 서 있을 때 예전 그림이 나왔다 (G2 11/29)
        'skin': {'enemy_guard': 'idle', 'enemy_guard_idle': 'idle', 'enemy_guard_walk': 'walk', 'enemy_guard_swing': 'swing',
                 'enemy_guard_heavy': 'heavy', 'enemy_guard_bash': 'bash', 'enemy_guard_hurt': 'hurt',
                 'enemy_guard_death': 'death'},
    },
    # 적 5종 (2026-11-23, shots/pixellab_test/<이름>_all.png). 장수는 src/enemy.py·enemy_kinds.py가 쓰는 그대로.
    'slum': {
        'prefix': 'v6_slum',
        'sets': {'idle': ([('base.png', None)], 'none'), 'walk': (_f('walk', range(0, 8)), 'loop'),
                 'attack': (_f('attack', [1, 3, 5]), 'none'), 'hurt': (_f('hurt', [0, 1]), 'none'),
                 'death': (_f('death', [2, 4, 7]), 'none')},
        'skin': {'enemy_slum_idle': 'idle', 'enemy_slum_walk': 'walk', 'enemy_slum_attack': 'attack',
                 'enemy_slum_hurt': 'hurt', 'enemy_slum_death': 'death'},
    },
    'thrower': {
        'prefix': 'v6_thrower',
        'sets': {'idle': ([('base.png', None)], 'none'), 'walk': (_f('walk', range(0, 8)), 'loop'),
                 'back': (_f('walk', [0, 4]), 'loop'), 'throw': (_f('throw', [1, 3, 5]), 'none'),
                 'hurt': (_f('hurt', [1, 2]), 'none'), 'death': (_f('death', [2, 4, 7]), 'none')},
        'skin': {'enemy_thrower_idle': 'idle', 'enemy_thrower_walk': 'walk', 'enemy_thrower_back': 'back',
                 'enemy_thrower_throw': 'throw', 'enemy_thrower_hurt': 'hurt', 'enemy_thrower_death': 'death'},
    },
    'hound': {
        'prefix': 'v6_hound',
        'sets': {'idle': ([('base.png', None)], 'none'), 'run': (_f('run', range(1, 9)), 'loop'),
                 'bite': (_f('bite', [3, 4, 6]), 'none'), 'pounce': (_f('pounce', [4, 6]), 'none'),
                 'hurt': (_f('hurt', [1, 3]), 'none'), 'death': (_f('death', [5, 6, 8]), 'none')},
        'skin': {'enemy_hound_idle': 'idle', 'enemy_hound_run': 'run', 'enemy_hound_bite': 'bite',
                 'enemy_hound_pounce': 'pounce', 'enemy_hound_hurt': 'hurt', 'enemy_hound_death': 'death'},
    },
    'drone': {
        'prefix': 'v6_drone',
        'float_hb': 32, 'foot_sets': ('wreck',),          # 몸통 중심을 히트박스 가운데에 (기존 드론 규칙), 잔해는 바닥
        'sets': {'fly': (_f('fly', [1, 2, 3, 4]), 'loop'), 'aim': (_f('aim', [2, 4]), 'none'),
                 'fire': (_f('fire', [3, 4, 5]), 'none'), 'hurt': (_f('hurt', [3, 4]), 'none'),
                 'wreck': (_f('wreck', [6, 8]), 'none')},
        'skin': {'enemy_drone_idle': 'fly', 'enemy_drone_fly': 'fly', 'enemy_drone_aim': 'aim',
                 'enemy_drone_fire': 'fire', 'enemy_drone_hurt': 'hurt', 'enemy_drone_wreck': 'wreck'},
    },
    'knight': {
        'prefix': 'v6_knight',
        'sets': {'idle': (_f('idle', [1, 3]), 'loop'), 'walk': (_f('walk', range(0, 8)), 'loop'),
                 'slash': (_f('slash', [1, 3, 5]), 'none'), 'vanish': (_f('vanish', [2, 3]), 'none'),
                 'appear': (_f('appear', [2, 3]), 'none'), 'hurt': (_f('hurt', [2]), 'none'),
                 'death': (_f('death', [2, 4, 7]), 'none')},
        'skin': {'enemy_knight_idle': 'idle', 'enemy_knight_walk': 'walk', 'enemy_knight_slash': 'slash',
                 'enemy_knight_vanish': 'vanish', 'enemy_knight_appear': 'appear', 'enemy_knight_hurt': 'hurt',
                 'enemy_knight_death': 'death'},
    },
    # 크래셔 (3/4 시점 v2, shots/pixellab_test/crasher_all_b.png). 장수는 보스 코드(src/boss.py _body_frame)가 정한다:
    # 숨쉬기 2, 걷기 4, 내려찍기 3(들기·머리 위·타격), 돌진 2, 도약 3(웅크림·공중·착지), 피격 1, 사망 2
    'crasher': {
        'prefix': 'v6_crasher',
        'sets': {
            'idle': (_f('idle', [1, 3]), 'loop'),
            'walk': (_f('walk', [0, 2, 4, 6]), 'loop'),
            'smash': (_f('smash', [2, 4, 5]), 'none'),
            'charge': (_f('charge', [2, 4]), 'none'),
            'leap': (_f('leap', [0, 4, 5]), 'none'),
            'hurt': (_f('hurt', [0]), 'none'),
            'death': (_f('death', [2, 4]), 'none'),
        },
        'skin': {'boss_crasher': 'idle', 'boss_crasher_idle': 'idle', 'boss_crasher_walk': 'walk',
                 'boss_crasher_smash': 'smash', 'boss_crasher_charge': 'charge', 'boss_crasher_leap': 'leap',
                 'boss_crasher_hurt': 'hurt', 'boss_crasher_death': 'death'},
    },
    # 문지기 (2026-11-25, shots/pixellab_test/gatekeeper_v6_<동작>.png). 구역 1 중간 보스. 게임이 쓰는 세트 이름 그대로 굽는다
    # (접두 boss_gatekeeper, skin 없음). 장수는 src/gatekeeper.py·enemy.py가 쓰는 대로: 공격 그림은 1 예고·2 타격·3 회수.
    'gatekeeper': {
        'prefix': 'boss_gatekeeper',
        'still': 'idle',                                           # 정지 그림 boss_gatekeeper_idle.png = idle 1번
        'sets': {
            'idle': (_f('idle', [0, 2]), 'none'),                  # 숨쉬기 2장
            'walk': (_f('walk', range(0, 8)), 'loop'),
            'heavy': (_f('heavy', [1, 4, 5]), 'none'),             # 철퇴를 머리 위로 -> 앞으로 내려찍음 -> 회수 (try1은 방패가 사라져 다시 뽑음)
            'bash': (_f('bash', [1, 4, 5]), 'none'),               # 방패 뒤로 웅크림 -> 낮게 내지름 -> 멈춰 섬
            'call': (_f('call', [0, 2]), 'none'),                  # 철퇴를 치켜들고 외친다 (증원 호출)
            'hurt': ([('hurt', 2), ('death', 1)], 'none'),         # 움찔 / 벽에 부딪혀 비틀(무릎이 꺾인다)
            'death': (_f('death', [1, 3, 5]), 'none'),             # 무릎 -> 쓰러짐 -> 누움
        },
        'skin': {},
    },
    # 최종 보스 아크 (2026-11-25, shots/pixellab_test/ark_v6_all.png). 디자인은 Gemini G02 원화(ark_side.png)를 글로 옮긴 것.
    # 장수는 src/ark.py _body_frame 그대로: 대기 2, 걷기 4, 피격 1, 탄막·흡수·과충전·장판 2(예고 -> 실행), 베기 3(당김 -> 베기 -> 뻗음),
    # 사라짐 1(조각으로 흩어짐), 나타남 1(낮게 웅크림 = 베기 1번), 페이즈 1(주먹을 치켜듦), 사망 2(무릎 -> 엎어짐).
    # pixminimax가 탄환·베는 호·충격 별을 그려 넣어 몸만 남긴다(clean_body).
    'ark': {
        'prefix': 'v6_ark',
        'clean_body': ('hurt', 'barrage', 'slash', 'appear', 'overcharge', 'field', 'phase'),
        'sets': {
            'idle': (_f('idle', [0, 2]), 'none'),
            'walk': (_f('walk', [0, 2, 4, 6]), 'loop'),            # 뼈대(skeleton v3) 8장 중 4장
            'hurt': (_f('hurt', [2]), 'none'),
            'barrage': (_f('barrage', [2, 6]), 'none'),            # 손을 당김 -> 손바닥을 내지름
            'slash': (_f('slash', [2, 5, 6]), 'none'),             # 지휘봉을 뒤로 -> 낮게 베며 내디딤 -> 뻗은 채
            'absorb': (_f('absorb', [3, 5]), 'none'),              # 팔을 활짝 벌림 -> 가슴으로 모음
            'overcharge': (_f('overcharge', [2, 4]), 'none'),      # 웅크려 팔을 교차 -> 팔을 뒤로 젖히며 가슴을 내밂
            'field': (_f('field', [2, 5]), 'none'),                # 무릎 꿇고 손을 듦 -> 손바닥을 바닥에
            'vanish': (_f('vanish', [2]), 'none'),
            'appear': (_f('slash', [1]), 'none'),
            'phase': (_f('phase', [3]), 'none'),
            'death': (_f('death', [3, 7]), 'none'),
        },
        'skin': {'boss_ark_idle': 'idle', 'boss_ark_walk': 'walk', 'boss_ark_hurt': 'hurt', 'boss_ark_barrage': 'barrage',
                 'boss_ark_slash': 'slash', 'boss_ark_absorb': 'absorb', 'boss_ark_overcharge': 'overcharge',
                 'boss_ark_field': 'field', 'boss_ark_vanish': 'vanish', 'boss_ark_appear': 'appear',
                 'boss_ark_phase': 'phase', 'boss_ark_death': 'death'},
    },
    # 남은 일반 적 5종 (2026-11-25, shots/pixellab_test/<이름>_v6_all.png). 모두 pixminimax. 장수는 src/enemy_kinds.py·sprites.FRAMES 그대로.
    # 무당: 숨쉬기 2, 걷기 8(느린 발끌기), 시전 3(지팡이 듦 -> 높이 -> 내림, try1은 몸이 청록으로 물들어 다시 뽑음), 피격 2(별·핏방울을 지움), 사망 3
    'shaman': {
        'prefix': 'v6_shaman',
        'clean': ('hurt',),
        'sets': {'idle': (_f('idle', [0, 2]), 'none'), 'walk': (_f('walk', range(1, 9)), 'loop'),
                 'cast': (_f('cast', [2, 4, 6]), 'none'), 'hurt': (_f('hurt', [2, 3]), 'none'),
                 'death': (_f('death', [3, 5, 7]), 'none')},
        'skin': {'enemy_shaman_idle': 'idle', 'enemy_shaman_walk': 'walk', 'enemy_shaman_cast': 'cast',
                 'enemy_shaman_hurt': 'hurt', 'enemy_shaman_death': 'death'},
    },
    # 쥐: 달리기 8, 물기 2(웅크림 -> 입 벌리고 내밈. 5~7번은 베는 호가 그려져 뺌), 피격 1(별 지움), 사망 2(핏방울 지움)
    'rat': {
        'prefix': 'v6_rat',
        'clean': ('hurt', 'death'),
        'sets': {'idle': ([('base.png', None)], 'none'), 'run': (_f('run', range(1, 9)), 'loop'),
                 'bite': (_f('bite', [2, 4]), 'none'), 'hurt': (_f('hurt', [3]), 'none'),
                 'death': (_f('death', [3, 6]), 'none')},
        'skin': {'enemy_rat_idle': 'idle', 'enemy_rat_run': 'run', 'enemy_rat_bite': 'bite',
                 'enemy_rat_hurt': 'hurt', 'enemy_rat_death': 'death'},
    },
    # 감시 눈(벽 포탑, 떠 있는 적: 몸통 중심을 히트박스 가운데에): 대기 2, 충전 3(밝아짐 -> 가득 -> 흰색), 발사 1, 피격 2(렌즈 꺼짐), 사망 2
    'eye': {
        'prefix': 'v6_eye',
        'float_hb': 48,
        'anchor_dx': 20,                                        # 기준점을 받침대 쪽으로 20px: 뒤집어 그릴 때 받침대가 벽에 닿는다 (옛 그림과 같은 거리 66px)
        'clean': ('hurt',),
        'palette_extra': [('charge', 2), ('charge', 4), ('death', 3)],
        'sets': {'idle': (_f('idle', [0, 2]), 'none'), 'charge': (_f('charge', [1, 3, 2]), 'none'),
                 'fire': (_f('charge', [4]), 'none'), 'hurt': (_f('hurt', [2, 3]), 'none'),
                 'death': (_f('death', [3, 6]), 'none')},
        'skin': {'enemy_eye_idle': 'idle', 'enemy_eye_charge': 'charge', 'enemy_eye_fire': 'fire',
                 'enemy_eye_hurt': 'hurt', 'enemy_eye_death': 'death'},
    },
    # 망령(떠 있는 적): 떠 있기 4, 붙잡기 3(팔을 뒤로 -> 더 뒤로 -> 앞으로 뻗음), 피격 1(별 지움), 사망 2(가늘어짐 -> 흩어짐. 옛 세트와 같은 장수: tests/test_sprites.py)
    'wraith': {
        'prefix': 'v6_wraith',
        'float_hb': 50,
        'clean': ('hurt',),
        'sets': {'float': (_f('float', [1, 2, 3, 4]), 'none'), 'grab': (_f('grab', [1, 2, 4]), 'none'),
                 'hurt': (_f('hurt', [3]), 'none'), 'death': (_f('death', [3, 5]), 'none')},
        'skin': {'enemy_wraith_idle': 'float', 'enemy_wraith_float': 'float', 'enemy_wraith_grab': 'grab',
                 'enemy_wraith_hurt': 'hurt', 'enemy_wraith_death': 'death'},
    },
    # 자폭 수레: 구르기 4, 예고 3(경고등이 커진다), 피격 2(뒤로 들림, 별 지움), 잔해 2(무너짐 -> 납작한 더미)
    'cart': {
        'prefix': 'v6_cart',
        'clean': ('hurt', 'wreck'),
        'palette_extra': [('arm', 2), ('arm', 3)],
        'sets': {'idle': ([('base.png', None)], 'none'), 'roll': (_f('roll', [1, 3, 5, 7]), 'none'),
                 'arm': (_f('arm', [1, 2, 3]), 'none'), 'hurt': (_f('hurt', [2, 3]), 'none'),
                 'wreck': (_f('wreck', [4, 7]), 'none')},
        'skin': {'enemy_cart_idle': 'idle', 'enemy_cart_roll': 'roll', 'enemy_cart_arm': 'arm',
                 'enemy_cart_hurt': 'hurt', 'enemy_cart_wreck': 'wreck'},
    },
}


def clean_effects(a, pal, min_size=10, body_only=False):
    """PixelLab이 피격·사망에 그려 넣는 효과를 지운다: 기준 색(pal)에 없는 칸을 지우고, 몸에서 떨어진 작은 조각(min_size 칸 미만)도 지운다.
    body_only면 가장 큰 덩어리 하나만 남긴다."""
    from scipy import ndimage
    out = a.copy()
    keys = {tuple(int(v) for v in c) for c in pal}
    m = out[:, :, 3] == 255
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        if tuple(int(v) for v in out[y, x, :3]) not in keys:
            out[y, x] = 0
    lab, n = ndimage.label(out[:, :, 3] == 255, structure=np.ones((3, 3)))
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)) if n else []
    biggest = max(sizes) if n else 0
    for i, size in enumerate(sizes, 1):
        if size < min_size or (body_only and size < biggest):
            out[lab == i] = 0
    return out


def load(char, rel, n=None):
    base = os.path.join(PIX, f'{char}_v6', 'raw')
    p = os.path.join(base, rel) if n is None else os.path.join(base, rel, f'frame_{n}.png')
    a = np.array(Image.open(p).convert('RGBA'))
    a[:, :, 3] = np.where(a[:, :, 3] >= 128, 255, 0)
    a[a[:, :, 3] == 0] = 0
    return a


def body_x(a):
    """몸 가로 중심: 아래쪽 절반(다리·몸통) 불투명 픽셀의 평균 x. 무기·머리 장식에 덜 흔들린다."""
    ys, xs = np.nonzero(a[:, :, 3])
    if not len(xs):
        return None
    mid = (ys.min() + ys.max()) / 2
    low = ys >= mid
    return float(xs[low].mean())


def apply(char):
    cfg = CHARS[char]
    if not cfg['sets']:
        print(f'{char}: 세트가 아직 없다 (원본을 보고 CHARS에 번호를 적는다)')
        return
    base = load(char, 'base.png')
    pal = palette_of(base)
    for src, n in cfg.get('palette_extra', ()):                     # base에 없는 색을 쓰는 프레임 (달아오른 렌즈, 경고등)
        pal = np.unique(np.concatenate([pal, palette_of(load(char, src, n))]), axis=0)
    cleaned = set(cfg.get('clean', ()))
    body_only = set(cfg.get('clean_body', ()))
    base_x = body_x(base)
    foot = foot_row([base])
    frames_meta, skin = {}, {}
    for tail, (frames_src, align) in cfg['sets'].items():
        name = f"{cfg['prefix']}_{tail}"
        loaded = [load(char, src, n) for src, n in frames_src]
        if tail in cleaned or tail in body_only:
            loaded = [clean_effects(f, pal, body_only=tail in body_only) for f in loaded]
        frames = [lock_palette(remove_white_arcs(f), pal) for f in loaded]
        anchor_x = base_x
        if align == 'loop':
            bx = [body_x(f) for f in frames]
            anchor_x = float(np.mean([b for b in bx if b is not None]))
            frames = [shift_x(f, int(round(anchor_x - b))) if b is not None else f for f, b in zip(frames, bx)]
        for i, f in enumerate(frames, 1):
            im = Image.fromarray(f, 'RGBA')
            im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST).save(os.path.join(DST, f'{name}_{i}.png'))
        anchor_y = foot * SCALE
        if cfg.get('float_hb') and tail not in cfg.get('foot_sets', ()):
            # 떠 있는 적: 몸통 중심(기준 그림 불투명 줄의 평균)을 히트박스 가운데(발 위 float_hb px)에 맞춘다
            anchor_y = int(round(np.nonzero(base[:, :, 3])[0].mean() * SCALE)) + cfg['float_hb']
        frames_meta[name] = [len(frames), int(round(anchor_x * SCALE)) + 1 + cfg.get('anchor_dx', 0), anchor_y]
        print(f'{name}: {len(frames)}장, 기준점 {frames_meta[name][1:]}')
        if cfg.get('still') == tail:                               # 정지 그림(<세트 이름>.png)도 같은 그림으로
            im = Image.fromarray(frames[0], 'RGBA')
            im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST).save(os.path.join(DST, f'{name}.png'))
    for old, tail in cfg['skin'].items():
        skin[old] = f"{cfg['prefix']}_{tail}"
    path = os.path.join(DST, f'skin_{char}.json')
    with open(path, 'w', encoding='utf-8') as fp:
        json.dump({'frames': frames_meta, 'skin': skin}, fp, ensure_ascii=False, indent=1)
    print('저장', os.path.relpath(path, ROOT))


def main(names):
    for char in names or [c for c in CHARS if os.path.exists(os.path.join(PIX, f'{c}_v6', 'raw', 'base.png'))]:
        apply(char)


if __name__ == '__main__':
    main(sys.argv[1:])
