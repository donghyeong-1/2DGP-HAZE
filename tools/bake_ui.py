"""UX1 (2026-12-09): pixelcore로 찍은 UI 그림 -> 게임 부품 ('core' 스킨). 타이틀 배경과 HUD·증강 카드 부품.

pixelcore(github.com/xikhar/pixelcore d6ed15e, MIT)는 브라우저(WebGL2)에서 빛을 계산하는 픽셀 아트 엔진이다(코드로 그린 그림).
엔진은 저장소에 넣지 않고 Claude Code 스킬 폴더(~/.claude/skills/pixelcore)의 것을 쓴다. 저장소에는 장면 코드
(tools/pixelcore/ui_<화면>/main.js)와 계획(DECISIONS.md)만 둔다. 굽는 순서는 tools/bake_room.py(PC1)와 같다.

  python tools/bake_ui.py setup  <작업 폴더> <화면>   pixelcore 프로젝트를 만들고 main.js를 넣는다 (화면: title, hud, cards, arena)
  python tools/bake_ui.py shoot  <작업 폴더> <화면> [이름,...]   빛 상태·부품마다 찍는다 -> <작업 폴더>/out/ (이름을 주면 그것만)
  python tools/bake_ui.py finish <작업 폴더> <화면>   찍은 그림 -> assets/ (알파, 자르기, 최근접 2배, 검사)
  python tools/bake_ui.py check                         게임 파일 검사만

규격: 게임은 1920x1080에 도트 2px. 그림은 절반 크기로 굽고 최근접 2배로 저장한다. 알파는 0/255만
(반투명은 게임이 그림 전체 불투명도로). pixelcore에는 알파 출력이 없다: depth 보기의 검은 px(아무것도 없는 곳 = 하늘)를 쓴다.

타이틀 (assets/backgrounds/title_core*.png): 같은 장면을 빛 상태만 바꿔 굽는다.
  title_core.png            평소 (밤, 등불·창 빛, 안개)
  title_core_flash_<n>.png  번쩍 (번개가 하늘 뒤에서 치는 빛: 밝은 하늘, 테두리 빛을 받은 실루엣) + 줄기 n
  title_core_bolt_<n>.png   줄기만 (평소 그림 위에 얹는다. 번쩍 판의 줄기와 같은 자리·같은 색)
  title_core_glow.png       잔광 (평소 그림 위에 옅게)
  title_core_flick_<k>.png  등불 깜빡임 k (평소 그림과 다른 px만, 나머지 알파 0)
줄기 모양·자리는 'mist' 판과 같다 (tools/make_ui_mist.py long_bolt: PixelLab 조각을 이어 붙인 것, R2 자리).

HUD·증강 카드 부품 (assets/ui/uk_<이름>.png, 같은 이름의 mist 부품 um_<이름>과 크기·모양이 같다):
  setup이 mist 부품의 알파와 색 역할(색마다 한 역할)을 parts.json으로 써서 tools/pixelcore/ui_parts/main.js에 넘기고,
  pixelcore가 역할마다 형태(테두리 = 가장자리 기울기, 막대 속 = 누운 원통)·재질(램프·결)로 칠한다. finish는 그 자리를 잘라
  mist와 같은 알파로 2배. 테두리 안쪽 한 줄(위·왼쪽 어둡게, 아래·오른쪽 조금 밝게)을 더해 판이 살짝 들어가 보이게 한다.
  고른 카드는 아래 안개 빛이 카드 아래쪽과 테두리 아래 변을 비춘다(계단식 띠).

결전 방 원경 (UX1-2, assets/backgrounds/far_origin_core.png, 1920x1080 RGB): 최종 보스 N-00의 결전 방에서 원경을 바꿀 그림
  (room.set_far, 화면에 고정, 중경 없이 한 장). 장면 코드 tools/pixelcore/arena_origin/main.js. 아직 게임에 쓰이지 않는다.
"""
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

SKILL = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'pixelcore')
BG = os.path.join(ROOT, 'assets', 'backgrounds')
UI = os.path.join(ROOT, 'assets', 'ui')
FLICK_FRAMES = 8                       # main.js FLICK 표와 같은 수
TITLE_SIZE = '960x540'
# 화면 -> (찍을 것: [(파일 이름, 쿼리, 보기들)])
SHOTS = {
    'title': [('night', '?light=night', 'final,depth,albedo,light')]
    + [(f'flash{n}', f'?light=flash&bolt={n}', 'final,light') for n in (1, 2, 3)]
    + [('glow', '?light=glow', 'final')]
    + [(f'flick{k}', f'?light=night&flick={k}', 'final') for k in range(FLICK_FRAMES)],
}
SHOTS['arena'] = [('arena', '', 'final,depth,albedo,light')]
SIZES = {'title': TITLE_SIZE, 'arena': TITLE_SIZE}
PART_SHOT = [('parts', '', 'albedo,depth')]     # 빛을 받지 않는 UI 부품: 톤 매핑 전 칠한 색 그대로
SHOTS['hud'] = PART_SHOT
SHOTS['cards'] = PART_SHOT
SCENE_DIR = {'title': 'ui_title', 'hud': 'ui_parts', 'cards': 'ui_parts', 'arena': 'arena_origin'}


def _node():
    return shutil.which('node') or 'node'


def _skill_script(name):
    # 스킬 폴더가 연결(junction)이면 실제 경로로 불러야 스크립트의 '직접 실행' 판별이 맞는다 (PC1)
    return os.path.join(os.path.realpath(SKILL), 'scripts', name)


def setup(work, screen):
    import json
    src = os.path.join(ROOT, 'tools', 'pixelcore', SCENE_DIR[screen])
    spec = part_spec(screen) if screen in PART_SETS else None
    size = f'{spec["size"][0]}x{spec["size"][1]}' if spec else SIZES.get(screen, TITLE_SIZE)
    if not os.path.exists(os.path.join(work, 'engine')):
        parent, name = os.path.split(os.path.abspath(work))
        os.makedirs(parent, exist_ok=True)
        subprocess.check_call([_node(), _skill_script('new-project.mjs'), name, '--kind', 'still', '--size', size], cwd=parent)
    if spec:
        with open(os.path.join(work, 'parts.json'), 'w', encoding='utf-8') as f:
            json.dump(spec, f)
    for f in ('main.js', 'DECISIONS.md'):
        if os.path.exists(os.path.join(src, f)):
            shutil.copy(os.path.join(src, f), os.path.join(work, f))
    print('setup ok', work)


PORTS = {'title': '8091', 'hud': '8092', 'cards': '8093', 'arena': '8094'}   # 작업 폴더마다 다른 포트 (shot.mjs는 포트가 다른 폴더를 띄우고 있으면 멈춘다)


def _env(screen='title'):
    env = dict(os.environ)
    env.setdefault('PX_PORT', PORTS[screen])
    env.setdefault('PX_GPU', 'vulkan')            # 이 PC(ANGLE D3D11)에서는 합성 셰이더가 링크되지 않았다. Vulkan은 된다 (PC1)
    c = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    if os.path.exists(c):
        env.setdefault('CHROME', c)
    return env


def shoot(work, screen, only=None):
    """only: 이름 몇 개만 다시 찍는다 (고치는 동안 평소 판만 볼 때)"""
    out = os.path.join(work, 'out')
    os.makedirs(out, exist_ok=True)
    for name, query, views in SHOTS[screen]:
        if only and name not in only:
            continue
        subprocess.check_call([_node(), _skill_script('shot.mjs'), 'index.html' + query, '--out', os.path.join('out', name + '.png'),
                               '--view', views, '--scale', '1', '--t', '0', '--strict'], cwd=work, env=_env(screen))
    print('shoot ok', out)


def _rgb(path):
    return np.asarray(Image.open(path).convert('RGB'))


def _up2(a):
    return a.repeat(2, 0).repeat(2, 1)


# ----- 결전 방 원경 (UX1-2) -----
ARENA = 'far_origin_core.png'


def finish_arena(work):
    a = _up2(_rgb(os.path.join(work, 'out', 'arena.png')))
    Image.fromarray(a, 'RGB').save(os.path.join(BG, ARENA), optimize=True)
    check_arena()
    print('저장', 'backgrounds/' + ARENA, os.path.getsize(os.path.join(BG, ARENA)) // 1024, 'KB')


def check_arena():
    """원경 검사: 1920x1080, 2px 격자, 빨강 없음(빨강은 보스의 색), 가운데 싸움 띠(화면 y 600~940)가 어둡다."""
    path = os.path.join(BG, ARENA)
    if not os.path.exists(path):
        return
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    assert a.shape[:2] == (1080, 1920)
    assert (a[0::2, 0::2] == a[1::2, 1::2]).all() and (a[0::2, 0::2] == a[0::2, 1::2]).all() and (a[0::2, 0::2] == a[1::2, 0::2]).all()
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    assert not ((r > g + 24) & (r > b + 24)).any(), '빨간 px'
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    band = lum[600:940]
    assert np.percentile(band, 95) < 60, np.percentile(band, 95)
    print('check ok arena', '띠 밝기 95%', round(float(np.percentile(band, 95)), 1), '평균', round(float(band.mean()), 1))


# ----- 타이틀 -----
def title_masks(out):
    """(하늘 2px 칸 마스크(화면 크기), 로고 실루엣 마스크(화면 크기)). 하늘 = 평소 장면 depth 보기의 검은 px."""
    import make_ui_mist as mu
    sky = _rgb(os.path.join(out, 'night_depth.png')).max(axis=2) == 0            # 절반 크기 -> 2배면 늘 2x2 칸 단위
    H, W = sky.shape[0] * 2, sky.shape[1] * 2
    logo = mu.logo_silhouette(H, W)
    sky2 = _up2(sky) & ~logo
    sky2 = sky2[0::2, 0::2] & sky2[1::2, 0::2] & sky2[0::2, 1::2] & sky2[1::2, 1::2]   # 로고 실루엣이 칸을 반만 덮으면 그 칸은 하늘이 아니다
    return _up2(sky2), logo


def _bolt(n, sky2):
    """판 n의 줄기: (줄기 색 rgb, 자리 slice, 보이는 마스크) — mist 판과 같은 조각·같은 자리·같은 색."""
    import make_ui_mist as mu
    b, box, on = mu.bolt_on_sky(n, sky2)
    rgb = b[:, :, :3].copy()
    for src, dst in mu.BOLT_COLORS.items():
        rgb[(b[:, :, :3] == src).all(axis=2)] = dst
    return rgb, box, on


def finish_title(work):
    import make_ui_mist as mu
    out = os.path.join(work, 'out')
    sky2, logo = title_masks(out)
    night = _up2(_rgb(os.path.join(out, 'night.png')))
    H, W = night.shape[:2]
    made = []

    def save(a, name, mode):
        Image.fromarray(a, mode).save(os.path.join(BG, name), optimize=True)
        made.append('backgrounds/' + name)

    save(night, 'title_core.png', 'RGB')
    for n in (1, 2, 3):
        plate = _up2(_rgb(os.path.join(out, f'flash{n}.png'))).copy()
        plate[logo] = mu.SILHOUETTE                         # 흰 하늘 위에서 로고를 받치는 어두운 실루엣 (mist R1과 같은 모양)
        rgb, box, on = _bolt(n, sky2)
        plate[box][on] = rgb[on]
        save(plate, f'title_core_flash_{n}.png', 'RGB')
        only = np.zeros((H, W, 4), np.uint8)
        only[box][on] = np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])[on]
        save(only, f'title_core_bolt_{n}.png', 'RGBA')
    glow = _up2(_rgb(os.path.join(out, 'glow.png')))
    # RGBA로 저장한다: RGB 그림은 실행 중 불투명도가 먹지 않는다 (make_ui_mist 잔광 판과 같은 이유)
    save(np.dstack([glow, np.full((H, W), 255, np.uint8)]), 'title_core_glow.png', 'RGBA')
    for k in range(FLICK_FRAMES):
        f = _up2(_rgb(os.path.join(out, f'flick{k}.png')))
        diff = (f != night).any(axis=2)
        f = np.where(diff[:, :, None], f, 0).astype(np.uint8)      # 알파 0 자리는 검게 (파일이 작아진다)
        save(np.dstack([f, np.where(diff, 255, 0).astype(np.uint8)]), f'title_core_flick_{k}.png', 'RGBA')
    check_title()
    for m in made:
        print('저장', m, os.path.getsize(os.path.join(ROOT, 'assets', m)) // 1024, 'KB')
    print('타이틀 판 합계', sum(os.path.getsize(os.path.join(ROOT, 'assets', m)) for m in made) // 1024, 'KB')
    return made


def check_title():
    """타이틀 판 검사: 크기, 알파 0/255, 2px 격자, 줄기 판 = 번쩍 판의 줄기, 번쩍 판의 줄기 밖에 줄기만큼 밝은 px 없음."""
    def png(name):
        return np.asarray(Image.open(os.path.join(BG, name)).convert('RGBA'))

    def grid(a):
        return (a[0::2, 0::2] == a[1::2, 0::2]).all() and (a[0::2, 0::2] == a[0::2, 1::2]).all() and (a[0::2, 0::2] == a[1::2, 1::2]).all()
    names = ['title_core.png', 'title_core_glow.png'] + [f'title_core_{k}_{n}.png' for k in ('flash', 'bolt') for n in (1, 2, 3)] \
        + [f'title_core_flick_{k}.png' for k in range(FLICK_FRAMES)]
    for name in names:
        a = png(name)
        assert a.shape[:2] == (1080, 1920), name
        assert set(np.unique(a[:, :, 3])) <= {0, 255}, name
        assert grid(a), name
    for n in (1, 2, 3):
        b, f = png(f'title_core_bolt_{n}.png'), png(f'title_core_flash_{n}.png')
        on = b[:, :, 3] > 0
        assert on.sum() > 2000, n
        assert (f[on][:, :3] == b[on][:, :3]).all(), n
        assert not ((f[:, :, :3] >= 200).all(axis=2) & ~on).any(), n
    print('check ok title')


# ----- HUD·증강 카드 부품 -----
WELL = (9, 12, 21)                                       # mist 판 바탕 (hud_kit.HUD_WELL, mutation_mode.MIST_WELL)
INSET_DARK = (4, 6, 11)                                  # 테두리 안쪽 위·왼쪽 한 줄 (판이 들어가 보이는 그늘)
INSET_LIGHT = (20, 25, 37)                               # 테두리 안쪽 아래·오른쪽 한 줄 (아래 가장자리가 받는 반사)
FRAME_TONES = ('line', 'dim', 'hot', 'red', 'cyan', 'gold', 'e1', 'e2', 'e3', 'crit', 'fade')
FILL_COLORS = ('red', 'orange', 'gray', 'cyan', 'white', 'boss', 'blue', 'violet', 'empty')
GLOW_FILLS = {'cyan': 110}                               # 빛나는 막대 속 (헤이즈 게이지): emis
HUD_MARKS = ('dash_on', 'dash_off', 'combo_on', 'combo_off', 'combo_fin', 'dot_off', 'wp_d_key_line', 'wp_d_key_hot',
             'wp_d_lv_e1', 'wp_d_lv_e2', 'wp_d_lv_e3', 'wp_d_lv_off', 'wp_row_combo_on', 'wp_row_combo_off', 'wp_row_combo_fin',
             'wp_row_socket_mix_line', 'wp_row_socket_mix_e1', 'wp_row_socket_mix_e2', 'wp_row_socket_mix_e3')
HUD_WELLS = ('wp_row_well_big', 'wp_row_well_small', 'wp_row_tag_well', 'wp_row_socket_mix_well')
CARD_RARITIES = ('common', 'rare', 'legendary', 'curse')
CARD_TINT = {'common': (238, 241, 245), 'rare': (46, 230, 214), 'legendary': (240, 180, 50), 'curse': (226, 58, 72)}
MIST_CYAN = (46, 230, 214)
PART_SETS = {
    'hud': lambda: [f'hud_frame_{t}' for t in FRAME_TONES] + ['hud_frame_crit_thick', 'hud_frame_fade_thick']
    + [f'fill_{c}_{h}' for c in FILL_COLORS for h in (8, 12, 16, 20, 24)] + list(HUD_MARKS) + list(HUD_WELLS),
    'cards': lambda: [f'card_{r}{h}' for r in CARD_RARITIES for h in ('', '_hot')] + [f'divider_{c}' for c in ('white', 'cyan', 'gold', 'red')]
    + ['step_on', 'step_off', 'mist_pool'],
}


def _hex(c):
    return (int(c[0]) << 16) | (int(c[1]) << 8) | int(c[2])


def _lumc(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _mist_dots(name):
    a = np.asarray(Image.open(os.path.join(UI, f'um_{name}.png')).convert('RGBA'))
    return a[::2, ::2]


def _gentle_ramp(c, d=(3, 3, 5)):
    """어두운 바탕용 좁은 램프 (결이 보일 듯 말 듯): 기준 색에서 d씩."""
    return [_hex(np.clip(np.array(c) + k * np.array(d), 0, 255)) for k in range(-3, 4)]


def _mix(c, t, k):
    return tuple(int(round(c[i] + (t[i] - c[i]) * k)) for i in range(3))


LIT_K, DARK_K = 0.30, 0.30                               # 위 가장자리는 흰색 쪽으로, 아래 가장자리는 남색 쪽으로
DEEP = (6, 8, 16)


def _edge_shade(a):
    """mist 부품 -> 픽셀마다 (색, 종류). 밝은 선은 위가 비면 밝게, 아래가 비면 어둡게 (빛이 위에서 온다).
    어두운 속(밝기 40 아래)은 결 무늬를 입힌다."""
    h, w = a.shape[:2]
    m = a[:, :, 3] > 0
    out = {}

    def other(yy, xx, c):
        if not (0 <= yy < h and 0 <= xx < w) or not m[yy, xx]:
            return True
        return _lumc(a[yy, xx, :3]) < _lumc(c) - 30
    for y in range(h):
        for x in range(w):
            if not m[y, x]:
                continue
            c = tuple(int(v) for v in a[y, x, :3])
            if _lumc(c) < 40:
                out[y, x] = (c, 'grain')
                continue
            up, down = other(y - 1, x, c), other(y + 1, x, c)
            left, right = other(y, x - 1, c), other(y, x + 1, c)
            if up and down:                                   # 도트 1칸 가로선 (테두리 위·아래 변): 부품 위쪽 절반이면 위 변
                up, down = (True, False) if y < h / 2 else (False, True)
            if up and not down:
                c2 = _mix(c, (255, 255, 255), LIT_K)
            elif down and not up:
                c2 = _mix(c, DEEP, DARK_K)
            elif right and not left:
                c2 = _mix(c, DEEP, DARK_K * 0.5)
            else:
                c2 = c
            out[y, x] = (c2, 'line')
    return out


def _roles_from(pixels, h, w, emis=None):
    """{(y, x): (색, 종류)} -> (역할 번호 그림, 역할 목록)."""
    idx = np.full((h, w), -1, int)
    keys = {}
    roles = []
    for (y, x), (c, kind) in sorted(pixels.items()):
        k = (c, kind)
        if k not in keys:
            keys[k] = len(roles)
            if kind == 'grain':
                roles.append(dict(color=_hex(c), form='flat', shade=0, pattern='grain', ramp=_gentle_ramp(c), vary=0.6))
            elif kind == 'glow':
                roles.append(dict(color=_hex(c), form='flat', shade=0, pattern='streaks', ramp=_gentle_ramp(c, (10, 9, 9)),
                                  vary=0.3, emis=(emis or 100)))
            else:
                roles.append(dict(color=_hex(c), form='flat', shade=0, ramp=[_hex(c)] * 7))
        idx[y, x] = keys[k]
    return idx, roles


def _fill_rows(main, n, color):
    """막대 속 세로 단면 (n 도트): 맨 위 반사 한 줄, 그 아래 옅은 한 줄(n>=5), 몸통 기본 색, 아래 어두운 한 줄(n>=4)과
    그 위 조금 어두운 한 줄(n>=8). 유리관 안의 빛나는 기체(헤이즈)는 몸통에 흐름 결."""
    rows = []
    for j in range(n):
        if color == 'empty':
            c = _mix(main, (90, 100, 120), 0.22) if j == 0 else _mix(main, DEEP, 0.35) if j == n - 1 and n >= 4 else main
            rows.append((c, 'grain' if 0 < j < n - 1 else 'line'))
            continue
        if j == 0:
            c = _mix(main, (255, 255, 255), 0.45)
        elif j == 1 and n >= 5:
            c = _mix(main, (255, 255, 255), 0.16)
        elif j == n - 1 and n >= 4:
            c = _mix(main, DEEP, 0.38)
        elif j == n - 2 and n >= 8:
            c = _mix(main, DEEP, 0.16)
        else:
            c = main
        rows.append((c, 'glow' if color in GLOW_FILLS and c == main else 'line'))
    return rows


def _part(name):
    """부품 하나의 (역할 번호 그림, 역할 목록)."""
    a = _mist_dots(name)
    h, w = a.shape[:2]
    if name == 'mist_pool':
        return _mist_pool(h, w)
    if name.startswith('fill_'):
        color = name.split('_')[1]
        main = tuple(int(v) for v in a[h - 1, 0, :3])            # 아래 줄 = 막대 기본 색 (위 한 줄은 mist의 밝은 줄)
        px = {(y, x): rc for y, rc in enumerate(_fill_rows(main, h, color)) for x in range(w)}
        return _roles_from(px, h, w, GLOW_FILLS.get(color))
    if name in HUD_WELLS:
        px = {(y, x): (tuple(int(v) for v in a[y, x, :3]), 'grain') for y in range(h) for x in range(w) if a[y, x, 3]}
        return _roles_from(px, h, w)
    px = _edge_shade(a)
    if name.startswith('hud_frame_') and not name.endswith('_thick'):     # 안쪽 한 줄: 위·왼쪽 그늘, 아래·오른쪽 반사
        for x in range(1, w - 1):
            px[1, x] = (INSET_DARK, 'line')
        for y in range(2, h - 1):
            px[y, 1] = (INSET_DARK, 'line')
        for x in range(2, w - 1):
            px[h - 2, x] = (INSET_LIGHT, 'line')
        for y in range(2, h - 2):
            px[y, w - 2] = (INSET_LIGHT, 'line')
    if name.startswith('card_') and name.endswith('_hot'):
        _card_glow(px, h, w)
    return _roles_from(px, h, w)


def _mist_pool(h, w):
    """고른 카드 아래 헤이즈 안개 (108x20 도트): 밝기 네 단의 덩이가 가로로 퍼진다. 가장자리는 들쭉날쭉하고(원판처럼 보이지 않게),
    바깥 단은 성긴 점과 가로 김 줄기. 계단식, 반투명 없음."""
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cx, cy = (w - 1) / 2, h * 0.42
    t = np.linspace(0, 1, w)
    wob = sum(np.sin(2 * np.pi * (k * t + rng.random())) / k for k in (2, 3, 5, 8)) * 0.22     # 가로를 따라 부푼 곳·꺼진 곳
    bands = [((w * 0.48, h * 0.46), (14, 120, 118)), ((w * 0.36, h * 0.30), (24, 150, 144)),
             ((w * 0.21, h * 0.20), (46, 230, 214)), ((w * 0.08, h * 0.11), (160, 248, 238))]
    idx = np.full((h, w), -1, int)
    roles = []
    for i, ((rx, ry), c) in enumerate(bands):
        r = ((xx - cx) / rx) ** 2 + ((yy - cy) / (ry * (1 + wob[None, :]))) ** 2
        inside = r <= 1
        if i == 0:                                            # 가장 바깥: 성긴 점 (절반쯤 비운다)
            inside &= rng.random((h, w)) < 0.45
        idx[inside] = i
        roles.append(dict(color=_hex(c), form='flat', shade=0, emis=40 + i * 40, ramp=[_hex(c)] * 7))
    for _ in range(7):                                        # 가로 김 줄기 (1도트 높이, 바깥 단 색)
        y = int(rng.integers(2, h - 2))
        x0 = int(rng.integers(4, w // 2 - 10)) if rng.random() < 0.5 else int(rng.integers(w // 2 + 4, w - 22))
        ln = int(rng.integers(6, 16))
        seg = idx[y, x0:x0 + ln]
        seg[seg < 0] = 1 if abs(y - cy) < h * 0.25 else 0
    return idx, roles


def _card_glow(px, h, w):
    """고른 카드: 아래 안개 빛이 테두리 아래 변을 밝히고, 카드 아래쪽 안 바탕을 청록 계단식 띠 셋으로 밝힌다."""
    for (y, x), (c, kind) in list(px.items()):              # 아래 변 한 줄과 그 바로 위 옆 변 끝만 밝게 (색은 등급 색 그대로:
        if kind == 'line' and (y == h - 1 or (y >= h - 7 and (x == 0 or x == w - 1))):   # 청록을 섞으면 금·빨강이 초록·회색으로 흐려졌다)
            px[y, x] = (_mix(c, (255, 255, 255), 0.35), kind)
    y0 = h - 2
    for bh, k in ((4, 0.16), (5, 0.10), (6, 0.05)):           # 아래가 가장 밝다
        c = _mix(WELL, MIST_CYAN, k)
        for y in range(y0 - bh + 1, y0 + 1):
            for x in range(1, w - 1):
                if (y, x) not in px:
                    px[y, x] = (c, 'line')
        y0 -= bh


def part_spec(screen):
    """부품을 선반에 놓는다 (2도트 간격): {size, parts: [{name, x, y, w, h, mask, roles}]}."""
    names = PART_SETS[screen]()
    built = [(n,) + _part(n) for n in names]
    width = max(i.shape[1] for _n, i, _r in built) + 4
    x = y = 2
    shelf = 0
    parts = []
    for n, idx, roles in sorted(built, key=lambda t: -t[1].shape[0]):
        h, w = idx.shape
        if x + w + 2 > width:
            x, y, shelf = 2, y + shelf + 2, 0
        chars = '0123456789abcdefghijklmnopqrstuvwxyz'
        mask = [''.join('.' if v < 0 else chars[v] for v in row) for row in idx]
        parts.append(dict(name=n, x=x, y=y, w=w, h=h, mask=mask, roles=roles))
        x += w + 2
        shelf = max(shelf, h)
    H = y + shelf + 2
    return {'size': [width + width % 2, H + H % 2], 'parts': parts}


def finish_parts(work, screen):
    """찍은 부품 판 -> assets/ui/uk_<이름>.png (mist와 같은 알파, 최근접 2배)."""
    import json
    with open(os.path.join(work, 'parts.json'), encoding='utf-8') as f:
        spec = json.load(f)
    shot = _rgb(os.path.join(work, 'out', 'parts_albedo.png'))     # shot.mjs: 보기마다 <이름>_<보기>.png
    made = []
    for p in spec['parts']:
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        alpha = np.array([[0 if ch == '.' else 255 for ch in row] for row in p['mask']], np.uint8)
        rgb = shot[y:y + h, x:x + w].copy()
        rgb[alpha == 0] = 0
        a = _up2(np.dstack([rgb, alpha]))
        name = f'uk_{p["name"]}.png'
        Image.fromarray(a, 'RGBA').save(os.path.join(UI, name), optimize=True)
        made.append('ui/' + name)
    print(screen, '부품', len(made), '개', sum(os.path.getsize(os.path.join(ROOT, 'assets', m)) for m in made) // 1024, 'KB')
    return made


def main(argv):
    if not argv or argv[0] not in ('setup', 'shoot', 'finish', 'check'):
        print(__doc__)
        return 1
    cmd = argv[0]
    if cmd == 'check':
        check_title()
        check_arena()
        return 0
    work, screen = argv[1], argv[2]
    if cmd == 'setup':
        setup(work, screen)
    elif cmd == 'shoot':
        shoot(work, screen, argv[3].split(',') if len(argv) > 3 else None)
    elif cmd == 'finish':
        if screen == 'title':
            finish_title(work)
        elif screen == 'arena':
            finish_arena(work)
        else:
            finish_parts(work, screen)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
