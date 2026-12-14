"""T4-fix (2026-12-15) 조작 익히기 창 확인: 창(모니터 2)을 띄우고 창 안에서 도는 봇이 11단계를 처음부터 끝까지 한다.

src/main.py와 같은 순서로 창을 열고(최근접 필터·모니터 2·그림 미리 읽기) play_mode를 매 프레임 창에 그린다.
키·마우스는 봇이 게임 안에서 넣는다(SendInput을 쓰지 않는다: 다른 에이전트의 창과 겹치지 않게).
단계마다 먼저 틀린 조작(다른 키, 너무 일찍 뗌, 허수아비가 없는 쪽으로 공격)을 해서 칸이 차지 않는 것을 찍고(_1wrong),
그다음 맞는 조작으로 칸이 다 찬 순간(완료 표시)을 찍는다(_2done). 난 소리 이름을 단계마다 적는다.
설정·저장·기록 파일은 임시 폴더를 쓴다 (사용자 파일을 건드리지 않는다).
  python tools/t4fix_shots.py [출력 폴더]      기본 shots/review (T4fix_*.png, 원본 크기)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
os.chdir(ROOT)

import t4_shots  # noqa: E402

played = []


class Live(t4_shots.Shooter):
    """매 프레임 창에 그리는 Shooter. 사진 이름 앞은 T4fix_."""
    def __init__(self, out):
        super().__init__(out)
        import assets
        assets.preload(sounds=False)
        real = assets.play_sound

        def logged(name, *a, **k):
            played.append(name)
            return real(name, *a, **k)
        assets.play_sound = logged
        self.clear_frames = {}

    def grab(self, name, mod=None):
        import ctypes
        from PIL import Image
        import play_mode
        import transition
        transition._left = 0.0
        (mod or play_mode).draw()
        w, h = self.size
        buf = (ctypes.c_ubyte * (w * h * 4))()
        self.sdl2.SDL_RenderReadPixels(self.p2.renderer, None, self.sdl2.SDL_PIXELFORMAT_RGBA32, buf, w * 4)
        path = os.path.join(self.out, f'T4fix_{name}.png')
        Image.frombuffer('RGBA', (w, h), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB').save(path)
        self.p2.update_canvas()
        print('찍음', path)

    def show(self, _bot=None):
        import drill
        import play_mode
        import game_world
        if not game_world.world:
            return
        d = drill.current
        if d is not None and not d.finished and d.cleared():      # 칸이 다 찬 뒤 8프레임째를 한 번 찍는다 (완료 표시)
            key = (d.index, d.step_id())
            self.clear_frames[key] = self.clear_frames.get(key, 0) + 1
            if self.clear_frames[key] == 8:
                self.grab(f'{d.index + 1:02d}_{d.step_id()}_2done')
                return
        play_mode.draw()
        self.p2.update_canvas()
        self.p2.get_events()                     # 창이 '응답 없음'이 되지 않게


def wrong(bot, sid):
    """그 단계에서 틀린 조작을 한다 (tests/test_t4_drill.test_wrong_inputs_never_advance와 같은 것)."""
    p = bot.p

    def away():                                      # 허수아비 반대쪽(왼쪽 빈 곳)을 겨눈다 (다음 프레임에 들어간다)
        bot.aim = (p.x - 500, p.y + 60)
        bot.frame(1)
    if sid == 'move':
        bot.tap('jump', frames=20, after=40)
        bot.land()
        bot.click(hold=3, after=30)
        return '점프·공격만'
    if sid == 'jump':
        bot.tap('jump', frames=3, after=40)
        bot.land()
        return '짧게 한 번'
    if sid == 'dash':
        bot.walk_to(bot.dummy_x() - 170)
        bot.aim = (p.x - 400, p.y + 60)
        bot.frame(1)                                 # 겨눈 곳은 다음 프레임에 들어간다
        bot.tap('dash', frames=2, after=30)
        bot.aim = None
        return '허수아비 반대쪽으로 대시'
    if sid == 'attack':
        bot.walk_to(bot.dummy_x() - 110)
        away()
        for _ in range(4):
            bot.click(hold=3, after=30)
        bot.aim = None
        return '빈 쪽으로 네 번'
    if sid == 'combo':
        bot.click(hold=3, after=40)
        bot.click(hold=8, after=40)
        return '두 번, 차기 전에 뗌'
    if sid == 'air':
        bot.click(hold=3, after=30)
        return '땅에서 공격'
    if sid == 'enhance':
        bot.walk_to(bot.dummy_x() - 110)
        away()
        bot.tap('enhance', frames=2, after=6)
        bot.click(hold=3, after=40)
        bot.aim = None
        return '강화한 공격을 허공에'
    if sid == 'swap':
        bot.tap('weapon1', frames=2, after=20)
        bot.tap('reload', frames=2, after=20)
        return '1번 칸·장전 키'
    if sid == 'reload':
        away()
        for _ in range(4):
            bot.click(hold=2, after=14)
        bot.aim = None
        return '다 쏴서 저절로 장전'
    if sid == 'potion':
        bot.tap('interact', frames=2, after=20)
        bot.tap('jump', frames=2, after=20)
        bot.land()
        return '상호작용·점프'
    if sid == 'pickup':
        bot.tap('interact', frames=2, after=20)
        return '진열대에서 멀리'
    return ''


def run(s):
    import drill
    import drill_bot
    import play_mode
    pm = drill_bot.fresh_play(start_drill=True)
    t4_shots.quiet_hints()
    play_mode.message_time = 0.0
    bot = drill_bot.Bot(pm, on_frame=s.show)
    rows = []
    d = drill.current
    while drill.current is not None and not d.finished:
        sid, n = d.step_id(), d.index + 1
        bot.frame(20)
        if sid == 'pickup':                                  # 진열대 설명이 보이게 앞까지 가서 찍는다 (줍기 전)
            what = wrong(bot, sid)
            ok_wrong = not d.got
            s.grab(f'{n:02d}_{sid}_1wrong')
            bot.walk_to(d.pedestal.x)
            bot.frame(10)
            s.grab(f'{n:02d}_{sid}_1near')
        else:
            what = wrong(bot, sid)
            ok_wrong = not d.got or (sid == 'enhance' and d.got == {'enh_use'})
            bot.frame(6)
            s.grab(f'{n:02d}_{sid}_1wrong')
        if sid == 'reload':
            bot.frame(int(60 * 2.6))                         # 저절로 하는 장전이 끝날 때까지
        start_sound = len(played)
        for _ in range(4):
            getattr(bot, 'do_' + sid)()
            for _f in range(200):
                if d.step_id() != sid or d.finished:
                    break
                bot.frame()
            if d.step_id() != sid or d.finished:
                break
        else:
            raise RuntimeError(f'{sid} 단계를 넘기지 못했다: {sorted(d.got)}')
        sounds = [x for x in played[start_sound:] if x.startswith('ui_')]
        rows.append((n, sid, what, ok_wrong, sounds))
    for _ in range(60 * 4):
        if drill.current is None:
            break
        if d.finish_left < drill.FINISH_TIME - 0.5 and not getattr(d, '_shot', False):
            d._shot = True
            s.grab('99_finish')
        bot.frame()
    print()
    print('| 단계 | 틀린 조작 | 막혔나(칸 안 참) | 맞는 조작 뒤 UI 소리 |')
    for n, sid, what, ok, sounds in rows:
        print(f'| {n} {sid} | {what} | {"예" if ok else "아니오(넘어감!)"} | {", ".join(sounds)} |')
    import meta
    print('저장', meta.state.get('drill'), '지금 구역', pm.stage.name, '프레임', bot.frames)
    return rows


def bright_card(s):
    """밝은 판·이펙트가 카드 바로 뒤에 있을 때: 카드 자리에 흰·청록·주황·하늘 면(UI 층 맨 앞)과 세계 층의 빛 이펙트를 깔고
    그 위에 카드를 그린다. 바탕이 불투명하면 카드 안에는 아무것도 비치지 않는다."""
    import assets
    import camera
    import config
    import drill
    import drill_bot
    import effects
    import game_world
    pm = drill_bot.fresh_play(start_drill=True)
    t4_shots.quiet_hints()
    d = drill.current
    while d.step_id() != 'combo':
        d.next_step()
    bot = drill_bot.Bot(pm)
    bot.frame(10)
    W = config.SCREEN_W
    top = drill.Drill.CARD_TOP

    class Behind:
        def update(self, _dt=0):
            pass

        def draw(self):
            x0 = (W - drill.Drill.CARD_W) // 2 - 60
            for i, c in enumerate(((250, 250, 250), (46, 230, 214), (255, 150, 60), (120, 200, 255))):
                assets.draw_rect_color(x0 + i * 280, top - 190, 280, 220, c)
    behind = Behind()
    game_world.world[game_world.LAYER_UI].insert(0, behind)
    cx, cy = camera.offset()
    for k in range(5):
        effects.spawn_bloom(W // 2 - 400 + k * 200 - cx, top - 70 - cy, (255, 255, 255), big=True, life=1.0)
        effects.spawn_flare(W // 2 - 400 + k * 200 - cx, top - 70 - cy, (46, 230, 214), big=True)
    bot.frame(2)
    s.grab('card_bright')
    game_world.world[game_world.LAYER_UI].remove(behind)


def card_sheets(s):
    """11단계 카드를 한 장에 모은다: 키를 바꾼 키보드(점프 K·대시 L·상호작용 E)와 게임패드. 다시 짚는 줄을 켠 채로."""
    import ctypes
    from PIL import Image
    from pico2d import SDLK_e, SDLK_k, SDLK_l
    import drill
    import drill_bot
    import input_device
    import keybinds
    import play_mode
    import transition
    pm = drill_bot.fresh_play(start_drill=True)
    t4_shots.quiet_hints()
    bot = drill_bot.Bot(pm)
    bot.frame(10)
    play_mode.message_time = 0.0
    d = drill.current
    x0, w = (s.size[0] - drill.Drill.CARD_W) // 2 - 10, drill.Drill.CARD_W + 20
    top = s.size[1] - drill.Drill.CARD_TOP - 10
    for name, setup in (('keys_rebound', lambda: [keybinds.bind('jump', 0, SDLK_k), keybinds.bind('dash', 0, SDLK_l),
                                                  keybinds.bind('interact', 0, SDLK_e)]),
                        ('keys_pad', lambda: input_device.use(input_device.PAD))):
        setup()
        rows = []
        d.index = -1
        d.finished = False
        d.next_step()
        while d.index < len(drill.STEPS):
            bot.frame(1)
            d.reminded = True
            d.got = set()
            transition._left = 0.0
            play_mode.message_time = 0.0
            play_mode.draw()
            ww, hh = s.size
            buf = (ctypes.c_ubyte * (ww * hh * 4))()
            s.sdl2.SDL_RenderReadPixels(s.p2.renderer, None, s.sdl2.SDL_PIXELFORMAT_RGBA32, buf, ww * 4)
            im = Image.frombuffer('RGBA', (ww, hh), bytes(buf), 'raw', 'RGBA', 0, 1).convert('RGB')
            rows.append(im.crop((x0, top, x0 + w, top + 170)))
            s.p2.update_canvas()
            if d.step_id() == 'swap':                        # 장전 단계도 보이게 쌍권총을 든다
                pm.player.weapons[1] = __import__('weapon').WEAPONS['pistol'](pm.player)
                pm.player.slot, pm.player.weapon = 1, pm.player.weapons[1]
            d.index += 1
            while d.index < len(drill.STEPS) and not d._applies(drill.STEPS[d.index]):
                d.index += 1
            if d.index >= len(drill.STEPS):
                break
            d.got, d.time, d.hold = set(), 0.0, 0.0
            d._setup(drill.STEPS[d.index][0])
        sheet = Image.new('RGB', (w, 170 * len(rows)))
        for i, r in enumerate(rows):
            sheet.paste(r, (0, 170 * i))
        path = os.path.join(s.out, f'T4fix_{name}.png')
        sheet.save(path)
        print('찍음', path, len(rows), '단계')
        keybinds.reset()
        input_device.reset()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'shots', 'review')
    s = Live(out)
    t4_shots.shoot_ask(s)
    run(s)
    bright_card(s)
    card_sheets(s)


if __name__ == '__main__':
    main()
