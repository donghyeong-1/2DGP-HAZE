"""최종 보스 '실험체 N-00 원형'과 동료 실험체들(PixelLab)을 게임 그림으로 적용한다 (2026-12-09 O2, docs/opus/TASKS.md 'O2').

원본은 assets/sprites/pixellab/origin_v6/raw_o2/ (생성 기록은 origin_v6/GENERATION_LOG.md, 이름·장수·기준점은 origin_v6/FRAMES.md).
1. 알파 0/255. 색은 세 페이즈 기준 그림(P1·P2·P3)을 합쳐 PALETTE_SIZE색으로 줄인 '원형 팔레트' 하나로만 칠한다
   (보스·칼·결정 소품·동료 모두. 프레임마다 색이 흔들리지 않고, 붉은 결정이 한 벌로 보인다).
2. PixelLab이 그려 넣은 효과(베기 궤적·충격 별·초승달)는 프레임을 고를 때 피하고, 남은 것은 몸에서 떨어진 조각 지우기로 없앤다.
3. 'loop' 동작은 몸 가로 중심을 구간 평균에 맞춘다(제자리 흔들림 없앰). 나머지는 기준 그림과 같은 좌표.
4. 최근접 2배(도트 2px)로 키워 assets/sprites/unified/<세트>_<번호>.png, 세트 정보는 unified/skin_origin.json
   ({"frames": {세트: [장수, 기준점 x, y]}, "skin": {}}). src/sprites.py가 읽어 FRAMES에 넣는다.
칼 16방향은 0도 그림 하나에서 만든다: 22.5도·45도는 rotsprite 방식(scale2x 세 번 -> 최근접 회전 -> 8칸마다 한 칸),
67.5도는 22.5도를 45도 선에 대해 뒤집고, 나머지 12방향은 90도 돌리기. 돌린 뒤 외곽선을 지우고 다시 1도트로 두른다.

실행: python tools/apply_pixellab_origin.py [boss|blade|props|ally ...]   (없으면 전부)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_pixellab_event import reduce_palette  # noqa: E402
from apply_pixellab_hero import foot_row, lock_palette, shift_x  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'assets', 'sprites', 'pixellab', 'origin_v6', 'raw_o2')
DST = os.path.join(ROOT, 'assets', 'sprites', 'unified')
SCALE = 2
PALETTE_SIZE = 44          # tools/check_sprites.py: 여러 파일을 합쳐도 48색 이하


def _f(src, numbers):
    return [(src, n) for n in numbers]


# 페이즈: (세트 접두, 기준 그림)
PHASES = {
    'p1': ('v6_origin', 'p1_base128_rep.png'),
    'p2': ('v6_origin_p2', 'p2_base_edit2.png'),
    'p3': ('v6_origin_p3', 'p3_base_text.png'),
}
# 동작: 이름 -> (원본 폴더 꼬리, 고른 프레임 번호, 정렬). 프레임 0은 기준 그림 그대로다.
# 휘두르기는 PixelLab이 베기 궤적을 그려 넣은 프레임을 건너뛴다.
MOTIONS = {
    'p1': {
        'idle': ([0, 1, 2, 3], 'loop'), 'move': ([3, 4, 5, 6], 'loop'),
        'point': ([1, 2, 3, 4, 6, 8], 'none'), 'raise': ([1, 2, 3, 4, 6, 8], 'none'),
        'sweep': ([3, 5, 7, 8], 'none'), 'cross': ([1, 2, 3, 4, 6, 8], 'none'),
        'clench': ([1, 2, 3, 4, 6, 8], 'none'), 'spread': ([1, 2, 3, 4, 6, 8], 'none'),
        'hurt': ([2, 3], 'none'), 'phase': ([1, 2, 3, 4, 5, 6, 7, 8], 'none'),
        'kneel': ([1, 2, 3, 4, 6, 8], 'none'), 'death': ([1, 2, 3, 4, 5, 6, 7, 8], 'none'),
    },
}
MOTIONS['p2'] = dict(MOTIONS['p1'], sweep=([2, 3, 6, 7, 8], 'none'))
MOTIONS['p3'] = {k: v for k, v in MOTIONS['p1'].items() if k != 'phase'}   # P3는 마지막 페이즈라 변신 동작이 없다
MOTIONS['p3']['sweep'] = ([1, 2, 6, 7, 8], 'none')
# (페이즈, 동작) -> 원본 폴더 이름. P1 움켜쥐기는 처음 뽑은 것(손을 앞으로 내밀어 쥠)이 가리키기와 실루엣이 같아
# P2·P3과 같은 지시(머리 옆으로 든 손을 배 앞으로 끌어내려 쥠)로 다시 뽑았다.
# 휘두르기는 처음 뽑은 것이 끝 자세(팔을 앞으로 뻗고 멈춤)가 가리키기와 같아, 몸 반대편으로 끝까지 휘두르게 다시 뽑았다(sweep2).
# 세 페이즈의 끝 자세가 조금씩 다르다: P1 팔을 비스듬히 아래로, P2 뒤로 넘겨 휘두름, P3 몸 앞으로 내림
CLIP_DIR = {('p1', 'clench'): 'p1_clench2', ('p1', 'sweep'): 'p1_sweep2', ('p2', 'sweep'): 'p2_sweep2',
            ('p3', 'sweep'): 'p3_sweep2'}
# O2-fix (12/09 지휘 검토): 처음 뽑은 피격은 PixelLab이 충격 별·베는 선을 몸에 붙여 그려 세 페이즈 모두 다시 뽑았다
# ('hit'라는 말을 빼고 "몸이 뒤로 젖혀짐"만 적음). P3 가리키기·두 팔 듦·움켜쥐기는 날개가 실루엣을 덮어 셋이 같아 보여
# 날개도 함께 움직이게(접음·세움·감쌈) 다시 뽑았다.
CLIP_DIR.update({('p1', 'hurt'): 'p1_hurt2', ('p2', 'hurt'): 'p2_hurt2', ('p3', 'hurt'): 'p3_hurt2',
                 ('p3', 'point'): 'p3_point2', ('p3', 'raise'): 'p3_raise2', ('p3', 'clench'): 'p3_clench2'})
# 변신: 처음 뽑은 것은 마지막 장이 짧은 머리의 다른 사람처럼 바뀌었다. 웅크림 1~5장은 두고, 뒤는 웅크림 7번에서 시작해
# 다음 페이즈 기준 그림에서 끝나게(마지막 장 고정) 다시 뽑은 클립(<페이즈>_phase8)에서 몸을 펴며 결정이 돋는 장을 이어 붙인다.
# P1 휘두르기: sweep2는 가운데 장에서 몸이 정면으로 돌고 방향이 한 번 뒤집혔다. 끝 자세를 고정해 다시 뽑은 sweep4에서
# 기준 자세 -> 팔을 뒤로 당김 -> (휘두른 직후) 팔이 앞아래 -> 유지 를 고른다. 궤적이 그려진 3·4번 장은 뺐다(궤적은 이펙트 쪽).
MOTIONS['p1']['sweep'] = (_f('p1_sweep4', [1, 2, 5, 6, 8]), 'none')
MOTIONS['p3']['hurt'] = ([1, 2], 'none')   # P3 다시 뽑은 피격의 3번 장은 머리 위에 흰 반짝이가 크게 붙어 1·2번을 쓴다
# (원본 폴더, 프레임) -> [상자 (x0, y0, x1, y1), 128 캔버스 1배]: 상자 안의 밝은 칸(회색·흰색, 세 채널 모두 100 이상)을 지운다.
# PixelLab이 몸 가장자리에 붙여 그린 흰 반짝이라 조각 지우기로 안 지워지는 곳. 몸(머리카락·웃옷)과 닿지 않는 상자만 적는다.
BOSS_ERASE = {('p3_hurt2', 2): [(64, 43, 68, 47), (74, 25, 77, 28)]}
# (원본 폴더, 프레임) -> [상자]: 상자 안의 칸을 모두 지운다. 손끝에서 뻗은 그려진 궤적 선(몸 밖이라 색과 상관없이 지운다).
BOSS_CUT = {('p2_sweep2', 3): [(104, 52, 128, 62)]}
MOTIONS['p1']['phase'] = ([1, 2, 3, 4, 5] + _f('p1_phase8', [4, 5, 6]), 'none')
MOTIONS['p2']['phase'] = ([1, 2, 3, 4, 5] + _f('p2_phase8', [3, 4, 5]), 'none')
DEATH_KEEP_PIECES = ('death',)     # 결정 조각으로 부서지는 동작: 떨어진 조각을 지우지 않는다


def load(rel, n=None):
    p = os.path.join(RAW, rel) if n is None else os.path.join(RAW, rel, f'frame_{n}.png')
    a = np.array(Image.open(p).convert('RGBA'))
    a[:, :, 3] = np.where(a[:, :, 3] >= 128, 255, 0)
    a[a[:, :, 3] == 0] = 0
    return a


def origin_palette():
    """세 페이즈 기준 그림의 색을 합쳐 PALETTE_SIZE색으로 (많이 쓰인 색을 남긴다)."""
    px = np.concatenate([b[b[:, :, 3] == 255][:, :3] for b in (load(f) for _, f in PHASES.values())])
    pal, counts = np.unique(px, axis=0, return_counts=True)
    return reduce_palette(pal, counts, PALETTE_SIZE)


def drop_offpalette(a, pal, maxd=64):
    """원형 팔레트의 어느 색과도 먼 칸(노란 불꽃·흰 충격 별처럼 PixelLab이 그려 넣은 효과)을 지운다."""
    out = a.copy()
    m = out[:, :, 3] == 255
    px = out[m][:, :3].astype(np.int32)
    d = np.sqrt(((px[:, None, :] - pal[None, :, :].astype(np.int32)) ** 2).sum(axis=2)).min(axis=1)
    idx = np.argwhere(m)[d > maxd]
    out[idx[:, 0], idx[:, 1]] = 0
    return out


def drop_pieces(a, min_size=12, body_only=False):
    """몸에서 떨어진 조각(min_size칸 미만, body_only면 가장 큰 덩어리 말고 전부)을 지운다."""
    from scipy import ndimage
    lab, n = ndimage.label(a[:, :, 3] == 255, structure=np.ones((3, 3)))
    if n <= 1:
        return a
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    out = a.copy()
    big = max(sizes)
    for i, s in enumerate(sizes, 1):
        if s < min_size or (body_only and s < big):
            out[lab == i] = 0
    return out


def erase_bright(a, box, floor=100):
    """상자 안에서 세 채널이 모두 floor 이상인 칸(흰 반짝이·회색 먼지)을 지운다. 진홍 결정과 검은 외곽선은 남는다."""
    x0, y0, x1, y1 = box
    r = a[y0:y1, x0:x1]
    m = (r[:, :, 3] == 255) & (r[:, :, :3].min(axis=2) >= floor)
    r[m] = 0
    return a


def body_x(a):
    ys, xs = np.nonzero(a[:, :, 3])
    if not len(xs):
        return None
    low = ys >= (ys.min() + ys.max()) / 2
    return float(xs[low].mean())


def save2x(a, name):
    im = Image.fromarray(a, 'RGBA')
    im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST).save(os.path.join(DST, name))


def crop_box(frames, pad=1):
    ys, xs = np.nonzero(np.maximum.reduce([f[:, :, 3] for f in frames]))
    return max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad), int(xs.max()) + 1 + pad, int(ys.max()) + 1 + pad


# ---------------------------------------------------------------- 보스
def apply_boss(pal, meta):
    for ph, (prefix, base_file) in PHASES.items():
        base = lock_palette(load(base_file), pal)
        bx = body_x(base)
        foot = foot_row([base])
        for motion, (numbers, align) in MOTIONS[ph].items():
            src = CLIP_DIR.get((ph, motion), f'{ph}_{motion}')
            frames = []
            for n in numbers:
                key = n if isinstance(n, tuple) else (src, n)
                raw = load(*key)
                for box in BOSS_ERASE.get(key, ()):
                    raw = erase_bright(raw, box)
                for x0, y0, x1, y1 in BOSS_CUT.get(key, ()):
                    raw[y0:y1, x0:x1] = 0
                frames.append(lock_palette(drop_offpalette(raw, pal), pal))
            if motion not in DEATH_KEEP_PIECES:
                frames = [drop_pieces(f, body_only=True) for f in frames]
            ax = bx
            if align == 'loop':
                xs = [body_x(f) for f in frames]
                ax = float(np.mean(xs))
                frames = [shift_x(f, int(round(ax - x))) for f, x in zip(frames, xs)]
            name = f'{prefix}_{motion}'
            for i, f in enumerate(frames, 1):
                save2x(f, f'{name}_{i}.png')
            meta[name] = [len(frames), int(round(ax * SCALE)) + 1, foot * SCALE]
            print(f'{name}: {len(frames)}장, 기준점 {meta[name][1:]}')


# ---------------------------------------------------------------- 칼
def scale2x(a):
    h, w = a.shape[:2]
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode='edge')
    E, B, H, D, F = p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]

    def eq(x, y):
        return np.all(x == y, axis=2)
    c = ~eq(B, H) & ~eq(D, F)
    out = np.zeros((h * 2, w * 2, a.shape[2]), a.dtype)
    out[0::2, 0::2] = np.where((c & eq(D, B))[..., None], D, E)
    out[0::2, 1::2] = np.where((c & eq(B, F))[..., None], F, E)
    out[1::2, 0::2] = np.where((c & eq(D, H))[..., None], D, E)
    out[1::2, 1::2] = np.where((c & eq(H, F))[..., None], F, E)
    return out


def rotsprite(a, deg):
    """반시계(화면 위쪽으로) deg도 돌린다. 결과는 가운데가 그림 가운데인 정사각 캔버스."""
    big = a
    for _ in range(3):
        big = scale2x(big)
    h, w = big.shape[:2]
    size = int(np.ceil(np.hypot(h, w))) + 16
    size += (-size) % 16
    oy, ox = np.mgrid[0:size, 0:size].astype(np.float64)
    oy -= (size - 1) / 2
    ox -= (size - 1) / 2
    t = np.deg2rad(deg)
    sx = np.cos(t) * ox - np.sin(t) * oy + (w - 1) / 2
    sy = np.sin(t) * ox + np.cos(t) * oy + (h - 1) / 2
    xi, yi = np.round(sx).astype(int), np.round(sy).astype(int)
    ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
    rot = np.zeros((size, size, 4), np.uint8)
    rot[ok] = big[yi[ok], xi[ok]]
    return rot[4::8, 4::8].copy()


def strip_outline(a, ink_max=40):
    """그림 둘레(투명과 맞닿은) 칸 가운데 아주 어두운 칸(외곽선)을 지운다."""
    op = a[:, :, 3] == 255
    lum = a[:, :, :3].astype(np.int32) @ np.array([3, 6, 1]) // 10
    pad = np.pad(op, 1)
    edge = op & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    out = a.copy()
    out[edge & (lum <= ink_max)] = 0
    return out


def add_outline(a, ink):
    """투명 칸 가운데 그림과 위아래·좌우로 닿는 칸을 ink로."""
    op = a[:, :, 3] == 255
    near = np.zeros_like(op)
    near[1:] |= op[:-1]
    near[:-1] |= op[1:]
    near[:, 1:] |= op[:, :-1]
    near[:, :-1] |= op[:, 1:]
    out = a.copy()
    out[near & ~op] = (*ink, 255)
    return out


def center_pad(a, size):
    """그림 가운데를 size x size 캔버스 가운데에 (방향마다 같은 캔버스·같은 기준점)."""
    h, w = a.shape[:2]
    out = np.zeros((size, size, 4), np.uint8)
    y0, x0 = (size - h) // 2, (size - w) // 2
    out[y0:y0 + h, x0:x0 + w] = a
    return out


def anti_transpose(a):
    """45도 선(왼쪽 아래 -> 오른쪽 위)에 대해 뒤집기: 방향 각도 t -> 90 - t."""
    return a[::-1, ::-1].transpose(1, 0, 2).copy()


def blades(pal, meta):
    ink = tuple(int(v) for v in pal[np.argmin(pal.astype(np.int32).sum(axis=1))])
    src = lock_palette(load('blade0_s3.png'), pal)
    x0, y0, x1, y1 = crop_box([src], pad=0)
    src = src[y0:y1, x0:x1]
    src = drop_pieces(src, body_only=True)
    core = strip_outline(src)
    size = 64                                       # 46도트 칼이 어느 방향이든 들어가는 정사각 캔버스 (외곽선 포함)
    first = {0: core, 1: rotsprite(core, 22.5), 2: rotsprite(core, 45.0)}
    first[3] = anti_transpose(first[1])
    dirs = {}
    for k in range(4):
        a = drop_pieces(first[k], min_size=3)
        x0, y0, x1, y1 = crop_box([a], pad=0)
        a = center_pad(a[y0:y1, x0:x1], size - 2)
        a = add_outline(np.pad(a, ((1, 1), (1, 1), (0, 0))), ink)
        for q in range(4):
            dirs[k + 4 * q] = np.rot90(a, q).copy()     # np.rot90은 화면에서 반시계로 90도
    for k, a in dirs.items():
        name = f'origin_blade_{k:02d}'
        save2x(a, f'{name}_1.png')
        meta[name] = [1, size, size]                     # 기준점 = 캔버스 가운데(칼 가운데), 화면 px
    # 땅에 박힌 칼: 끝이 아래(방향 12)인 그림의 아래 40%를 잘라 땅속으로. 기준점 = 잘린 줄(땅 표면) 가운데
    down = dirs[12]
    ys = np.nonzero(down[:, :, 3])[0]
    cut = int(ys.min() + (ys.max() - ys.min()) * 0.62)
    stuck = down[:cut].copy()
    stuck[cut - 1][stuck[cut - 1, :, 3] == 255] = (*ink, 255)   # 땅에 닿는 줄은 외곽선 색
    x0, y0, x1, y1 = crop_box([stuck], pad=0)
    stuck = stuck[y0:cut, x0:x1]
    save2x(stuck, 'origin_blade_stuck_1.png')
    meta['origin_blade_stuck'] = [1, stuck.shape[1], stuck.shape[0] * SCALE]
    print(f'칼 16방향 {size * SCALE}x{size * SCALE}px, 박힌 칼 {stuck.shape[1] * SCALE}x{stuck.shape[0] * SCALE}px')


# ---------------------------------------------------------------- 결정 소품
PILLAR_GROUND_ROW = 99     # pillars_s3.png: 이 줄부터 아래는 PixelLab이 깔아 둔 흙·돌 바닥(지운다)
PILLAR_SPLIT_X = 42        # 두 기둥 사이 빈 열
PILLAR_RISE = (0.3, 0.6, 0.85)   # 솟는 장면: 기둥 윗부분이 땅 위로 나온 비율 (코드로 잘라 만든다)
PILLAR_BREAK = {'low': [2, 4, 6, 8], 'high': [2, 4, 6, 8]}   # 부서짐 클립(raw_o2/pillar_<키>_break)에서 고른 프레임


def components(a, min_size=6):
    """떨어진 덩어리를 왼쪽부터 하나씩 (min_size칸 미만은 버린다)."""
    from scipy import ndimage
    lab, n = ndimage.label(a[:, :, 3] == 255, structure=np.ones((3, 3)))
    out = []
    for i in range(1, n + 1):
        m = lab == i
        if m.sum() < min_size:
            continue
        ys, xs = np.nonzero(m)
        piece = np.zeros_like(a)
        piece[m] = a[m]
        out.append((xs.min(), piece[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
    return [p for _, p in sorted(out, key=lambda t: t[0])]


def on_canvas(a, w, h, mode='center'):
    """w x h 캔버스에: center = 가운데, bottom = 가운데 아래."""
    out = np.zeros((h, w, 4), np.uint8)
    ph, pw = a.shape[:2]
    x0 = (w - pw) // 2
    y0 = (h - ph) // 2 if mode == 'center' else h - ph
    out[y0:y0 + ph, x0:x0 + pw] = a
    return out


def pillar_parts(pal):
    """pillars_s3.png를 바닥을 지우고 낮은 기둥·높은 기둥으로 나눈다 (원본 1배, 그림 둘레로 자름)."""
    a = lock_palette(load('pillars_s3.png'), pal)[:PILLAR_GROUND_ROW]
    out = {}
    for key, part in (('low', a[:, :PILLAR_SPLIT_X]), ('high', a[:, PILLAR_SPLIT_X:])):
        part = drop_pieces(part, body_only=True)
        x0, y0, x1, y1 = crop_box([part], pad=0)
        out[key] = part[y0:y1, x0:x1]
    return out


def props(pal, meta):
    # 던지는 결정 조각 3개 (같은 캔버스, 기준점 = 가운데)
    chunks = [drop_pieces(c, min_size=3, body_only=True)
              for c in components(lock_palette(drop_offpalette(load('chunks_s5.png'), pal), pal))]
    w = max(c.shape[1] for c in chunks) + 2
    h = max(c.shape[0] for c in chunks) + 2
    w += w % 2
    h += h % 2
    for i, c in enumerate(chunks, 1):
        save2x(on_canvas(c, w, h), f'origin_chunk_{i}.png')
    meta['origin_chunk'] = [len(chunks), w, h]
    print(f'origin_chunk: {len(chunks)}개, {w * SCALE}x{h * SCALE}px')
    # 떨어지는 큰 결정, 대검: 기준점 = 아래 끝(뾰족한 끝) 가운데
    for name, src in (('origin_meteor', 'meteor_s5.png'), ('origin_greatblade', 'greatblade_s5.png')):
        a = drop_pieces(lock_palette(drop_offpalette(load(src), pal), pal), body_only=True)
        x0, y0, x1, y1 = crop_box([a], pad=0)
        a = a[y0:y1, x0:x1]
        a = on_canvas(a, a.shape[1] + a.shape[1] % 2, a.shape[0], 'bottom')
        save2x(a, f'{name}_1.png')
        meta[name] = [1, a.shape[1], a.shape[0] * SCALE]
        print(f'{name}: {a.shape[1] * SCALE}x{a.shape[0] * SCALE}px')
    # 땅에서 솟는 결정 기둥 (낮은·높은): 솟음 3장(코드로 자름) -> 서 있음 1장 -> 부서짐 (PixelLab 클립). 기준점 = 바닥 가운데
    for key, a in pillar_parts(pal).items():
        brk_dir = os.path.join(RAW, f'pillar_{key}_break')
        brk = []
        if os.path.isdir(brk_dir):
            base = load(f'pillar_{key}_break', 0)
            bx0, by0, bx1, by1 = crop_box([base], pad=0)
            for n in PILLAR_BREAK[key]:
                f = lock_palette(drop_offpalette(load(f'pillar_{key}_break', n), pal), pal)
                brk.append(f)
            # 부서짐 프레임은 캔버스가 원본 클립 그대로라, 서 있는 그림과 같은 바닥·가운데로 맞춰 자른다
            foot = by1
            cx = (bx0 + bx1) / 2
        h, w = a.shape[:2]
        W = w + 2
        if brk:
            ys, xs = np.nonzero(np.maximum.reduce([f[:, :, 3] for f in brk]))
            half = int(np.ceil(max(cx - xs.min(), xs.max() + 1 - cx)))
            W = max(W, 2 * half + 2)
            h = max(h, foot - int(ys.min()))
        W += W % 2
        stand = on_canvas(a, W, h, 'bottom')
        rise = []
        for r in PILLAR_RISE:
            k = max(2, int(round(a.shape[0] * r)))
            rise.append(on_canvas(a[:k], W, h, 'bottom'))
        for i, f in enumerate(rise, 1):
            save2x(f, f'origin_pillar_{key}_rise_{i}.png')
        save2x(stand, f'origin_pillar_{key}_1.png')
        meta[f'origin_pillar_{key}_rise'] = [len(rise), W, h * SCALE]
        meta[f'origin_pillar_{key}'] = [1, W, h * SCALE]
        if brk:
            for i, f in enumerate(brk, 1):
                c = np.zeros((h, W, 4), np.uint8)
                sx = int(round(cx)) - W // 2
                src = f[max(0, foot - h):foot, max(0, sx):sx + W]
                c[h - src.shape[0]:, :src.shape[1]] = src
                save2x(c, f'origin_pillar_{key}_break_{i}.png')
            meta[f'origin_pillar_{key}_break'] = [len(brk), W, h * SCALE]
        print(f'origin_pillar_{key}: {W * SCALE}x{h * SCALE}px, 솟음 {len(rise)} 부서짐 {len(brk)}')


# ---------------------------------------------------------------- 동료 실험체
# 기준 그림은 64x64로 뽑아(주인공과 같은 62도트 키) 96x96 캔버스 아래에 놓은 것(raw_o2/ally_<x>_in.png = 각 클립의 0번).
# 'solo' = 몸 덩어리 하나만 남긴다(떨어진 효과 조각을 지움). B(떠 있는 결정 파편)·D(떠 있는 등불)는 파편이 떨어져 있어 쓰지 않는다.
# 피격은 PixelLab이 충격 별을 그린 프레임을 피하고, 별이 남는 B는 그 장만 'solo'로(파편이 한 장 동안 튕겨 나간 것처럼 보인다).
ALLIES = {
    'a': {'solo': True, 'sets': {
        'idle': ([0, 1, 2, 3], 'loop'), 'move': ([1, 2, 3, 4, 5, 6, 7, 8], 'loop'),
        'attack': ([2, 3, 7, 8], 'none'), 'hurt': ([1, 3], 'none'), 'death': ([2, 3, 4, 5, 6, 7, 8], 'none')}},
    'b': {'solo': False, 'solo_sets': ('hurt',), 'sets': {
        'idle': ([0, 1, 2, 3], 'loop'), 'move': ([1, 2, 3, 4, 5, 6, 7, 8], 'loop'),
        'attack': ([2, 3, 4, 5, 8], 'none'), 'hurt': ([1], 'none'), 'death': ([2, 3, 4, 5, 6, 7, 8], 'none')}},
    'c': {'solo': True, 'sets': {
        'idle': ([0, 1, 2, 3], 'loop'), 'move': ([1, 2, 3, 4, 5, 6, 7, 8], 'loop'),
        'attack': ([2, 3, 4, 5, 8], 'none'), 'hurt': ([1, 4], 'none'), 'death': ([2, 3, 4, 5, 6, 7, 8], 'none')}},
    'd': {'solo': False, 'sets': {
        'idle': ([0, 1, 2, 3], 'loop'), 'move': ([1, 2, 3, 4, 5, 6, 7, 8], 'loop'),
        'attack': ([3, 4, 6, 8], 'none'), 'hurt': ([3], 'none'), 'death': ([2, 3, 4, 5, 6, 7, 8], 'none')}},
}


# (동료, 동작, 원본 프레임) -> [상자 (x0, y0, x1, y1), 96 캔버스 1배]: 이 안의 거의 흰 칸(세 채널 모두 245 이상)을 지운다.
# PixelLab이 그린 흰 충격 별·발밑 먼지가 몸에 붙어 있어 조각 지우기로 안 지워지는 프레임. 몸의 가장 밝은 색은 대개 245보다 어둡다.
# O2-fix(12/09): B 피격 손끝에 남던 별 끝(x 44~49), C 대기의 방패 옆 반짝이, C 공격 발밑 먼지(발은 남기고 발 앞·아래 줄만)를 더 지운다.
ERASE_WHITE = {('c', 'attack', 4): [(67, 76, 96, 92), (46, 91, 96, 92)],
               ('c', 'attack', 5): [(70, 76, 96, 92), (46, 91, 96, 92)],
               ('c', 'hurt', 1): [(52, 30, 96, 92)], ('b', 'hurt', 1): [(44, 0, 96, 96)],
               ('c', 'idle', 1): [(66, 54, 72, 62)], ('c', 'idle', 2): [(66, 54, 72, 62)]}
# (동료, 동작, 원본 프레임) -> [상자]: 몸(팔) 위를 가로지른 흰 별 테두리. 지우면 몸에 구멍이 나므로 같은 열의 가장 가까운 몸 색으로 메운다.
REPAINT = {('c', 'hurt', 1): [(40, 45, 58, 48)]}


def erase_white(a, box):
    x0, y0, x1, y1 = box
    r = a[y0:y1, x0:x1]
    m = (r[:, :, 3] == 255) & (r[:, :, :3].min(axis=2) >= 245)
    r[m] = 0
    return a


def repaint_bright(a, box, floor=180):
    """상자 안의 밝은 칸(세 채널 모두 floor 이상)을 같은 열에서 상자 밖의 가장 가까운 어두운 몸 칸 색으로 칠한다 (아래를 먼저 본다)."""
    x0, y0, x1, y1 = box
    h = a.shape[0]
    for x in range(x0, x1):
        for y in range(y0, y1):
            if a[y, x, 3] == 255 and a[y, x, :3].min() >= floor:
                for d in range(1, h):
                    hit = None
                    for yy in (y1 - 1 + d, y0 - d):
                        if 0 <= yy < h and a[yy, x, 3] == 255 and a[yy, x, :3].min() < floor:
                            hit = yy
                            break
                    if hit is not None:
                        a[y, x] = a[hit, x]
                        break
    return a


def allies(pal, meta):
    for key, cfg in ALLIES.items():
        if not os.path.isdir(os.path.join(RAW, f'ally_{key}_idle')):
            continue
        base = lock_palette(load(f'ally_{key}_in.png'), pal)
        bx = body_x(base)
        foot = foot_row([base])
        for motion, (numbers, align) in cfg['sets'].items():
            frames = []
            for n in numbers:
                raw = load(f'ally_{key}_{motion}', n)
                for box in REPAINT.get((key, motion, n), ()):
                    raw = repaint_bright(raw, box)
                for box in ERASE_WHITE.get((key, motion, n), ()):
                    raw = erase_white(raw, box)
                frames.append(lock_palette(drop_offpalette(raw, pal), pal))
            if motion != 'death':
                solo = cfg['solo'] or motion in cfg.get('solo_sets', ())
                frames = [drop_pieces(f, min_size=4, body_only=solo) for f in frames]
            else:
                frames = [drop_pieces(f, min_size=3) for f in frames]
            ax = bx
            if align == 'loop':
                xs = [body_x(f) for f in frames]
                ax = float(np.mean(xs))
                frames = [shift_x(f, int(round(ax - x))) for f, x in zip(frames, xs)]
            name = f'v6_origin_ally_{key}_{motion}'
            for i, f in enumerate(frames, 1):
                save2x(f, f'{name}_{i}.png')
            meta[name] = [len(frames), int(round(ax * SCALE)) + 1, foot * SCALE]
            print(f'{name}: {len(frames)}장, 기준점 {meta[name][1:]}')


# ---------------------------------------------------------------- 보스 카드
CARD_ZONE, CARD_GLOW = 'zone_haze', (190, 30, 60)   # 마지막 구역 배경, 인물 뒤 붉은 빛
CARD_BLADES = (1, 2, 3, 4, 5, 6)   # 머리 뒤에서 바깥을 향해 부채꼴로 펼친 칼 여섯 자루의 방향 (22.5도 ~ 135도)
CARD_FAN_R = 150                    # 부채 중심(머리 뒤)에서 칼 가운데까지 (화면 px)


def card(pal, meta):
    """보스 이름 카드 assets/backgrounds/boss_card_origin.png (1920x400): 다른 보스 카드와 같은 배경·배치(tools/apply_pixellab_boss_cards.py)
    에 인물 뒤로 떠 있는 붉은 칼 여섯 자루(origin_blade 그림 그대로)를 놓는다."""
    import apply_pixellab_boss_cards as bc
    fig = Image.fromarray(lock_palette(load('card_bust.png'), pal), 'RGBA')
    fig = fig.crop(fig.getchannel('A').getbbox())
    fig = fig.resize((fig.width * SCALE, fig.height * SCALE), Image.NEAREST)
    x, y = bc.W - 120 - fig.width, bc.H - fig.height
    out = bc.background(CARD_ZONE, CARD_GLOW, x + fig.width // 2).convert('RGBA')
    hx, hy = x + fig.width // 2, y + 110                 # 부채 중심: 머리 뒤
    for k in CARD_BLADES:
        b = Image.open(os.path.join(DST, f'origin_blade_{k:02d}_1.png')).convert('RGBA')
        t = np.deg2rad(k * 22.5)
        dx, dy = CARD_FAN_R * np.cos(t), -CARD_FAN_R * np.sin(t)
        bx, by = int(hx + dx - b.width // 2) // 2 * 2, int(hy + dy - b.height // 2) // 2 * 2
        out.paste(b, (bx, by), b)                         # 알파 0/255라 paste로 겹쳐도 같다 (캔버스 밖 좌표도 된다)
    out.paste(fig, (x // 2 * 2, y), fig)
    path = os.path.join(ROOT, 'assets', 'backgrounds', 'boss_card_origin.png')
    out.convert('RGB').save(path)
    print('저장', os.path.relpath(path, ROOT), out.size)


SETS_APPLY = {'boss': apply_boss, 'blade': blades, 'props': props, 'ally': allies, 'card': card}


def main(names):
    pal = origin_palette()
    path = os.path.join(DST, 'skin_origin.json')
    meta = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as fp:
            meta = json.load(fp)['frames']
    for key in names or list(SETS_APPLY):
        SETS_APPLY[key](pal, meta)
    meta = dict(sorted(meta.items()))
    with open(path, 'w', encoding='utf-8') as fp:
        json.dump({'frames': meta, 'skin': {}}, fp, ensure_ascii=False, indent=1)
    print('저장', os.path.relpath(path, ROOT), len(meta), '세트')
    # 장수를 줄였을 때 남는 예전 파일을 지운다 (등록된 세트의 1..장수 말고는 이 도구의 이름으로 된 그림을 두지 않는다)
    keep = {f'{k}_{n}.png' for k, (c, _, _) in meta.items() for n in range(1, c + 1)}
    for f in os.listdir(DST):
        if (f.startswith('v6_origin') or f.startswith('origin_')) and f.endswith('.png') and f not in keep:
            os.remove(os.path.join(DST, f))
            print('지움', f)


if __name__ == '__main__':
    main(sys.argv[1:])
