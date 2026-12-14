"""키 설정 키보드 그림 부품을 굽는다 (U3, 2026-12-14). 코드로 찍는 2px 도트 그림 (도트 1칸 = 화면 2px, 알파 0/255).

결과 (assets/ui/kb_*.png):
- kb_cap.png / kb_cap_down.png / kb_cap_hot.png / kb_cap_off.png : 키 몸통 9칸 그림 (40x40 도트, 모서리 4도트).
  윗줄 밝은 한 줄 + 아래 2도트 어두운 턱(눌리기 전 키의 두께). _down은 턱이 없는 눌린 키, _hot은 밝은 면(놓을 자리·올린 키),
  _off는 더 어두운 면(동작이 없는 키).
- kb_rim.png / kb_rim_thick.png : 키 테두리 9칸 그림 (흰색, 실행 중에 묶음 색을 곱한다). 모서리 한 도트를 깎았다.
- kb_icon_<이름>.png : 7x7 도트 작은 그림 (흰색, 묶음 색을 곱한다). 동작 12개 + 고정(자물쇠)·공격·조준.
- kb_mouse.png, kb_mouse_l.png, kb_mouse_r.png : 마우스 그림과 왼쪽·오른쪽 버튼 겹 (버튼 겹은 흰색, 색을 곱한다).
- kb_pad.png : 게임패드 그림 (읽기 전용 배치표에 쓴다).
판·리벳·경고 줄무늬 없이 가는 선과 어두운 바탕 (H1·M1의 결). 사용: python tools/make_ui_keyboard.py
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'assets', 'ui')

FACE = (14, 20, 26)
FACE_HI = (26, 36, 42)            # 윗줄 밝은 한 줄
LIP = (6, 9, 13)                  # 아래 턱
HOT_FACE, HOT_HI = (24, 38, 44), (44, 64, 70)
OFF_FACE, OFF_HI = (10, 14, 18), (16, 22, 27)
WHITE = (255, 255, 255)
CAP = 40                          # 9칸 그림 한 변 (도트). 가운데가 넓어야 이어 붙이는 횟수가 적다 (1u 키는 한 번)


def save2(a, name):
    im = Image.fromarray(a, 'RGBA')
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(UI, name))
    return name


def _rgba(c):
    return (*c, 255)


def _chamfer(a):
    """네 모서리 한 도트를 깎는다 (둥근 키 귀)."""
    for y, x in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
        a[y, x] = (0, 0, 0, 0)


def cap(face, hi, lip):
    a = np.zeros((CAP, CAP, 4), np.uint8)
    a[:, :] = _rgba(face)
    a[1, 1:-1] = _rgba(hi)
    if lip is not None:
        a[-3:-1, 1:-1] = _rgba(lip)          # 아래 2도트 턱
    _chamfer(a)
    return a


def rim(thick=1):
    a = np.zeros((CAP, CAP, 4), np.uint8)
    w = _rgba(WHITE)
    a[:thick, :], a[-thick:, :], a[:, :thick], a[:, -thick:] = w, w, w, w
    _chamfer(a)
    if thick == 1:                            # 깎은 귀 안쪽 한 도트를 채워 선이 끊기지 않게
        for y, x in ((1, 1), (1, -2), (-2, 1), (-2, -2)):
            a[y, x] = w
    return a


# 7x7 도트 작은 그림 ('#' 칠함)
ICONS = {
    'left': ['...#...', '..##...', '.######', '#######', '.######', '..##...', '...#...'],
    'right': ['...#...', '...##..', '######.', '#######', '######.', '...##..', '...#...'],
    'down': ['..###..', '..###..', '..###..', '#######', '.#####.', '..###..', '...#...'],
    'jump': ['...#...', '..###..', '.#####.', '#######', '..###..', '.......', '#######'],
    'dash': ['#..#...', '##.##..', '.##.##.', '..##.##', '.##.##.', '##.##..', '#..#...'],
    'enhance': ['...#...', '..###..', '.##.##.', '##...##', '.##.##.', '..###..', '...#...'],
    'interact': ['..###..', '.#...#.', '#..#..#', '#.###.#', '#..#..#', '.#...#.', '..###..'],
    'potion': ['..###..', '...#...', '..###..', '.#...#.', '#######', '#######', '.#####.'],
    'reload': ['.#####.', '.#...#.', '.#####.', '.#...#.', '.#####.', '.#...#.', '.#####.'],
    'swap': ['....#..', '#######', '....#..', '.......', '..#....', '#######', '..#....'],
    'weapon1': ['.....##', '....###', '...###.', '#.###..', '.###...', '.##....', '#..#...'],
    'weapon2': ['.....##', '....###', '...###.', '#.###..', '.###...', '.##....', '#..#...'],
    'lock': ['..###..', '.#...#.', '.#...#.', '#######', '###.###', '###.###', '#######'],
    'attack': ['......#', '.....#.', '....#..', '#..#...', '.##....', '.##....', '#..#...'],
    'aim': ['...#...', '.......', '..###..', '#.#.#.#', '..###..', '.......', '...#...'],
    'sub': ['.###...', '#...#..', '....#..', '...#...', '..#....', '.#.....', '#####..'],
    'clear': ['.......', '.#...#.', '..#.#..', '...#...', '..#.#..', '.#...#.', '.......'],
}


def icon(rows):
    a = np.zeros((7, 7, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == '#':
                a[y, x] = _rgba(WHITE)
    return a


# ----- 마우스 (45x68 도트 = 화면 90x136. U3-fix: 72x112는 작았다. 가운데 줄이 도트 하나에 오게 홀수 폭) -----
MW, MH = 45, 68
M_LINE = (120, 150, 156)
M_FACE = (14, 20, 26)
W_TOP, W_BOT = 7, 19              # 휠 위아래 (도트)
M_SPLIT = 25                      # 버튼과 몸통을 가르는 줄 (위에서 도트)


def _mouse_mask():
    """마우스 몸통 모양: 위는 둥글고 아래는 조금 좁아지는 알약."""
    yy, xx = np.mgrid[0:MH, 0:MW]
    cx = (MW - 1) / 2
    r = MW / 2
    top = (yy < r) & (((xx - cx) / r) ** 2 + ((yy - r) / r) ** 2 <= 1.0)
    mid = (yy >= r) & (yy < MH - r * 0.9) & (np.abs(xx - cx) <= r - 0.5)
    by = MH - r * 0.9
    bot = (yy >= by) & (((xx - cx) / (r - 0.5)) ** 2 + ((yy - by) / (r * 0.9)) ** 2 <= 1.0)
    return top | mid | bot


def _edge(mask):
    e = np.zeros_like(mask)
    p = np.pad(mask, 1)
    inner = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    e[mask & ~inner] = True
    return e


def mouse():
    m = _mouse_mask()
    a = np.zeros((MH, MW, 4), np.uint8)
    a[m] = _rgba(M_FACE)
    a[_edge(m)] = _rgba(M_LINE)
    a[M_SPLIT, :][m[M_SPLIT, :]] = _rgba(M_LINE)          # 버튼 아래 줄
    cx = MW // 2
    split = m[:, cx].copy()
    split[M_SPLIT:] = False
    split[W_TOP - 1:W_BOT + 2] = False                      # 휠 둘레는 끊는다
    a[split, cx] = _rgba(M_LINE)                            # 두 버튼 사이 줄
    a[W_TOP:W_BOT + 1, cx - 2:cx + 3] = _rgba(M_LINE)       # 휠: 5도트 폭 알약 (U3-fix: 2도트 폭은 글자 'I' 같았다)
    a[W_TOP, cx - 2] = a[W_TOP, cx + 2] = a[W_BOT, cx - 2] = a[W_BOT, cx + 2] = 0
    a[W_TOP + 1:W_BOT, cx - 1:cx + 2] = _rgba((70, 92, 100))
    for ry in range(W_TOP + 2, W_BOT - 1, 3):               # 휠 홈
        a[ry, cx - 1:cx + 2] = _rgba((36, 50, 56))
    # 버튼 겹 (흰색, 선 안쪽만)
    inner = m & ~_edge(m)
    sides = []
    for side in ('l', 'r'):
        b = np.zeros((MH, MW, 4), np.uint8)
        yy, xx = np.mgrid[0:MH, 0:MW]
        area = inner & (yy < M_SPLIT) & ((xx < cx - 1) if side == 'l' else (xx > cx))
        area &= ~((yy >= W_TOP - 1) & (yy <= W_BOT + 1) & (np.abs(xx - cx) <= 3))   # 휠 둘레는 비운다
        b[area] = _rgba(WHITE)
        sides.append((side, b))
    return a, sides


# ----- 게임패드 (100x60 도트 = 화면 200x120) -----
PW, PH = 100, 60
PAD_SPOTS = {   # 버튼 가운데 (도트, 위가 0) : 글자 칸을 그릴 때 keys_mode가 화면 좌표로 바꾼다
    'lb': (22, 3), 'rb': (77, 3), 'dpad': (24, 26), 'abxy': (75, 26), 'ls': (36, 36), 'rs': (63, 36),
    'a': (75, 33), 'b': (82, 26), 'x': (68, 26), 'y': (75, 19),
}


def pad():
    yy, xx = np.mgrid[0:PH, 0:PW]
    body = (yy >= 8) & (yy < 46) & (xx >= 10) & (xx < 90)
    for gx in (22, 77):                                     # 두 손잡이
        body |= ((xx - gx) / 15.0) ** 2 + ((yy - 42) / 17.0) ** 2 <= 1.0
    for gx in (14, 85):                                     # 몸통 양 끝 둥글게
        body |= ((xx - gx) / 10.0) ** 2 + ((yy - 22) / 14.0) ** 2 <= 1.0
    body &= yy >= 8
    a = np.zeros((PH, PW, 4), np.uint8)
    a[body] = _rgba(M_FACE)
    a[_edge(body)] = _rgba(M_LINE)
    for gx in (22, 77):                                     # 어깨 버튼
        a[3:7, gx - 9:gx + 9] = _rgba(M_LINE)
        a[4:6, gx - 8:gx + 8] = _rgba((30, 42, 48))
    dx, dy = PAD_SPOTS['dpad']                              # 십자
    a[dy - 6:dy + 7, dx - 2:dx + 3] = _rgba(M_LINE)
    a[dy - 2:dy + 3, dx - 6:dx + 7] = _rgba(M_LINE)
    a[dy - 5:dy + 6, dx - 1:dx + 2] = _rgba((30, 42, 48))
    a[dy - 1:dy + 2, dx - 5:dx + 6] = _rgba((30, 42, 48))
    for k in ('a', 'b', 'x', 'y'):                          # 네 버튼 (둥근 고리)
        bx, by = PAD_SPOTS[k]
        ring = (np.abs(np.hypot(xx - bx, yy - by) - 3.0) <= 0.6)
        a[ring] = _rgba(M_LINE)
    for k in ('ls', 'rs'):                                  # 두 스틱
        sx, sy = PAD_SPOTS[k]
        d = np.hypot(xx - sx, yy - sy)
        a[d <= 5.5] = _rgba((30, 42, 48))
        a[np.abs(d - 5.5) <= 0.6] = _rgba(M_LINE)
        a[d <= 2.2] = _rgba(M_LINE)
    for gx in (44, 55):                                     # 가운데 작은 버튼 둘
        a[18:20, gx - 1:gx + 2] = _rgba(M_LINE)
    return a


def main():
    os.makedirs(UI, exist_ok=True)
    made = [save2(cap(FACE, FACE_HI, LIP), 'kb_cap.png'),
            save2(cap(FACE, FACE_HI, None), 'kb_cap_down.png'),
            save2(cap(HOT_FACE, HOT_HI, LIP), 'kb_cap_hot.png'),
            save2(cap(OFF_FACE, OFF_HI, LIP), 'kb_cap_off.png'),
            save2(rim(1), 'kb_rim.png'),
            save2(rim(2), 'kb_rim_thick.png')]
    for name, rows in ICONS.items():
        made.append(save2(icon(rows), f'kb_icon_{name}.png'))
    body, sides = mouse()
    made.append(save2(body, 'kb_mouse.png'))
    for side, b in sides:
        made.append(save2(b, f'kb_mouse_{side}.png'))
    made.append(save2(pad(), 'kb_pad.png'))
    print(f'{len(made)}장: ' + ' '.join(made))


if __name__ == '__main__':
    main()
