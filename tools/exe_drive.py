"""만든 실행 파일(dist/Haze/Haze.exe)을 임시 저장 폴더로 켜고 키·마우스를 넣어 화면을 찍는다 (T4 2026-12-14).

실행: python tools/exe_drive.py debug    (설정 -> 디버그 모드 -> 원형의 검 쓰기 -> 공격·강화·궁극기 -> F10 N-00)
      python tools/exe_drive.py sweep    (다섯 무기와 네 보스를 한 번씩: 꺼지지 않는지)
      python tools/exe_drive.py drill    (새 저장: 조작 익히기 권유 -> 예 -> 몇 단계 -> F2 건너뛰기, 다시 켜서 권유 없음·타이틀에서 다시)
사진: shots/review/T4_exe_*.png (게임 창 안쪽, 원래 크기).

- 사용자의 설정·저장 파일을 건드리지 않는다: exe를 USERPROFILE(= 파이썬 expanduser('~'))을 임시 폴더로 바꿔 켠다.
  오류 기록(.haze_log.txt)도 그 폴더에 남는다. 끝나면 기록에 '오류'가 있는지 본다.
- 창은 두 번째 모니터(HAZE_DISPLAY=2). 입력은 Windows SendInput(키는 스캔 코드), 사진은 PIL ImageGrab(모든 모니터).
- 게임 창이 앞에 있어야 입력이 들어간다. 찍는 동안 마우스·키보드를 만지지 않는다.
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
EXE = os.path.join(ROOT, 'dist', 'Haze', 'Haze.exe')
OUT = os.path.join(ROOT, 'shots', 'review')
TITLE = '헤이즈 (HAZE)'

user32 = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:            # noqa: BLE001
    user32.SetProcessDPIAware()

VK = {'esc': 0x1B, 'enter': 0x0D, 'space': 0x20, 'tab': 0x09, 'shift': 0xA0, 'up': 0x26, 'down': 0x28, 'left': 0x25,
      'right': 0x27, 'backspace': 0x08, **{f'f{i}': 0x6F + i for i in range(1, 13)}}
EXTENDED = {'up', 'down', 'left', 'right'}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wt.WORD), ('wScan', wt.WORD), ('dwFlags', wt.DWORD), ('time', wt.DWORD),
                ('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong))]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wt.LONG), ('dy', wt.LONG), ('mouseData', wt.DWORD), ('dwFlags', wt.DWORD), ('time', wt.DWORD),
                ('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong))]


class _U(ctypes.Union):
    _fields_ = [('ki', KEYBDINPUT), ('mi', MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [('type', wt.DWORD), ('u', _U)]


def _send(inp):
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def _vk(name):
    if name in VK:
        return VK[name]
    return ord(name.upper())


def key_down(name):
    vk = _vk(name)
    scan = user32.MapVirtualKeyW(vk, 0)
    flags = 0x0008 | (0x0001 if name in EXTENDED else 0)          # KEYEVENTF_SCANCODE
    _send(INPUT(1, _U(ki=KEYBDINPUT(vk, scan, flags, 0, None))))


def key_up(name):
    vk = _vk(name)
    scan = user32.MapVirtualKeyW(vk, 0)
    flags = 0x0008 | 0x0002 | (0x0001 if name in EXTENDED else 0)
    _send(INPUT(1, _U(ki=KEYBDINPUT(vk, scan, flags, 0, None))))


def tap(name, hold=0.06, after=0.12):
    key_down(name)
    time.sleep(hold)
    key_up(name)
    time.sleep(after)


def hold(name, seconds):
    key_down(name)
    time.sleep(seconds)
    key_up(name)
    time.sleep(0.08)


class Game:
    """켜진 exe 하나. 좌표는 게임의 논리 화면(1920x1080, 아래가 0)으로 받는다."""

    def __init__(self, save=None, start_play=False, tag='run', home=None):
        self.home = home or tempfile.mkdtemp(prefix='haze_exe_')
        if save is not None:
            with open(os.path.join(self.home, '.haze_save.json'), 'w', encoding='utf-8') as f:
                json.dump(save, f)
        env = dict(os.environ, USERPROFILE=self.home, HOME=self.home, HAZE_DISPLAY='2')
        env.pop('HAZE_LOG_PATH', None)
        if start_play:
            env['HAZE_START'] = 'play'
        self.proc = subprocess.Popen([EXE], env=env, cwd=os.path.dirname(EXE))
        self.tag = tag
        self.hwnd = None
        for _ in range(120):
            time.sleep(0.25)
            h = user32.FindWindowW(None, TITLE)
            if h:
                self.hwnd = h
                break
        if not self.hwnd:
            raise SystemExit('게임 창을 찾지 못했다')
        time.sleep(3.0)                                  # 미리 읽기
        self.focus()

    def focus(self):
        """창을 앞으로: SetForegroundWindow는 다른 프로그램이 앞에 있으면 거절당해, 메뉴가 없는 왼쪽 위 빈 자리를 한 번 누른다."""
        user32.ShowWindow(self.hwnd, 9)
        user32.SetForegroundWindow(self.hwnd)
        if user32.GetForegroundWindow() != self.hwnd:
            self.click(60, 1000)
        time.sleep(0.3)
        print('창이 앞에 있음' if user32.GetForegroundWindow() == self.hwnd else '경고: 창이 앞에 없다')

    def rect(self):
        r = wt.RECT()
        user32.GetClientRect(self.hwnd, ctypes.byref(r))
        pt = wt.POINT(0, 0)
        user32.ClientToScreen(self.hwnd, ctypes.byref(pt))
        return pt.x, pt.y, r.right, r.bottom

    def to_screen(self, x, y):
        left, top, w, h = self.rect()
        return left + round(x * w / 1920), top + round((1079 - y) * h / 1080)

    def move(self, x, y):
        sx, sy = self.to_screen(x, y)
        user32.SetCursorPos(sx, sy)
        time.sleep(0.05)

    def click(self, x=None, y=None, right=False, hold_s=0.05):
        if x is not None:
            self.move(x, y)
        down, up = (0x0008, 0x0010) if right else (0x0002, 0x0004)
        user32.mouse_event(down, 0, 0, 0, 0)
        time.sleep(hold_s)
        user32.mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.1)

    def shot(self, name):
        from PIL import ImageGrab
        left, top, w, h = self.rect()
        img = ImageGrab.grab(bbox=(left, top, left + w, top + h), all_screens=True)
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, f'T4_exe_{name}.png')
        img.save(path)
        print('사진', os.path.relpath(path, ROOT), img.size)
        return path

    def alive(self):
        return self.proc.poll() is None

    def errors(self):
        path = os.path.join(self.home, '.haze_log.txt')
        if not os.path.exists(path):
            return ''
        return open(path, encoding='utf-8', errors='replace').read()

    def close(self):
        if self.alive():
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        err = self.errors()
        print(f'[{self.tag}] 살아 있었나: {self.proc.returncode is not None}, 오류 기록: {"없음" if not err.strip() else err[-1500:]}')
        return err


def attack_burst(g, n=4, x=1300, y=560):
    g.move(x, y)
    for _ in range(n):
        g.click()
        time.sleep(0.18)


def run_debug():
    """설정 -> 디버그 모드 -> 원형의 검 쓰기 -> 시작 -> 공격·강화 -> F10 -> N-00 -> 궁극기."""
    g = Game(tag='debug')
    try:
        g.shot('01_title')
        tap('o', after=0.6)
        for _ in range(9):                               # 흔들림부터 아홉 줄 아래 = 디버그 모드
            tap('down', after=0.08)
        tap('right', after=0.4)
        tap('down', after=0.3)                           # 원형의 검 쓰기
        g.shot('02_options_debug_rows')
        tap('left', after=0.4)                           # 1번 칸
        g.shot('03_options_relic_slot1')
        tap('esc', after=0.6)
        g.shot('03b_title_back')
        g.click(960, 439)                                # 게임 시작 버튼 -> (새 저장이라) 조작 익히기 권유
        time.sleep(0.8)
        tap('esc', after=0.3)                            # 건너뛰기 -> 은신처
        time.sleep(4.0)
        g.shot('04_hideout_blades')
        attack_burst(g, 3)
        time.sleep(0.1)
        g.shot('05_hideout_blades_attack')
        tap('e', after=0.15)
        attack_burst(g, 1)
        g.shot('06_hideout_enhance')
        tap('f10', after=1.0)
        g.shot('07_f10_origin_descends')
        time.sleep(4.0)
        for _ in range(6):
            tap('enter', after=0.6)                      # 등장씬 넘기기
        time.sleep(1.5)
        g.shot('08_origin_fight')
        for _ in range(10):                              # 때려서 게이지를 채운다 (디버그 모드: 맞아도 죽지 않는다)
            attack_burst(g, 4, 1100, 450)
            tap('e', after=0.1)
        g.shot('09_origin_enhance')
        for _ in range(8):
            attack_burst(g, 4, 1100, 450)
            tap('e', after=0.05)
            attack_burst(g, 1, 1100, 450)
        time.sleep(0.3)
        g.shot('10_origin_ult')
        time.sleep(1.2)
        g.shot('11_origin_after')
        print('살아 있음' if g.alive() else '꺼졌다!')
    finally:
        err = g.close()
    return err


def run_ult():
    """원형의 검 강화 1·2·3단계(궁극기): 디버그 모드로 검을 든 뒤 연습장에서 게이지를 99로 올리고 E 세 번 -> 공격."""
    g = Game(tag='ult')
    try:
        tap('o', after=0.6)
        for _ in range(9):
            tap('down', after=0.08)
        tap('right', after=0.3)
        tap('down', after=0.2)
        tap('left', after=0.3)
        tap('esc', after=0.6)
        g.click(960, 439)
        time.sleep(0.8)
        tap('esc', after=0.3)                            # 조작 익히기 권유: 건너뛰기
        time.sleep(4.0)
        hold('d', 2.75)                                  # 연습장 표지판까지
        tap('f', after=2.5)
        g.shot('12_practice_room')
        tap('f', after=0.6)                              # 연습 메뉴
        for _ in range(3):
            tap('down', after=0.08)                      # 헤이즈 게이지 줄
        for _ in range(8):
            tap('right', after=0.08)
        g.shot('13_practice_gauge')
        tap('esc', after=0.5)
        g.move(1300, 330)
        tap('e', after=0.25)
        g.click()
        time.sleep(0.25)
        g.shot('14_blades_enhance1')
        time.sleep(0.6)
        tap('e', after=0.25)
        g.click()
        time.sleep(0.3)
        g.shot('15_blades_enhance2')
        time.sleep(1.0)
        tap('f', after=0.6)                              # 게이지를 다시 99로
        for _ in range(3):
            tap('down', after=0.08)
        for _ in range(8):
            tap('right', after=0.08)
        tap('esc', after=0.5)
        hold('d', 1.2)                                   # 허수아비 쪽으로
        g.move(1500, 330)
        for _ in range(3):
            tap('e', after=0.12)                         # 세 번 쌓으면 다음 공격이 궁극기
        g.click()
        for i in range(4):
            time.sleep(0.45)
            g.shot(f'16_blades_ult_{i}')
        print('살아 있음' if g.alive() else '꺼졌다!')
    finally:
        err = g.close()
    return err


def run_sweep():
    """다섯 무기와 네 보스: 저장으로 시작 무기를 정해 두 번 켠다 (디버그 모드는 설정에서 켠다)."""
    errs = ''
    for tag, first, second, bosses in (('sweepA', 'pistol', 'gauntlet', ('f6', 'f7')), ('sweepB', 'chain', 'pipe', ('f8',))):
        save = {'start_first': first, 'start_weapon': second, 'hints': ['move', 'gauge', 'fade', 'awake', 'critical', 'enhance', 'weapon'],
                'runs': 1, 'drill': 'done'}
        g = Game(save=save, tag=tag)
        try:
            tap('o', after=0.6)
            for _ in range(9):
                tap('down', after=0.08)
            tap('right', after=0.3)
            tap('esc', after=0.6)
            g.click(960, 439)
            time.sleep(4.0)
            for slot in (1, 0):
                tap(str(slot + 1), after=0.3)
                attack_burst(g, 4)
                g.move(1300, 700)
                hold('r', 0.1) if (first, second)[slot] == 'pistol' else None
                g.shot(f'{tag}_{(first, second)[slot]}')
            for fk in bosses:
                tap(fk, after=2.0)
                tap('f9', after=3.0)
                for _ in range(6):
                    tap('enter', after=0.5)
                time.sleep(1.0)
                attack_burst(g, 6, 1200, 450)
                tap('tab', after=0.3)
                attack_burst(g, 6, 1200, 450)
                g.shot(f'{tag}_{fk}_boss')
            print('살아 있음' if g.alive() else '꺼졌다!')
        finally:
            errs += g.close()
    return errs


def run_drill():
    """새 저장: 게임 시작 -> 권유 창 -> 예 -> 조작 익히기 몇 단계 -> F2 건너뛰기 -> 은신처.
    같은 저장으로 다시 켜서 권유가 다시 나오지 않는지, 타이틀 '조작 익히기'로 다시 들어가지는지 본다."""
    home = tempfile.mkdtemp(prefix='haze_exe_')
    g = Game(tag='drill1', home=home)
    try:
        time.sleep(4.0)                                  # 처음 켤 때 '불러오는 중'이 길다
        g.click(960, 439)
        time.sleep(1.2)
        g.shot('20_drill_ask')
        tap('enter', after=0.3)                          # 예
        time.sleep(5.0)
        g.shot('21_drill_step1')
        hold('d', 0.8)
        hold('a', 0.8)
        time.sleep(1.4)
        g.shot('22_drill_step2')
        hold('space', 0.45)
        time.sleep(0.6)
        tap('space', hold=0.1, after=0.12)
        tap('space', hold=0.1, after=0.12)
        time.sleep(1.8)
        g.shot('23_drill_step3')
        tap('f2', after=0.3)
        time.sleep(3.0)
        g.shot('24_drill_skipped_hideout')
        print('살아 있음' if g.alive() else '꺼졌다!')
    finally:
        err = g.close()
    g = Game(tag='drill2', home=home)                    # 같은 저장으로 다시
    try:
        g.click(960, 439)
        time.sleep(4.0)
        g.shot('25_second_start_no_ask')
        print('살아 있음' if g.alive() else '꺼졌다!')
    finally:
        err += g.close()
    g = Game(tag='drill3', home=home)                    # 타이틀의 '조작 익히기'로 다시
    try:
        g.click(960, 439 - 78)
        time.sleep(5.0)
        g.shot('26_title_drill_again')
        print('살아 있음' if g.alive() else '꺼졌다!')
    finally:
        err += g.close()
    return err


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'debug'
    err = {'debug': run_debug, 'ult': run_ult, 'sweep': run_sweep, 'drill': run_drill}[what]()
    sys.exit(1 if err.strip() else 0)
