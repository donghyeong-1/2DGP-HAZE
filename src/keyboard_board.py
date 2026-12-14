"""키 설정 화면의 키보드 그림 판 (U3, 2026-12-14): 키 자리, 화면 좌표 -> 키, 끌어다 놓기 규칙. 그리기와 떼어 놓았다.

- 키 자리는 실제 키보드(ANSI 104키에서 숫자판을 뺀 것)의 줄 어긋남과 키 폭을 따른다. 1칸(1u) = PITCH px.
  기능키 줄, 숫자 줄, 문자 세 줄, 맨 아랫줄(Ctrl·Win·Alt·Space), 오른쪽에 Ins·Home 묶음과 방향키.
- 놓기 규칙은 keybinds.bind·clear 그대로다(맞바꿈, 기본 칸은 비울 수 없음). 여기서는 무엇을 부를지 고르고
  결과를 (종류, 글) 로 알려 준다. 고정 키(FIXED)와 운영체제 키(OS_KEYS)는 놓을 수 없다.
- 표식(marker): 키에 걸린 동작 하나 = (동작, 칸). 칸 0 기본, 1 보조. 동작 목록에서 집은 표식은 칸이 None (보조 키를 만든다).
"""
import sdl2

import keybinds

PITCH = 80                     # 1u (px). 1/4u = 20px이라 모든 키 자리가 2px 격자에 맞는다
GAP = 6                        # 키 사이 틈
F_GAP = 20                     # 기능키 줄과 숫자 줄 사이 (실제 키보드처럼 조금 띄운다)
NAV_GAP = 0.25                 # 본 판과 방향키 묶음 사이 (u)
X0, TOP = 64, 900              # 판 왼쪽 끝, 기능키 줄 위 끝 (화면 px, 아래가 0)
CAP = PITCH - GAP              # 1u 키의 그려지는 폭·높이 (74)

K = sdl2
# 줄마다 (키 코드, 글자, 폭 u). None 코드는 빈 틈. 실제 키보드 배치
ROWS = (
    ((K.SDLK_ESCAPE, 'Esc', 1), (None, '', 1), (K.SDLK_F1, 'F1', 1), (K.SDLK_F2, 'F2', 1), (K.SDLK_F3, 'F3', 1),
     (K.SDLK_F4, 'F4', 1), (None, '', 0.5), (K.SDLK_F5, 'F5', 1), (K.SDLK_F6, 'F6', 1), (K.SDLK_F7, 'F7', 1),
     (K.SDLK_F8, 'F8', 1), (None, '', 0.5), (K.SDLK_F9, 'F9', 1), (K.SDLK_F10, 'F10', 1), (K.SDLK_F11, 'F11', 1),
     (K.SDLK_F12, 'F12', 1)),
    ((K.SDLK_BACKQUOTE, '`', 1), (K.SDLK_1, '1', 1), (K.SDLK_2, '2', 1), (K.SDLK_3, '3', 1), (K.SDLK_4, '4', 1),
     (K.SDLK_5, '5', 1), (K.SDLK_6, '6', 1), (K.SDLK_7, '7', 1), (K.SDLK_8, '8', 1), (K.SDLK_9, '9', 1),
     (K.SDLK_0, '0', 1), (K.SDLK_MINUS, '-', 1), (K.SDLK_EQUALS, '=', 1), (K.SDLK_BACKSPACE, 'Backspace', 2)),
    ((K.SDLK_TAB, 'Tab', 1.5), (K.SDLK_q, 'Q', 1), (K.SDLK_w, 'W', 1), (K.SDLK_e, 'E', 1), (K.SDLK_r, 'R', 1),
     (K.SDLK_t, 'T', 1), (K.SDLK_y, 'Y', 1), (K.SDLK_u, 'U', 1), (K.SDLK_i, 'I', 1), (K.SDLK_o, 'O', 1),
     (K.SDLK_p, 'P', 1), (K.SDLK_LEFTBRACKET, '[', 1), (K.SDLK_RIGHTBRACKET, ']', 1), (K.SDLK_BACKSLASH, '\\', 1.5)),
    ((K.SDLK_CAPSLOCK, 'Caps', 1.75), (K.SDLK_a, 'A', 1), (K.SDLK_s, 'S', 1), (K.SDLK_d, 'D', 1), (K.SDLK_f, 'F', 1),
     (K.SDLK_g, 'G', 1), (K.SDLK_h, 'H', 1), (K.SDLK_j, 'J', 1), (K.SDLK_k, 'K', 1), (K.SDLK_l, 'L', 1),
     (K.SDLK_SEMICOLON, ';', 1), (K.SDLK_QUOTE, "'", 1), (K.SDLK_RETURN, 'Enter', 2.25)),
    ((K.SDLK_LSHIFT, 'Shift', 2.25), (K.SDLK_z, 'Z', 1), (K.SDLK_x, 'X', 1), (K.SDLK_c, 'C', 1), (K.SDLK_v, 'V', 1),
     (K.SDLK_b, 'B', 1), (K.SDLK_n, 'N', 1), (K.SDLK_m, 'M', 1), (K.SDLK_COMMA, ',', 1), (K.SDLK_PERIOD, '.', 1),
     (K.SDLK_SLASH, '/', 1), (K.SDLK_RSHIFT, 'Shift', 2.75)),
    ((K.SDLK_LCTRL, 'Ctrl', 1.25), (K.SDLK_LGUI, 'Win', 1.25), (K.SDLK_LALT, 'Alt', 1.25), (K.SDLK_SPACE, 'Space', 6.25),
     (K.SDLK_RALT, 'Alt', 1.25), (K.SDLK_RGUI, 'Win', 1.25), (K.SDLK_APPLICATION, 'Menu', 1.25),
     (K.SDLK_RCTRL, 'Ctrl', 1.25)),
)
# 방향키 묶음 (본 판 오른쪽): (키, 글자, 줄, 열 u)
NAV = ((K.SDLK_INSERT, 'Ins', 1, 0), (K.SDLK_HOME, 'Home', 1, 1), (K.SDLK_PAGEUP, 'PgUp', 1, 2),
       (K.SDLK_DELETE, 'Del', 2, 0), (K.SDLK_END, 'End', 2, 1), (K.SDLK_PAGEDOWN, 'PgDn', 2, 2),
       (K.SDLK_UP, '↑', 4, 1), (K.SDLK_LEFT, '←', 5, 0), (K.SDLK_DOWN, '↓', 5, 1), (K.SDLK_RIGHT, '→', 5, 2))

# 게임이 코드에서 직접 쓰는 키 (끌어 놓을 수 없다). keybinds.RESERVED(Esc·F1~F5)에 디버그 모드 바로가기 F6~F10을 더했다:
# play_mode.TEST_KEYS가 플레이어보다 먼저 받으므로, 디버그 모드에서 이 키에 동작을 걸면 동작이 먹지 않는다.
# 디버그 모드가 꺼져 있으면 게임은 F6~F10을 쓰지 않지만, 켰을 때 겹치지 않게 늘 비워 둔다 (설명에 '디버그 모드에서만').
FIXED = {
    K.SDLK_ESCAPE: ('일시정지', '게임 중에는 일시정지, 메뉴에서는 돌아가기입니다'),
    K.SDLK_F1: ('개발용', '개발자 표시를 켜고 끕니다'),
    K.SDLK_F2: ('넘기기', '조작 익히기를 건너뜁니다 (그 밖에는 쓰지 않습니다)'),
    K.SDLK_F3: ('개발용', '개발자 표시가 켜져 있으면 게이지 +10%'),
    K.SDLK_F4: ('개발용', '개발자 표시가 켜져 있으면 게이지 -10%'),
    K.SDLK_F5: ('개발용', '개발자 표시가 켜져 있으면 지금 방을 다시 시작합니다'),
    K.SDLK_F6: ('디버그', '디버그 모드에서만: 1구역으로 바로 갑니다'),
    K.SDLK_F7: ('디버그', '디버그 모드에서만: 2구역으로 바로 갑니다'),
    K.SDLK_F8: ('디버그', '디버그 모드에서만: 3구역으로 바로 갑니다'),
    K.SDLK_F9: ('디버그', '디버그 모드에서만: 지금 구역의 보스 방으로 바로 갑니다'),
    K.SDLK_F10: ('디버그', '디버그 모드에서만: 최종 보스 N-00 방으로 바로 갑니다'),   # T4 (12/15 합칠 때 지휘 쪽이 넣음)
}
OS_KEYS = {K.SDLK_LGUI: '윈도 키는 시작 메뉴가 열려 지정할 수 없습니다',
           K.SDLK_RGUI: '윈도 키는 시작 메뉴가 열려 지정할 수 없습니다',
           K.SDLK_APPLICATION: '메뉴 키는 운영체제가 쓰므로 지정할 수 없습니다'}
# 게임 동작에는 쓰이지 않지만 메뉴 화면에서 뜻이 있는 키 (설명 칸에만 보인다. 동작을 걸어도 된다)
MENU_NOTES = {
    K.SDLK_RETURN: '메뉴에서 확인', K.SDLK_SPACE: '메뉴에서 확인',
    K.SDLK_w: '메뉴에서 위로', K.SDLK_s: '메뉴에서 아래로', K.SDLK_a: '메뉴에서 왼쪽', K.SDLK_d: '메뉴에서 오른쪽',
    K.SDLK_UP: '메뉴에서 위로', K.SDLK_DOWN: '메뉴에서 아래로', K.SDLK_LEFT: '메뉴에서 왼쪽', K.SDLK_RIGHT: '메뉴에서 오른쪽',
    K.SDLK_o: '타이틀·일시정지에서 설정', K.SDLK_c: '타이틀에서 제작진',
    K.SDLK_h: '일시정지에서 은신처로', K.SDLK_q: '일시정지에서 타이틀로', K.SDLK_k: '일시정지에서 조작 보기',
    K.SDLK_BACKSPACE: '키 설정에서 보조 키 비우기', K.SDLK_DELETE: '키 설정에서 보조 키 비우기',
}

# 동작 묶음 (색이 다르다) 과 키 위에 얹는 짧은 이름 (1u 키 폭에 세 글자까지)
GROUPS = ('move', 'combat', 'weapon', 'etc')
GROUP_NAMES = {'move': '이동', 'combat': '전투', 'weapon': '무기', 'etc': '그 밖', 'fixed': '고정'}
GROUP_OF = {'left': 'move', 'right': 'move', 'down': 'move', 'jump': 'move', 'dash': 'move',
            'enhance': 'combat', 'potion': 'combat',
            'reload': 'weapon', 'swap': 'weapon', 'weapon1': 'weapon', 'weapon2': 'weapon',
            'interact': 'etc'}
SHORT = {'left': '왼쪽', 'right': '오른쪽', 'down': '아래', 'jump': '점프', 'dash': '대시', 'enhance': '강화',
         'interact': '사용', 'potion': '물약', 'reload': '장전', 'swap': '교체', 'weapon1': '무기1', 'weapon2': '무기2'}
# 한 줄 설명 (tutorial.HINTS·pause_mode.controls와 같은 말)
DESC = {
    'left': '왼쪽으로 이동합니다',
    'right': '오른쪽으로 이동합니다',
    'down': '누른 채 점프하면 얇은 발판 아래로 내려갑니다',
    'jump': '점프합니다. 공중에서 한 번 더 뛰고, 짧게 누르면 낮게 뜁니다',
    'dash': '조준한 쪽으로 대시합니다. 대시 중에는 무적, 아래로 겨누면 발판 통과',
    'enhance': '게이지 25%를 써서 다음 공격을 강화합니다. 세 번 쌓으면 궁극기',
    'interact': '말 걸기·줍기·구매',
    'potion': '물약을 마셔 체력을 회복합니다',
    'reload': '쌍권총을 장전합니다',
    'swap': '두 무기를 교체합니다. 교체하는 순간 교체기가 나갑니다',
    'weapon1': '첫째 칸 무기를 듭니다 (교체기가 나갑니다)',
    'weapon2': '둘째 칸 무기를 듭니다 (교체기가 나갑니다)',
}
# 마우스 (바꿀 수 없다): (자리, 이름, 묶음, 설명)
MOUSE = (('left', '공격', 'combat', '조준한 쪽으로 공격합니다. 누르고 있으면 차징, 공중·대시 중에는 특수 공격'),
         ('right', '대시', 'move', '조준한 쪽으로 대시합니다 (키보드 대시 키와 같습니다)'),
         ('move', '조준', 'etc', '마우스를 움직여 조준합니다'))


class Key:
    __slots__ = ('code', 'label', 'x', 'y', 'w', 'h')

    def __init__(self, code, label, x, y, w, h):
        self.code, self.label, self.x, self.y, self.w, self.h = code, label, x, y, w, h

    def contains(self, mx, my):
        return self.x <= mx < self.x + self.w and self.y <= my < self.y + self.h

    @property
    def center(self):
        return self.x + self.w // 2, self.y + self.h // 2


def row_top(r):
    """r줄의 위 끝 y (0 기능키 줄)."""
    return TOP - r * PITCH - (F_GAP if r > 0 else 0)


def _build():
    keys = []
    for r, row in enumerate(ROWS):
        u = 0.0
        for code, label, w in row:
            if code is not None:
                keys.append(Key(code, label, X0 + int(u * PITCH), row_top(r) - PITCH + GAP, int(w * PITCH) - GAP, CAP))
            u += w
    nav_x = X0 + int((15 + NAV_GAP) * PITCH)
    for code, label, r, c in NAV:
        keys.append(Key(code, label, nav_x + c * PITCH, row_top(r) - PITCH + GAP, CAP, CAP))
    return tuple(keys)


KEYS = _build()
BY_CODE = {k.code: k for k in KEYS}
RIGHT = max(k.x + k.w for k in KEYS)            # 판 오른쪽 끝
BOTTOM = min(k.y for k in KEYS)                 # 판 아래 끝


def key_at(mx, my):
    """화면 좌표 (아래가 0) -> 그 자리의 키 코드. 틈·판 밖이면 None."""
    for k in KEYS:
        if k.contains(mx, my):
            return k.code
    return None


def blocked(code):
    """놓을 수 없는 키면 그 까닭 (짧은 글), 놓을 수 있으면 None."""
    if code in FIXED or code in keybinds.RESERVED:
        name, _d = FIXED.get(code, ('고정', ''))
        return f'{keybinds.key_name(code)} 키는 {name} 고정 키라 지정할 수 없습니다'
    if code in OS_KEYS:
        return OS_KEYS[code]
    return None


def marker_at(code):
    """키에 걸린 표식 (동작, 칸). 없으면 None."""
    if code is None:
        return None
    for a in keybinds.IDS:
        ks = keybinds.keys(a)
        for slot in (0, 1):
            if ks[slot] == code:
                return a, slot
    return None


def markers():
    """지금 걸린 모든 표식 [(동작, 칸, 키)]."""
    out = []
    for a in keybinds.IDS:
        for slot, k in enumerate(keybinds.keys(a)):
            if k is not None:
                out.append((a, slot, k))
    return out


def _target_slot(action, slot):
    """동작 목록에서 집은 표식(칸 None)은 보조 칸에 넣는다."""
    return 1 if slot is None else slot


def plan(action, slot, target):
    """놓기 전에 미리 보기: (종류, 글). 종류: cancel / same / deny / move / swap / clear / add.
    target: 키 코드, None(판 밖: 취소), 'clear'(비우기 칸)."""
    name = keybinds.NAMES[action]
    short = SHORT[action]
    if target is None:
        return 'cancel', '놓으면 취소합니다'
    if target == 'clear':
        if slot == 0:
            return 'deny', '기본 키는 비울 수 없습니다'
        if keybinds.keys(action)[1] is None:
            return 'deny', f'{name}: 비울 보조 키가 없습니다'
        return 'clear', f'{short}: 보조 키 {keybinds.key_name(keybinds.keys(action)[1])} 비우기'
    why = blocked(target)
    if why:
        return 'deny', why
    s = _target_slot(action, slot)
    if target in keybinds.keys(action):
        return 'same', f'{short}: 그대로 {keybinds.key_name(target)}'
    other = marker_at(target)
    old = keybinds.keys(action)[s]
    kn = keybinds.key_name(target)
    if other is not None:
        b = other[0]
        if old is None and other[1] == 0 and keybinds.keys(b)[1] is None:
            return 'deny', f'{keybinds.NAMES[b]}에 남는 키가 없어 변경할 수 없습니다'
        if old is None:
            return 'swap', f'{short} ↔ {SHORT[b]}: {kn} {short} · {SHORT[b]} 보조 키 없음'
        return 'swap', f'{short} ↔ {SHORT[b]}: {kn} {short} · {keybinds.key_name(old)} {SHORT[b]}'
    if slot is None and old is None:
        return 'add', f'{short}: 보조 키 {kn} 추가'
    return 'move', f'{short}: {keybinds.key_name(old)} → {kn}'


def drop(action, slot, target):
    """표식을 target에 놓는다. (종류, 글, 바뀐 키들). 바뀐 키들은 눌렸다 올라오는 움직임·밝아짐을 줄 키 코드.
    규칙은 keybinds.bind·clear 그대로 (bind가 거절하면 deny)."""
    kind, text = plan(action, slot, target)
    if kind in ('cancel', 'same', 'deny'):
        return kind, text, ()
    if kind == 'clear':
        old = keybinds.keys(action)[1]
        keybinds.clear(action, 1)
        return kind, f'{keybinds.NAMES[action]}: 보조 키를 비웠습니다', (old,)
    s = _target_slot(action, slot)
    old = keybinds.keys(action)[s]
    other = marker_at(target)
    if not keybinds.bind(action, s, target):
        b = other[0] if other else action
        return 'deny', f'{keybinds.NAMES[b]}에 남는 키가 없어 변경할 수 없습니다', ()
    kn = keybinds.key_name(target)
    if kind == 'swap':
        b = other[0]
        moved = (target, old) if old is not None else (target,)
        return kind, f'{kn}: {keybinds.NAMES[action]} · {keybinds.key_name(old)}: {keybinds.NAMES[b]}' if old is not None \
            else f'{kn}: {keybinds.NAMES[action]} · {keybinds.NAMES[b]}: {keybinds.label(b)}', moved
    if kind == 'add':
        return kind, f'{kn}: {keybinds.NAMES[action]} (보조)', (target,)
    return kind, f'{kn}: {keybinds.NAMES[action]}', (target,)


def neighbor(rects, current, dx, dy):
    """키보드로 옮기기: rects {이름: (x, y, w, h)} 중 current에서 (dx, dy) 쪽으로 가장 가까운 것. 없으면 current.
    가는 쪽 거리 + 옆으로 벗어난 거리 x2로 고른다 (줄이 어긋난 키보드에서도 위아래가 자연스럽게)."""
    cx, cy = _mid(rects[current])
    best, score = current, None
    for name, r in rects.items():
        if name == current:
            continue
        x, y = _mid(r)
        ahead = (x - cx) * dx + (y - cy) * dy
        if ahead <= 0:
            continue
        side = abs((x - cx) * dy) + abs((y - cy) * dx)
        s = ahead + 2 * side
        if score is None or s < score:
            best, score = name, s
    return best


def _mid(r):
    x, y, w, h = r
    return x + w / 2, y + h / 2
