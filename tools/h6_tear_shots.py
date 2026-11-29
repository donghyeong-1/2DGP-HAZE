"""H6 쌍권총 기탄포(총구 블러 + 빛줄기 위아래로 공간이 찢어짐) 확인 촬영 (2026-11-29): 실제 창(모니터 2)에서 play_mode.draw()를 그대로 찍는다.
설정·저장 파일은 임시 폴더로 돌린다(사용자 것을 건드리지 않는다). 장면·카메라는 tools/x3_pistol_shots.py, 순서는 tools/h5_lance_shots.py와 같다.
postfx(굴절·찢기)는 실제 시간으로 돌기 때문에, 촬영 중에는 postfx의 시계를 게임 프레임마다 1/60초씩 가게 바꾼다(전·후 모두).
그래서 장 사이는 실제 0.033초(2프레임)이고, 발사 뒤 느려짐(x0.4) 동안 게임 시각은 0.013초씩 간다.

  python tools/h6_tear_shots.py capture after <임시 폴더>                  # 이 저장소
  python tools/h6_tear_shots.py capture before <임시 폴더> --root <전 worktree>   # 바꾸기 전 커밋(H5)을 임시 worktree로
  python tools/h6_tear_shots.py pair <임시 폴더> shots/review
    -> H6_pistol_ult_tear.png       수평 조준: 기탄포 발사 전 3장 + 뒤 13장, 0.033초 간격, 왼쪽 전 / 오른쪽 후
    -> H6_pistol_ult_tear_diag.png  대각(위로 약 35도) 조준: 같은 순서
    -> H6_pistol_ult_tear_zoom.png  후: 발사 뒤 0.033·0.067·0.133초를 원래 크기로 (수평·대각)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEFORE, AFTER = 3, 13          # 기탄포 발사 전 장 수, 발사 뒤 장 수
GAP = 2                        # 장 사이 프레임 (60fps 기준 0.033초)
CASES = {'flat': (1500, 0), 'diag': (700, 490)}     # 총구 기준 조준점 (x, 위로 y)


def capture(tag, out, root):
    sys.path.insert(0, os.path.join(root, 'src'))
    sys.path.insert(0, os.path.join(root, 'tools'))
    os.chdir(root)
    import x3_pistol_shots as xs
    os.makedirs(out, exist_ok=True)
    cam = xs.Cam()
    import camera
    import game_world
    import postfx

    class Clock:                                                # postfx의 시계: 게임 한 프레임 = 실제 1/60초
        now = 1000.0

        @staticmethod
        def monotonic():
            return Clock.now
    postfx.time = Clock
    real_step = xs.step

    def step(n, p, aim=None, each=None):
        for _ in range(n):
            Clock.now += 1 / 60
            real_step(1, p, aim=aim, each=each)
    xs.step = step
    meta = {}
    for case, (ax, ay) in CASES.items():
        p, foes = xs.scene('pistol', 90, [('slum', 330, 9000), ('hound', 620, 9000), ('guard', 900, 9000)], stages=3)

        def aim():
            mx, my = p.pistol_muzzle()
            return (mx + ax, my + ay)
        xs.step(2, p, aim=aim)
        p.request_attack()
        u = [o for o in game_world.world[game_world.LAYER_EFFECT] if getattr(o, 'is_ultimate', False)][0]
        ring = []
        for _ in range(400):                                    # 발사 직전까지: 마지막 BEFORE장을 들고 있는다
            if getattr(u, 'lance_at', None) is not None:
                break
            ring.append((round(u.time, 3), cam.grab()))
            ring = ring[-BEFORE:]
            xs.step(GAP, p, aim=aim)
        shots = ring[:]
        for _ in range(AFTER):
            shots.append((round(u.time, 3), cam.grab()))
            xs.step(GAP, p, aim=aim)
        fire = round(u.lance_at, 3)
        names = []
        for i, (tt, img) in enumerate(shots):
            name = f'{tag}_{case}_{i:02d}.png'
            img.save(os.path.join(out, name))
            names.append((name, tt))
        sx, sy = camera.to_screen(p.x, p.y)
        meta[case] = dict(frames=names, fire=fire, foot=[sx, sy])
        print(tag, case, '발사', fire, len(names), '장')
    json.dump(meta, open(os.path.join(out, f'{tag}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    from pico2d import close_canvas
    close_canvas()


def pair(src, dest):
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from PIL import Image
    import x3_pistol_shots as xs
    a = json.load(open(os.path.join(src, 'before.json'), encoding='utf-8'))
    b = json.load(open(os.path.join(src, 'after.json'), encoding='utf-8'))
    H = 1080
    for case, fname, box in (('flat', 'H6_pistol_ult_tear.png', (560, 1000)), ('diag', 'H6_pistol_ult_tear_diag.png', (0, 1000))):
        rows = []
        for (na, ta), (nb, tb) in zip(a[case]['frames'], b[case]['frames']):
            ia = Image.open(os.path.join(src, na)).convert('RGB')
            ib = Image.open(os.path.join(src, nb)).convert('RGB')
            foot = H - b[case]['foot'][1]
            top, bot = max(0, foot - box[0] if box[0] else 0), min(H, foot + 140)
            if case == 'diag':
                top = 0
            ca, cb = ia.crop((0, top, 1920, bot)), ib.crop((0, top, 1920, bot))
            w, h = ca.width // 2, ca.height // 2
            row = Image.new('RGB', (w * 2 + 8, h), (255, 255, 255))
            row.paste(ca.resize((w, h), Image.NEAREST), (0, 0))
            row.paste(cb.resize((w, h), Image.NEAREST), (w + 8, 0))
            da, db = ta - a[case]['fire'], tb - b[case]['fire']
            xs.label(row, f'발사 {da:+.3f}s (전)  |  발사 {db:+.3f}s (후)')
            rows.append(row)
        xs.sheet(rows, 1, os.path.join(dest, fname))
    zoom = []
    for case in ('flat', 'diag'):
        frames = b[case]['frames']
        for i in (BEFORE + 1, BEFORE + 2, BEFORE + 4):
            name, tt = frames[i]
            img = Image.open(os.path.join(src, name)).convert('RGB')
            foot = H - b[case]['foot'][1]
            bottom = min(H, foot + 120)
            box = (0, max(0, bottom - 540), 1920, bottom)                 # 발밑에서 위로 540 (주인공과 빔 시작이 보이게)
            zoom.append(xs.label(img.crop(box), f'후 {case} 발사 {tt - b[case]["fire"]:+.3f}s (원래 크기)'))
    xs.sheet(zoom, 1, os.path.join(dest, 'H6_pistol_ult_tear_zoom.png'))


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == 'capture':
        root = args[args.index('--root') + 1] if '--root' in args else ROOT
        capture(args[1], os.path.abspath(args[2]), os.path.abspath(root))
    elif args[0] == 'pair':
        pair(os.path.abspath(args[1]), os.path.abspath(args[2]))
