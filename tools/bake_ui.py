"""UX1 (2026-12-09): pixelcore로 찍은 UI 그림 -> 게임 부품 ('core' 스킨). 타이틀 배경과 HUD·증강 카드 부품.

pixelcore(github.com/xikhar/pixelcore d6ed15e, MIT)는 브라우저(WebGL2)에서 빛을 계산하는 픽셀 아트 엔진이다(코드로 그린 그림).
엔진은 저장소에 넣지 않고 Claude Code 스킬 폴더(~/.claude/skills/pixelcore)의 것을 쓴다. 저장소에는 장면 코드
(tools/pixelcore/ui_<화면>/main.js)와 계획(DECISIONS.md)만 둔다. 굽는 순서는 tools/bake_room.py(PC1)와 같다.

  python tools/bake_ui.py setup  <작업 폴더> <화면>   pixelcore 프로젝트를 만들고 main.js를 넣는다 (화면: title, kit)
  python tools/bake_ui.py shoot  <작업 폴더> <화면>   빛 상태·부품마다 찍는다 -> <작업 폴더>/out/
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
SIZES = {'title': TITLE_SIZE}


def _node():
    return shutil.which('node') or 'node'


def _skill_script(name):
    # 스킬 폴더가 연결(junction)이면 실제 경로로 불러야 스크립트의 '직접 실행' 판별이 맞는다 (PC1)
    return os.path.join(os.path.realpath(SKILL), 'scripts', name)


def setup(work, screen):
    src = os.path.join(ROOT, 'tools', 'pixelcore', 'ui_' + screen)
    if not os.path.exists(os.path.join(work, 'engine')):
        parent, name = os.path.split(os.path.abspath(work))
        os.makedirs(parent, exist_ok=True)
        subprocess.check_call([_node(), _skill_script('new-project.mjs'), name, '--kind', 'still', '--size', SIZES.get(screen, TITLE_SIZE)],
                              cwd=parent)
    for f in ('main.js', 'DECISIONS.md'):
        if os.path.exists(os.path.join(src, f)):
            shutil.copy(os.path.join(src, f), os.path.join(work, f))
    print('setup ok', work)


def _env():
    env = dict(os.environ)
    env.setdefault('PX_GPU', 'vulkan')            # 이 PC(ANGLE D3D11)에서는 합성 셰이더가 링크되지 않았다. Vulkan은 된다 (PC1)
    c = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    if os.path.exists(c):
        env.setdefault('CHROME', c)
    return env


def shoot(work, screen):
    out = os.path.join(work, 'out')
    os.makedirs(out, exist_ok=True)
    for name, query, views in SHOTS[screen]:
        subprocess.check_call([_node(), _skill_script('shot.mjs'), 'index.html' + query, '--out', os.path.join('out', name + '.png'),
                               '--view', views, '--scale', '1', '--t', '0', '--strict'], cwd=work, env=_env())
    print('shoot ok', out)


def _rgb(path):
    return np.asarray(Image.open(path).convert('RGB'))


def _up2(a):
    return a.repeat(2, 0).repeat(2, 1)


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


def main(argv):
    if not argv or argv[0] not in ('setup', 'shoot', 'finish', 'check'):
        print(__doc__)
        return 1
    cmd = argv[0]
    if cmd == 'check':
        check_title()
        return 0
    work, screen = argv[1], argv[2]
    if cmd == 'setup':
        setup(work, screen)
    elif cmd == 'shoot':
        shoot(work, screen)
    elif cmd == 'finish':
        {'title': finish_title}[screen](work)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
