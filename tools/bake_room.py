"""구운 방 그림 만들기 (PC1 2026-12-09 시험 -> M2 2026-12-10 테마 단위): 방 템플릿 격자 -> pixelcore 장면 -> 게임 파일.

pixelcore(github.com/xikhar/pixelcore d6ed15e, MIT)는 브라우저(WebGL2)에서 빛을 계산하는 픽셀 아트 엔진이다. 게임(pico2d) 안에서는
돌 수 없으므로 미리 구운 PNG를 쓴다. 엔진은 저장소에 넣지 않고 Claude Code 스킬 폴더(~/.claude/skills/pixelcore)의 것을 쓴다.
저장소에는 테마마다 장면 코드 하나(tools/pixelcore/room_<테마>/main.js)와 계획(DECISIONS.md)만 둔다. 장면은 ?room=<템플릿>으로
방 격자(rooms/<템플릿>.json, 이 도구가 쓴다)를 읽어 그 방을 그린다. 방마다 장면을 복사하지 않는다. 사용법은 tools/pixelcore/README.md.

  python tools/bake_room.py combos [테마] [--runs N]          판 생성기가 실제로 만드는 (템플릿, 테마) 조합과 구운 것/안 구운 것
  python tools/bake_room.py bake <테마> [템플릿 ...] [옵션]     테마의 방을 굽는다 (템플릿을 안 적으면 그 테마의 조합 전부 + 원경·중경)
        --no-bg      원경·중경은 다시 굽지 않는다        --bg-only  원경·중경만
        --look       방마다 보기용 합친 그림(all)도 찍는다 -> <작업 폴더>/out/<템플릿>/all.png
        --work DIR   pixelcore 작업 폴더 (기본: 임시 폴더/haze_bake/<테마>)
  python tools/bake_room.py check [테마]                       구운 게임 파일 검사 (격자와 맞는지, 격자 해시, 픽셀 규칙)
  python tools/bake_room.py spec <템플릿> [테마]               장면에 넘기는 방 정보(json) 출력

규격: 게임은 1920x1080에 도트 2px. 방 그림은 절반 크기(칸 하나 = 30px)로 굽고 최근접 2배로 저장한다.
pixelcore에는 알파 출력이 없다: 방만 찍은 장면의 depth 보기에서 검은 px(아무것도 없는 곳)를 투명으로 본다.
얇은 발판은 따로 뗀다(plankmask 장면의 depth): 무너지는 발판(devices.Crumble)이 사라질 때 게임이 그 칸만 빼고 그린다.
문 막이(plug 장면: 문 칸을 벽으로 채운 방)는 이어진 방이 없는 문 칸에 잘라 쓴다.
PC1의 빛 지도(캐릭터 위에 곱하는 그림)는 M2에서 뺐다: 효과가 작고 파일이 두 배가 되며, 큰 방(카메라가 움직이는 방)에서
'미리 밝힌 배경' 가정이 깨진다. 방의 빛은 구운 그림 안에만 있고 캐릭터는 게임의 빛(src/light.py)을 받는다.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))

SKILL = os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'pixelcore')
CELL = 30                       # 격자 한 칸의 그림 px (게임 60px = 도트 2px)
SCALE = 2
# shot.mjs: 첫 보기는 <part>.png, 나머지는 <part>_<보기>.png 로 저장된다
ROOM_PARTS = {'room': 'final,depth', 'plankmask': 'final,depth', 'plug': 'final,depth'}   # 방마다 찍는 부분 -> 보기
BG_PARTS = {'far': 'final', 'mid': 'final,depth'}                                           # 테마마다 한 번
LOOK_PART = {'all': 'final'}                                                                 # 보기용 (원경·중경·방을 합친 것)


def _node():
    return shutil.which('node') or 'node'


def _skill_script(name):
    # 스킬 폴더가 연결(junction)이면 실제 경로로 불러야 스크립트의 '직접 실행' 판별이 맞는다 (PC1에서 찾음)
    return os.path.join(os.path.realpath(SKILL), 'scripts', name)


def scene_dir(theme):
    return os.path.join(ROOT, 'tools', 'pixelcore', f'room_{theme}')


def room_rows(template):
    path = os.path.join(ROOT, 'data', 'rooms', template + '.txt')
    with open(path, encoding='utf-8') as f:
        return [line.rstrip('\r') for line in f.read().split('\n') if line.strip('\r') != '']


def grid_hash(template):
    """격자의 해시: 템플릿을 고치면 바뀐다 (구운 그림이 낡았는지 알 수 있게 그림 옆에 적어 둔다)."""
    return hashlib.sha1('\n'.join(room_rows(template)).encode('utf-8')).hexdigest()[:16]


def room_seed(template):
    """방 씨앗: 템플릿 이름의 crc32 (다시 구워도 같은 그림, 방마다 다른 그림)."""
    return zlib.crc32(template.encode('utf-8'))


# ---------------------------------------------------------------- 조합 세기
def combos(theme=None, runs=300):
    """판 생성기(stage.Stage)가 실제로 만드는 (템플릿, 테마) 조합. {(템플릿, 테마): 그 조합이 나온 판의 비율}.
    시드 runs개로 판을 만들어 세고, 전투방은 그 자리에 올 수 있는 모양(원래 + COMBAT_VARIANTS 중 문이 맞는 것)과
    큰 방(BIG_ROOMS, 좌우 문만 쓰는 전투방이고 구역에 큰 방이 있으면) 전부를 비율 0으로라도 더한다: 드문 조합도 빠지지 않게."""
    import random
    import config
    import stage
    seen = {}
    for seed in range(runs):
        here = set()                                   # 판 하나(구역 1~3) 안에서 나온 조합
        for name in ('stage1', 'stage2', 'stage3'):
            random.seed(seed)
            st = stage.Stage(None, seed=seed, name=name)
            for c, info in st.layout.items():
                th = st.theme_of(info)
                here.add((st.template_of(c), th))
                if st.type_of(c) == 'combat':
                    need = st.links_of(c)
                    for v in (info['template'],) + stage.COMBAT_VARIANTS:
                        if v == info['template'] or need <= stage.template_exits(v):
                            seen.setdefault((v, th), 0)
                    if config.BIG_ROOMS_PER_ZONE.get(name, 0) and need <= {'L', 'R'}:
                        for v in stage.BIG_ROOMS:
                            seen.setdefault((v, th), 0)
        for k in here:
            seen[k] = seen.get(k, 0) + 1
    out = {k: v / runs for k, v in seen.items() if theme is None or k[1] == theme}
    return dict(sorted(out.items(), key=lambda kv: (kv[0][1], -kv[1], kv[0][0])))


def baked_list(theme=None):
    """assets/rooms/에 구워 둔 (템플릿, 테마)."""
    d = os.path.join(ROOT, 'assets', 'rooms')
    if not os.path.isdir(d):
        return []
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith('.json'):
            with open(os.path.join(d, f), encoding='utf-8') as fh:
                m = json.load(fh)
            if theme is None or m['theme'] == theme:
                out.append((m['template'], m['theme']))
    return out


# ---------------------------------------------------------------- 장면 준비
def room_spec(template, theme):
    """pixelcore에 넘길 방 정보: 격자, 칸 크기, 씨앗, 게임이 이 방에 놓는 등(전구) 자리를 그림 px로."""
    import atmosphere
    from room import Room
    room = Room.load(template, {'L', 'R'}, False, theme)
    h = room.height
    lamps = []
    for p in room.anim_props + room.decor_props:
        key = p.name.split('_', 1)[1]
        if key not in atmosphere.LIGHT_COLORS:
            continue
        # 소품 그림의 위·아래 끝(세계 좌표는 y가 위로) -> 그림 px(y가 아래로, 절반 크기)
        lamps.append({'name': p.name, 'x': round((p.left + p.w / 2) / SCALE), 'top': round((h - (p.bottom + p.h)) / SCALE),
                      'bottom': round((h - p.bottom) / SCALE)})
    return {'template': template, 'theme': theme, 'cell': CELL, 'rows': room.rows, 'hash': grid_hash(template),
            'seed': room_seed(template), 'size': [room.cols * CELL, room.nrows * CELL], 'lamps': lamps}


def default_work(theme):
    return os.path.join(tempfile.gettempdir(), 'haze_bake', theme)


def setup(work, theme, templates):
    """테마의 pixelcore 프로젝트 하나: 엔진(스킬에서 복사, 처음 한 번), 장면 코드, 방 격자 json들."""
    src = scene_dir(theme)
    if not os.path.exists(os.path.join(src, 'main.js')):
        raise SystemExit(f'장면이 없다: {src}/main.js (tools/pixelcore/README.md의 "테마 더하기")')
    if not os.path.exists(os.path.join(work, 'engine')):
        parent, name = os.path.split(os.path.abspath(work))
        os.makedirs(parent, exist_ok=True)
        subprocess.check_call([_node(), _skill_script('new-project.mjs'), name, '--kind', 'still', '--size', '990x540'], cwd=parent)
    for f in ('main.js', 'DECISIONS.md'):
        if os.path.exists(os.path.join(src, f)):
            shutil.copy(os.path.join(src, f), os.path.join(work, f))
    os.makedirs(os.path.join(work, 'rooms'), exist_ok=True)
    subprocess.check_call([_node(), _skill_script('serve.mjs'), '--port', _port(theme), '--detach'], cwd=work, env=_env(theme),
                          stdout=subprocess.DEVNULL)   # localhost만. 두 번 불러도 된다
    for t in templates:
        with open(os.path.join(work, 'rooms', t + '.json'), 'w', encoding='utf-8') as f:
            json.dump(room_spec(t, theme), f, ensure_ascii=False, indent=1)


def _port(theme):
    """테마마다 정해진 포트 (다른 pixelcore 프로젝트가 8080 등을 쓰고 있어도 겹치지 않게). PX_PORT를 주면 그것."""
    return os.environ.get('PX_PORT') or str(8600 + zlib.crc32(theme.encode('utf-8')) % 300)


def _env(theme='cell'):
    env = dict(os.environ)
    env['PX_PORT'] = _port(theme)
    env.setdefault('PX_GPU', 'vulkan')            # 이 PC(ANGLE D3D11)에서는 합성 셰이더가 링크되지 않았다. Vulkan은 된다 (PC1)
    for c in (r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe'):
        if os.path.exists(c):
            env.setdefault('CHROME', c)
    return env


def shoot(work, room, parts, sub=None, theme='cell'):
    """장면을 부분마다 찍는다: <work>/out/<sub 또는 room>/<part>.png (+ _depth). 서버는 shot.mjs가 알아서 띄운다(localhost)."""
    sub = os.path.join('out', sub or room)
    os.makedirs(os.path.join(work, sub), exist_ok=True)
    for part, views in parts.items():
        cmd = [_node(), _skill_script('shot.mjs'), f'index.html?room={room}&part={part}',
               '--out', os.path.join(sub, part + '.png'), '--view', views, '--t', '0', '--strict']
        for tries in range(3):                    # 브라우저가 가끔 첫 그림 전에 끝난다 (M2에서 23방에 한 번): 다시 찍으면 된다
            done = subprocess.run(cmd, cwd=work, env=_env(theme), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if done.returncode == 0:
                break
            print(f'  다시 찍는다 ({room} {part}): {done.stderr.strip()[-300:]}', flush=True)
        else:
            raise SystemExit(f'찍기 실패: {room} {part}')


# ---------------------------------------------------------------- 찍은 그림 -> 게임 파일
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


def _limit_colors(img, n=256):
    """불투명 px의 색이 n개를 넘으면 n색으로 줄인다. 알파는 그대로."""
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


def _save(img, path):
    """최근접 2배로 저장."""
    from PIL import Image
    img.resize((img.width * SCALE, img.height * SCALE), Image.NEAREST).save(path, optimize=True)


def finish_room(work, template, theme):
    """찍은 방 -> assets/rooms/<템플릿>_<테마>{,_planks,_plug}.png + .json (격자 해시, 씨앗, 등 자리)."""
    import numpy as np
    from PIL import Image
    out = os.path.join(work, 'out', template)
    rooms = os.path.join(ROOT, 'assets', 'rooms')
    os.makedirs(rooms, exist_ok=True)
    name = f'{template}_{theme}'
    final = np.asarray(Image.open(os.path.join(out, 'room.png')).convert('RGB'))
    solid = _opaque(os.path.join(out, 'room_depth.png'))
    plank = _opaque(os.path.join(out, 'plankmask_depth.png')) & solid
    plug_rgb = np.asarray(Image.open(os.path.join(out, 'plug.png')).convert('RGB'))
    plug_solid = _opaque(os.path.join(out, 'plug_depth.png'))
    door = _door_mask(template, solid.shape)
    for suffix, rgb, mask in (('', final, solid & ~plank), ('_planks', final, plank), ('_plug', plug_rgb, plug_solid & door)):
        rgba = np.dstack([rgb, np.where(mask, 255, 0).astype(np.uint8)])
        rgba[~mask, :3] = 0
        _save(_limit_colors(Image.fromarray(rgba, 'RGBA')), os.path.join(rooms, name + suffix + '.png'))
    spec = room_spec(template, theme)
    meta = {'template': template, 'theme': theme, 'grid_hash': grid_hash(template), 'seed': spec['seed'], 'cell': CELL, 'scale': SCALE,
            'far': f'backgrounds/far_{theme}_pc.png', 'mid': f'backgrounds/mid_{theme}_pc.png',
            'made_with': f'pixelcore (github.com/xikhar/pixelcore d6ed15e, MIT) + tools/pixelcore/room_{theme}/main.js, code-drawn',
            'lamps': spec['lamps']}
    with open(os.path.join(rooms, name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return float(solid.mean()), int(plank.sum())


def finish_bg(work, theme):
    """원경(화면 고정 960x540 -> 1920x1080), 중경(시차, 가로로 이어 붙는다 1440x540 -> 2880x1080, 알파는 depth)."""
    import numpy as np
    from PIL import Image
    out = os.path.join(work, 'out', '_bg')
    bg = os.path.join(ROOT, 'assets', 'backgrounds')
    far = np.asarray(Image.open(os.path.join(out, 'far.png')).convert('RGB'))
    _save(_limit_colors(Image.fromarray(np.dstack([far, np.full(far.shape[:2], 255, np.uint8)]), 'RGBA')).convert('RGB'),
          os.path.join(bg, f'far_{theme}_pc.png'))
    mf = np.asarray(Image.open(os.path.join(out, 'mid.png')).convert('RGB'))
    md = _opaque(os.path.join(out, 'mid_depth.png'))
    mid = np.dstack([mf, np.where(md, 255, 0).astype(np.uint8)])
    mid[~md, :3] = 0
    _save(_limit_colors(Image.fromarray(mid, 'RGBA')), os.path.join(bg, f'mid_{theme}_pc.png'))


def bake(theme, templates=None, work=None, bg=True, rooms=True, look=False):
    """테마의 방을 굽는다. templates가 비면 combos(theme)의 템플릿 전부."""
    work = work or default_work(theme)
    if not templates:
        templates = sorted({t for (t, th) in combos(theme)})
    setup(work, theme, templates)
    t0 = time.time()
    if bg:
        shoot(work, templates[0], BG_PARTS, sub='_bg', theme=theme)
        finish_bg(work, theme)
        print(f'bg ok {theme} ({time.time() - t0:.0f}s)', flush=True)
    if rooms:
        for t in templates:
            t1 = time.time()
            shoot(work, t, dict(ROOM_PARTS, **(LOOK_PART if look else {})), theme=theme)
            fill, plank = finish_room(work, t, theme)
            check(theme, [t], quiet=True)
            print(f'room ok {t}_{theme} | 불투명 {fill * 100:.1f}% | 발판 {plank}px | {time.time() - t1:.0f}s', flush=True)
    print(f'bake ok {theme}: {len(templates) if rooms else 0} rooms, {time.time() - t0:.0f}s, work {work}')


def check(theme=None, templates=None, quiet=False):
    """게임 파일이 격자와 맞는지 (tests/test_baked_room.py와 같은 검사). 틀리면 AssertionError."""
    sys.path.insert(0, os.path.join(ROOT, 'tests'))
    import test_baked_room as t
    todo = [(tp, th) for (tp, th) in baked_list(theme) if templates is None or tp in templates]
    for tp, th in todo:
        for fn in (t.check_grid_match, t.check_pixels, t.check_fresh):
            fn(tp, th)
    if not quiet:
        print('check ok', len(todo), 'rooms')


def _cli(argv):
    if not argv:
        raise SystemExit(__doc__)
    cmd, rest = argv[0], list(argv[1:])
    opts = {}
    for key in ('--work', '--runs'):
        if key in rest:
            i = rest.index(key)
            opts[key] = rest[i + 1]
            del rest[i:i + 2]
    flags = {a for a in rest if a.startswith('--')}
    pos = [a for a in rest if not a.startswith('--')]
    if cmd == 'combos':
        theme = pos[0] if pos else None
        have = set(baked_list())
        got = combos(theme, int(opts.get('--runs', 300)))
        for (tp, th), share in got.items():
            print(f'{th:8s} {tp:14s} {share * 100:5.1f}%  {"구움" if (tp, th) in have else "-"}')
        print(len(got), 'combos,', sum(1 for k in got if k in have), 'baked')
    elif cmd == 'bake':
        bake(pos[0], pos[1:], opts.get('--work'), bg='--no-bg' not in flags, rooms='--bg-only' not in flags, look='--look' in flags)
    elif cmd == 'check':
        check(pos[0] if pos else None)
    elif cmd == 'spec':
        print(json.dumps(room_spec(pos[0], pos[1] if len(pos) > 1 else 'cell'), ensure_ascii=False))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    _cli(sys.argv[1:])
