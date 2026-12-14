"""조작 익히기(src/drill.py)를 처음부터 끝까지 지나가는 봇 (T4 2026-12-14). 창 없이도 창으로도 돈다.

키는 진짜 키 이벤트(키 설정을 따른 키 코드)를 player.handle_event에 넣고, 마우스는 겨눌 월드 좌표를 정해 누른다.
tests/test_t4_drill.py와 tools/t4_shots.py가 쓴다. 실행(창 없이 확인): python tools/drill_bot.py
"""
import os
import sys
import tempfile
from types import SimpleNamespace

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
if os.path.join(ROOT, 'src') not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, 'src'))

DT = 1 / 60


class Bot:
    def __init__(self, pm, on_frame=None, max_frames=60 * 240):
        self.pm = pm
        self.on_frame = on_frame          # 프레임마다 부른다 (창 그리기·사진)
        self.frames = 0
        self.max_frames = max_frames
        self.aim = None                   # 겨눌 월드 좌표 (None이면 보는 쪽 앞)

    @property
    def p(self):
        return self.pm.player

    def drill(self):
        import drill
        return drill.current

    def frame(self, n=1):
        import game_framework
        for _ in range(n):
            game_framework.frame_time = DT
            p = self.p
            p.mouse_screen = None
            if self.aim is not None:
                p.mouse_x, p.mouse_y = self.aim
            else:
                p.mouse_x, p.mouse_y = p.x + 300 * p.face_dir, p.y + 60
            self.pm.update()
            self.frames += 1
            if self.on_frame is not None:
                self.on_frame(self)
            if self.frames > self.max_frames:
                raise RuntimeError('조작 익히기가 끝나지 않는다')
            if game_framework.stack and game_framework.stack[-1] is not self.pm:
                return

    def key(self, action, down=True):
        import keybinds
        from pico2d import SDL_KEYDOWN, SDL_KEYUP
        code = keybinds.keys(action)[0]
        self.p.handle_event(SimpleNamespace(type=SDL_KEYDOWN if down else SDL_KEYUP, key=code))

    def tap(self, action, frames=4, after=6):
        self.key(action, True)
        self.frame(frames)
        self.key(action, False)
        self.frame(after)

    def click(self, hold=4, after=10):
        p = self.p
        p.attack_held = True
        p.request_attack()
        self.frame(hold)
        p.attack_held = False
        self.frame(after)

    def walk_to(self, x, limit=240):
        for _ in range(limit):
            dx = x - self.p.x
            if abs(dx) < 30:
                break
            self.key('right', dx > 0)
            self.key('left', dx < 0)
            self.frame()
        self.key('right', False)
        self.key('left', False)
        self.frame(4)

    def land(self, limit=120):
        for _ in range(limit):
            if self.p.on_ground:
                break
            self.frame()
        self.frame(2)

    def wait_step(self, sid, limit=200):
        """그 단계가 끝날 때까지(다음 단계가 될 때까지) 프레임을 넘긴다. 끝났으면 True."""
        for _ in range(limit):
            d = self.drill()
            if d is None or d.step_id() != sid:
                return True
            self.frame()
        return False

    def dummy_x(self):
        import practice
        ds = sorted(practice.dummies(), key=lambda d: d.x)
        return ds[0].x if ds else 1260

    # ----- 단계별 -----
    def do_move(self):
        self.tap('right', frames=30)
        self.tap('left', frames=30)

    def do_jump(self):
        self.key('jump', True)
        self.frame(36)
        self.key('jump', False)
        self.land()
        self.tap('jump', frames=3, after=10)
        self.tap('jump', frames=3, after=4)
        self.land()

    def do_dash(self):
        dx = self.dummy_x()
        self.walk_to(dx - 170)
        self.aim = (dx + 400, self.p.y + 60)
        self.tap('dash', frames=2, after=30)
        self.aim = None

    def do_attack(self):
        dx = self.dummy_x()
        self.walk_to(dx - 110)
        self.aim = (dx, self.p.y + 60)
        for _ in range(4):
            self.click(hold=3, after=30)

    def do_combo(self):
        dx = self.dummy_x()
        self.walk_to(dx - 110)
        self.aim = (dx, self.p.y + 60)
        self.frame(40)                               # 앞 단계의 연타가 끊긴 뒤 1타부터
        for _ in range(6):
            self.click(hold=2, after=20)
            if 'combo3' in self.drill().got:
                break
        self.frame(30)
        self.click(hold=110, after=30)               # 꾹 눌러 차징

    def do_air(self):
        self.aim = (self.p.x + 300, self.p.y + 120)
        self.tap('jump', frames=12, after=6)
        self.click(hold=2, after=4)
        self.land()
        self.frame(20)
        self.tap('jump', frames=14, after=4)
        self.aim = (self.p.x + 10, self.p.y - 400)    # 발밑을 겨눈다
        self.frame(1)                                  # 겨눈 곳은 다음 프레임에 들어간다
        self.click(hold=2, after=4)
        self.land()
        self.aim = None
        self.frame(20)

    def do_enhance(self):
        dx = self.dummy_x()
        self.walk_to(dx - 110)
        self.aim = (dx, self.p.y + 60)
        self.tap('enhance', frames=2, after=6)
        self.click(hold=2, after=40)

    def do_swap(self):
        self.tap('weapon2', frames=2, after=20)

    def do_reload(self):
        self.tap('reload', frames=2, after=20)

    def do_potion(self):
        self.tap('potion', frames=2, after=20)

    def do_pickup(self):
        ped = self.drill().pedestal
        self.walk_to(ped.x)
        self.tap('interact', frames=2, after=20)

    def run(self, skip_at=None):
        """조작 익히기를 끝까지 지나간다. skip_at이면 그 단계에서 건너뛴다. 지나간 단계 id 목록을 돌려준다."""
        done = []
        while self.drill() is not None and not self.drill().finished:
            sid = self.drill().step_id()
            if sid == skip_at:
                self.drill().skip()
                self.frame(3)
                return done
            for _ in range(3):
                getattr(self, 'do_' + sid)()
                if self.wait_step(sid, 120):
                    break
            else:
                raise RuntimeError(f'{sid} 단계를 넘기지 못했다: {sorted(self.drill().got)}')
            done.append(sid)
        for _ in range(60 * 5):                     # '마쳤습니다'를 보여 준 뒤 은신처로
            if self.drill() is None:
                break
            self.frame()
        return done


def fresh_play(start_drill=True):
    """임시 저장·설정으로 play_mode를 연다 (창 없이). 조작 익히기를 시작해 둔다."""
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import log
    log.PATH = os.path.join(tempfile.mkdtemp(), 'haze_log.txt')
    import options
    options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
    import meta
    meta.PATH = os.path.join(tempfile.mkdtemp(), 'save.json')
    meta.reset()
    meta.save()
    import game_framework
    import play_mode
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    play_mode.drill_on_enter = start_drill
    play_mode.enter()
    return play_mode


if __name__ == '__main__':
    pm = fresh_play()
    bot = Bot(pm)
    steps = bot.run()
    import meta
    print('지나간 단계', steps, '프레임', bot.frames, f'({bot.frames / 60:.0f}초)', '저장', meta.state.get('drill'),
          '지금 구역', pm.stage.name)
