"""구운 방 그림 만들기 (PC1, 2026-12-09): 방 템플릿 격자 -> pixelcore 입력, pixelcore로 찍은 그림 -> 게임 파일.

pixelcore(github.com/xikhar/pixelcore d6ed15e, MIT)는 브라우저(WebGL2)에서 빛을 계산하는 픽셀 아트 엔진이다. 게임(pico2d) 안에서는
돌 수 없으므로 미리 구운 PNG를 쓴다. 엔진은 저장소에 넣지 않고 Claude Code 스킬 폴더(~/.claude/skills/pixelcore)의 것을 쓴다.
저장소에는 장면 코드(tools/pixelcore/<템플릿>/main.js)와 계획(DECISIONS.md)만 둔다.

  python tools/bake_room.py setup <작업 폴더> [템플릿] [테마]   pixelcore 프로젝트를 만들고 main.js·room.json을 넣는다
  python tools/bake_room.py shoot <작업 폴더>                     장면을 찍는다 (방·빛 탐침·원경·중경, 보기 여럿) -> <작업 폴더>/out/
  python tools/bake_room.py finish <작업 폴더> [템플릿] [테마]     찍은 그림 -> assets/rooms/, assets/backgrounds/ (알파 가려내기, 최근접 2배, 검사)
  python tools/bake_room.py check [템플릿] [테마]                 게임 파일 검사만 (격자와 맞는지, 격자 해시가 낡았는지)

규격: 게임은 1920x1080에 도트 2px. 방 그림은 절반 크기(칸 하나 = 30px)로 굽고 최근접 2배로 저장한다.
pixelcore에는 알파 출력이 없다: 방만 찍은 장면의 depth 보기에서 검은 px(아무것도 없는 곳)를 투명으로 본다.
얇은 발판은 따로 뗀다(plankmask 장면의 depth): 무너지는 발판(devices.Crumble)이 사라질 때 게임이 그 칸만 빼고 그린다.
문 막이(plug 장면: 문 칸을 벽으로 채운 방)는 이어진 방이 없는 문 칸에 잘라 쓴다.
빛 지도를 켜면 방 그림 위에도 빛 지도가 곱해지므로, 방·발판·문 막이는 빛 지도로 미리 나눈 판(_lm)을 따로 둔다
(곱하면 pixelcore가 구운 그대로 돌아온다). 원경·중경은 화면에 붙어 있어 나누지 않는다: 등 둘레는 밝게, 먼 곳은 어둡게 덮인다.
빛 지도는 '빛 탐침' 장면(방의 빈 칸을 캐릭터 깊이의 회색 판으로 채운 것)의 lightstops 보기(빛을 로그 눈금으로, 잘리지 않음)를
되돌려 빛 세기로 바꾼 뒤 곱하기용 그림으로 만든다(바닥값 LIGHT_FLOOR, 기준 빛 LIGHT_REF에서 흰색).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))

SKILL = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'pixelcore')
CELL = 30                       # 격자 한 칸의 그림 px (게임 60px = 도트 2px)
SCALE = 2
# 빛 지도: 탐침 판이 받은 빛 L을 곱하기 값으로. L >= LIGHT_REF면 흰색(그대로), 가장 어두운 곳도 LIGHT_FLOOR 아래로는 내려가지 않는다
LIGHT_REF = 0.8
LIGHT_FLOOR = 0.42              # 선형 값 (sRGB로 약 0.68: 가장 어두운 구석에서도 캐릭터 밝기의 2/3은 남는다)
LIGHT_BLUR = 10                 # 빛 지도를 흐리는 반지름(그림 px): 덩이가 등빛을 가린 날카로운 그림자 쐐기가 배경 위에 각진 도형으로 보이지 않게
LIGHT_TINT = 0.55               # 빛의 색(등불의 따뜻함, 문의 찬빛)을 얼마나 남길지 (0 회색, 1 그대로)
# lightstops 보기의 눈금 (pixelcore gfx/passes/lut.js LIGHT_VIEW_STOPS·LIGHT_VIEW_TOP): v = (log2(luma) - TOP) / STOPS + 1
LV_STOPS, LV_TOP = 9.0, 3.0     # pixelcore gfx/shaders/lut.glsl.js LIGHT_VIEW_STOPS, LIGHT_VIEW_TOP
PARTS = {   # part -> (shot.mjs 보기들)
    # 첫 보기는 <part>.png, 나머지는 <part>_<보기>.png 로 저장된다 (shot.mjs)
    'room': 'final,depth', 'plankmask': 'final,depth', 'plug': 'final,depth', 'probe': 'final,lightstops', 'far': 'final', 'mid': 'final,depth', 'all': 'final,albedo,light,depth,normal,prelut',
}


def _node():
    return shutil.which('node') or 'node'


def _skill_script(name):
    # 스킬 폴더가 연결(junction)이면 실제 경로로 불러야 스크립트의 '직접 실행' 판별이 맞는다 (PC1에서 찾음)
    return os.path.join(os.path.realpath(SKILL), 'scripts', name)


def room_rows(template):
    path = os.path.join(ROOT, 'data', 'rooms', template + '.txt')
    with open(path, encoding='utf-8') as f:
        return [line.rstrip('\r') for line in f.read().split('\n') if line.strip('\r') != '']


def grid_hash(template):
    """격자의 해시: 템플릿을 고치면 바뀐다 (구운 그림이 낡았는지 알 수 있게 그림 옆에 적어 둔다)."""
    return hashlib.sha1('\n'.join(room_rows(template)).encode('utf-8')).hexdigest()[:16]


def room_spec(template, theme):
    """pixelcore에 넘길 방 정보: 격자, 칸 크기, 게임이 이 방에 놓는 등(전구) 자리를 그림 px로."""
    from room import Room
    room = Room.load(template, {'L', 'R'}, False, theme)
    h = room.height
    lamps = []
    for p in room.anim_props + room.decor_props:
        key = p.name.split('_', 1)[1]
        import atmosphere
        if key not in atmosphere.LIGHT_COLORS:
            continue
        # 소품 그림의 위·아래 끝(세계 좌표는 y가 위로) -> 그림 px(y가 아래로, 절반 크기)
        lamps.append({'name': p.name, 'x': round((p.left + p.w / 2) / SCALE), 'top': round((h - (p.bottom + p.h)) / SCALE),
                      'bottom': round((h - p.bottom) / SCALE)})
    return {'template': template, 'theme': theme, 'cell': CELL, 'rows': room.rows, 'hash': grid_hash(template),
            'size': [room.cols * CELL, room.nrows * CELL], 'lamps': lamps}


def setup(work, template='pillars_08', theme='cell'):
    src = os.path.join(ROOT, 'tools', 'pixelcore', template)
    if not os.path.exists(os.path.join(work, 'engine')):
        parent, name = os.path.split(os.path.abspath(work))
        os.makedirs(parent, exist_ok=True)
        subprocess.check_call([_node(), _skill_script('new-project.mjs'), name, '--kind', 'still', '--size', '990x540'], cwd=parent)
    for f in ('main.js', 'DECISIONS.md'):
        if os.path.exists(os.path.join(src, f)):
            shutil.copy(os.path.join(src, f), os.path.join(work, f))
    with open(os.path.join(work, 'room.json'), 'w', encoding='utf-8') as f:
        json.dump(room_spec(template, theme), f, ensure_ascii=False, indent=1)
    print('setup ok', work)


def shoot(work):
    """장면을 부분마다 찍는다: <work>/out/<part>.png (+ _depth, _lightstops …). 서버는 shot.mjs가 알아서 띄운다(localhost)."""
    env = dict(os.environ)
    env.setdefault('PX_GPU', 'vulkan')            # 이 PC(ANGLE D3D11)에서는 합성 셰이더가 링크되지 않았다. Vulkan은 된다 (PC1)
    for c in (r'C:\Program Files\Google\Chrome\Application\chrome.exe',):
        if os.path.exists(c):
            env.setdefault('CHROME', c)
    out = os.path.join(work, 'out')
    os.makedirs(out, exist_ok=True)
    for part, views in PARTS.items():
        subprocess.check_call([_node(), _skill_script('shot.mjs'), f'index.html?part={part}', '--out', os.path.join('out', part + '.png'),
                               '--view', views, '--t', '0', '--strict'], cwd=work, env=env)
    print('shoot ok', out)


def _decode_lightstops(img):
    """lightstops 보기 -> 빛(선형 rgb, float). v = clamp((log2(luma) - TOP) / STOPS + 1), 색 = v x srgb(x / max)."""
    import numpy as np
    c = np.asarray(img.convert('RGB')).astype(np.float64) / 255.0
    v = c.max(axis=2)
    safe = np.maximum(v, 1e-6)[..., None]
    hue_srgb = np.clip(c / safe, 0, 1)
    hue = np.where(hue_srgb <= 0.04045, hue_srgb / 12.92, ((hue_srgb + 0.055) / 1.055) ** 2.4)   # x / max (선형)
    lum_h = hue @ np.array([0.2126, 0.7152, 0.0722])
    luma = 2.0 ** ((v - 1.0) * LV_STOPS + LV_TOP)
    luma = np.where(v <= 0, 0.0, luma)
    return hue * (luma / np.maximum(lum_h, 1e-6))[..., None]


def _dilate_fill(values, known):
    """known이 아닌 px를 가까운 known px의 값으로 채운다 (벽 속 빛 지도 값: 캐릭터가 벽에 겹칠 때 튀지 않게)."""
    import numpy as np
    v, k = values.copy(), known.copy()
    for _ in range(64):
        if k.all():
            break
        acc = np.zeros_like(v)
        cnt = np.zeros(k.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sv = np.roll(v, (dy, dx), axis=(0, 1))
            sk = np.roll(k, (dy, dx), axis=(0, 1))
            acc += sv * sk[..., None]
            cnt += sk
        grow = (~k) & (cnt > 0)
        v[grow] = acc[grow] / cnt[grow][:, None]
        k = k | grow
    return v


def _opaque(depth_png):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(depth_png).convert('RGB')).max(axis=2) > 0


def _door_mask(template, shape):
    """문 칸(L R U D)의 그림 px 자리."""
    import numpy as np
    m = np.zeros(shape, bool)
    for r, line in enumerate(room_rows(template)):
        for c, ch in enumerate(line):
            if ch in 'LRUD':
                m[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = True
    return m


def _divide(rgb, lmap, mask):
    """빛 지도로 미리 나눈 색: 게임이 빛 지도를 곱하면 구운 색으로 돌아온다 (8비트 sRGB끼리, SDL 곱하기와 같은 셈)."""
    import numpy as np
    q = rgb.astype(np.float64) / np.maximum(lmap.astype(np.float64), 1.0) * 255.0
    return np.where(mask[..., None], np.clip(q + 0.5, 0, 255), 0).astype(np.uint8)


def _limit_colors(img, n=256):
    """불투명 px의 색이 n개를 넘으면 n색으로 줄인다 (미리 나눈 판은 팔레트 밖 색이 생긴다). 알파는 그대로."""
    import numpy as np
    from PIL import Image
    a = np.asarray(img)
    op = a[:, :, 3] == 255
    if len(np.unique(a[op][:, :3], axis=0)) <= n:
        return img
    q = Image.fromarray(a[:, :, :3], 'RGB').quantize(n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    out = np.dstack([np.asarray(q), a[:, :, 3]])
    out[~op, :3] = 0
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


def _up2(img):
    from PIL import Image
    return img.resize((img.width * SCALE, img.height * SCALE), Image.NEAREST)


def finish(work, template='pillars_08', theme='cell'):
    """찍은 그림 -> 게임 파일. 방 그림(알파 0/255), 빛 지도, 원경, 중경, 그리고 격자 해시를 적은 json."""
    import numpy as np
    from PIL import Image
    out = os.path.join(work, 'out')
    rooms = os.path.join(ROOT, 'assets', 'rooms')
    os.makedirs(rooms, exist_ok=True)
    name = f'{template}_{theme}'
    # 방 그림: 방만 찍은 장면의 depth 보기에서 검은 px = 아무것도 없는 곳 = 투명. 발판 자리(plankmask)는 따로
    final = np.asarray(Image.open(os.path.join(out, 'room.png')).convert('RGB'))
    solid = _opaque(os.path.join(out, 'room_depth.png'))
    plank = _opaque(os.path.join(out, 'plankmask_depth.png')) & solid
    plug_rgb = np.asarray(Image.open(os.path.join(out, 'plug.png')).convert('RGB'))
    plug_solid = _opaque(os.path.join(out, 'plug_depth.png'))
    door = _door_mask(template, solid.shape)
    # 빛 지도: 탐침 판이 받은 빛 -> 곱하기 값 (sRGB 8비트. SDL 곱하기는 저장된 값끼리 곱한다)
    light = _decode_lightstops(Image.open(os.path.join(out, 'probe_lightstops.png')))
    light = _dilate_fill(light, ~solid)
    lum = light @ np.array([0.2126, 0.7152, 0.0722])
    level = np.clip(lum / LIGHT_REF, LIGHT_FLOOR, 1.0)
    hue = light / np.maximum(light.max(axis=2, keepdims=True), 1e-6)
    tint = 1.0 - LIGHT_TINT * (1.0 - hue)
    mult = np.clip(level[..., None] * tint, 0, 1)
    srgb = np.where(mult <= 0.0031308, mult * 12.92, 1.055 * mult ** (1 / 2.4) - 0.055)
    lmap = (srgb * 255 + 0.5).astype(np.uint8)
    from PIL import ImageFilter
    lmap = np.asarray(Image.fromarray(lmap, 'RGB').filter(ImageFilter.GaussianBlur(LIGHT_BLUR)))
    _up2(Image.fromarray(lmap, 'RGB')).save(os.path.join(rooms, name + '_light.png'))
    for suffix, rgb, mask in (('', final, solid & ~plank), ('_planks', final, plank), ('_plug', plug_rgb, plug_solid & door)):
        for lm in ('', '_lm'):
            px = rgb if not lm else _divide(rgb, lmap, mask)
            rgba = np.dstack([px, np.where(mask, 255, 0).astype(np.uint8)])
            rgba[~mask, :3] = 0
            _up2(_limit_colors(Image.fromarray(rgba, 'RGBA'))).save(os.path.join(rooms, name + suffix + lm + '.png'))
    # 원경(화면 고정)·중경(시차, 가로로 이어 붙음): 지금 그림과 이름이 겹치지 않게 _pc. 빛 지도를 켜면 배경도 곱해지므로,
    # 방의 빈 칸에서 빛 지도의 가운데 값만큼 미리 밝힌 판(_lm)을 따로 둔다 (등 둘레는 조금 더 밝게, 먼 곳은 원래대로 보인다)
    bg = os.path.join(ROOT, 'assets', 'backgrounds')
    bg_gain = 255.0 / float(np.median(lmap.max(axis=2)[~solid]))
    far_rgb = np.asarray(Image.open(os.path.join(out, 'far.png')).convert('RGB'))
    mf = np.asarray(Image.open(os.path.join(out, 'mid.png')).convert('RGB'))
    md = _opaque(os.path.join(out, 'mid_depth.png'))
    for lm, gain in (('', 1.0), ('_lm', bg_gain)):
        far = np.clip(far_rgb.astype(np.float64) * gain + 0.5, 0, 255).astype(np.uint8)
        _up2(_limit_colors(Image.fromarray(np.dstack([far, np.full(far.shape[:2], 255, np.uint8)]), 'RGBA'))).convert('RGB')             .save(os.path.join(bg, f'far_{theme}_pc{lm}.png'))
        mid = np.clip(mf.astype(np.float64) * gain + 0.5, 0, 255).astype(np.uint8)
        mid = np.dstack([mid, np.where(md, 255, 0).astype(np.uint8)])
        mid[~md, :3] = 0
        _up2(_limit_colors(Image.fromarray(mid, 'RGBA'))).save(os.path.join(bg, f'mid_{theme}_pc{lm}.png'))
    meta = {'template': template, 'theme': theme, 'grid_hash': grid_hash(template), 'cell': CELL, 'scale': SCALE,
            'light_ref': LIGHT_REF, 'light_floor': LIGHT_FLOOR, 'light_tint': LIGHT_TINT, 'light_blur': LIGHT_BLUR, 'bg_gain': round(bg_gain, 3),
            'far': f'backgrounds/far_{theme}_pc.png', 'mid': f'backgrounds/mid_{theme}_pc.png',
            'made_with': 'pixelcore (github.com/xikhar/pixelcore d6ed15e, MIT) + tools/pixelcore/' + template + '/main.js, code-drawn',
            'lamps': room_spec(template, theme)['lamps']}
    with open(os.path.join(rooms, name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print('finish ok', name, '| 불투명', round(float(solid.mean()) * 100, 1), '% | 발판', int(plank.sum()), 'px | 빛 지도 평균(sRGB)',
          round(float(lmap.mean()) / 255, 3))
    check(template, theme)


def check(template='pillars_08', theme='cell'):
    """게임 파일이 격자와 맞는지 (tests/test_baked_room.py와 같은 검사를 사람이 읽게 출력)."""
    sys.path.insert(0, os.path.join(ROOT, 'tests'))
    import test_baked_room as t
    for fn in (t.check_grid_match, t.check_pixels, t.check_fresh):
        fn(template, theme)
        print('ok', fn.__name__)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'setup':
        setup(*sys.argv[2:5])
    elif cmd == 'shoot':
        shoot(sys.argv[2])
    elif cmd == 'finish':
        finish(*sys.argv[2:5])
    elif cmd == 'check':
        check(*sys.argv[2:4])
    elif cmd == 'spec':
        print(json.dumps(room_spec(*(sys.argv[2:4] or ['pillars_08', 'cell'])), ensure_ascii=False))
    else:
        raise SystemExit(__doc__)
