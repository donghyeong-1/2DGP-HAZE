"""O4 (2026-12-09) 보스 버그 둘 + N-00 게이지 이름 테스트 (창 없이). 실행: python tests/test_o4_bosses.py

사용자 (main에서 해 보고):
1. "2번째 보스 하늘에서 떨어지기 때문에 대사할 때 안보임" -> 대사 줄이 떠 있는 동안 말하는 보스의 몸 상자가 늘 카메라 화면 안.
   네 보스(문지기·크래셔·아크·N-00), 처음(intro)과 다시 만났을 때(again), 넘기기(Enter·Space)를 누르는 여러 때를 다 본다.
   페이즈·쓰러짐 한 줄(bark)도 뜨는 동안 보스가 화면 안으로 들어온다.
2. "최종보스 죽고 나면 이전 보스 시체가 나옴" -> 아크의 몸은 N-00이 내려오는 동안 치운다. 그 뒤로 아크는 그려지지 않는다.
   N-00이 쓰러진 뒤 world에 남는 보스 몸은 N-00뿐(동료의 몸도 남지 않는다).
3. N-00 자기 게이지 이름: '과적' -> '헤이즈 게이지', 100% 글 -> '오버로드'.
사용자의 실제 저장·설정 파일은 열지 않는다: options.PATH·meta.PATH를 임시 경로로 바꾼다.
"""
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')

import log  # noqa: E402

log.PATH = os.path.join(tempfile.mkdtemp(), 'haze_log.txt')
import options  # noqa: E402

options.PATH = os.path.join(tempfile.mkdtemp(), 'opt.json')
import meta  # noqa: E402

meta.PATH = os.path.join(tempfile.mkdtemp(), 'meta.json')

import config  # noqa: E402
import game_framework  # noqa: E402

DT = 1 / 60
STAGE_OF = {'gatekeeper': 'stage1', 'crasher': 'stage2', 'ark': 'stage3', 'origin': 'stage3'}


def _open(kind, intro=True):
    """play_mode로 판을 열고 그 보스의 방에 들어간다. N-00이면 아크를 쓰러뜨려 내려오게 한다. 엔딩 전환은 기록만."""
    import boss_intro
    import play_mode
    import stage as stage_mod
    import zone_card
    config.BOSS_INTRO = intro
    play_mode.hide_cursor = lambda: None
    game_framework.stack[:] = [play_mode]
    modes = []
    game_framework.change_mode = lambda m: modes.append(m)
    play_mode.enter()
    play_mode._go_stage(STAGE_OF[kind])
    st = play_mode.stage
    st.enter_room(stage_mod.boss_room(st), 'L')
    zone_card.freezing = zone_card.showing = False
    for o in play_mode.game_world.world[play_mode.game_world.LAYER_UI]:
        if isinstance(o, zone_card.ZoneCard):
            o.close_now() if hasattr(o, 'close_now') else None
    p = play_mode.player
    p.no_death = True
    if kind == 'origin':
        boss_intro.seen.add('ark')
        _skip_intro(play_mode)                       # 아크 등장씬은 넘긴다
        st.boss.take_damage(10 ** 6, from_x=p.x)
    return play_mode, st, p, modes


def _intro_obj(play_mode):
    import boss_intro
    for o in play_mode.game_world.world[play_mode.game_world.LAYER_UI]:
        if isinstance(o, boss_intro.BossIntro):
            return o
    return None


def _step(play_mode, p):
    p.hp = p.max_hp
    if not config.BOSS_INTRO:                        # 등장씬을 끈 판에서는 보스 이름 띠가 게임을 멈춘다: 닫는다
        import zone_card
        for o in play_mode.game_world.world[play_mode.game_world.LAYER_UI]:
            if isinstance(o, zone_card.ZoneCard):
                o.t = None
        zone_card.freezing = zone_card.showing = False
    game_framework.frame_time = DT
    play_mode.update()


def _skip_intro(play_mode, limit=20.0):
    import boss_intro
    import zone_card
    it = _intro_obj(play_mode)
    t = 0.0
    while t < limit:
        _step(play_mode, play_mode.player)
        t += DT
        if it.step is not None and it.age >= boss_intro.ADVANCE_GUARD:
            it.advance()
        if it.step in (None, 'out') and not zone_card.freezing and t > 0.5:
            return


def _view():
    import camera
    return camera.x, camera.y, camera.x + config.SCREEN_W, camera.y + config.SCREEN_H


def _box(b):
    return b.x - b.hb_w / 2, b.y, b.x + b.hb_w / 2, b.y + b.hb_h


def _inside(box, view, margin=0):
    return (box[0] >= view[0] + margin and box[2] <= view[2] - margin
            and box[1] >= view[1] + margin and box[3] <= view[3] - margin)


def _watch_lines(kind, press, again=False):
    """등장씬을 끝까지 돌리며 대사 줄이 보이는 매 프레임 보스 몸 상자가 화면 안인지 본다. press(intro)가 True면 넘기기."""
    import boss_intro
    import zone_card
    boss_intro.reset_all()
    if again:
        boss_intro.seen.add(kind)
    play_mode, st, p, modes = _open(kind)
    it = _intro_obj(play_mode)
    bad, lines = [], 0
    for i in range(int(25 / DT)):
        _step(play_mode, p)
        if it.step is not None and it.age >= boss_intro.ADVANCE_GUARD and press(it):
            it.advance()
        if it.step == 'lines' and it.line() and it.boss.kind == kind:
            lines += 1
            b = it.boss
            if not _inside(_box(b), _view()):
                bad.append((round(it.age, 2), it.line_index, [round(v) for v in _box(b)], [round(v) for v in _view()]))
        if it.boss is not None and it.boss.kind == kind and it.step is None and not zone_card.freezing:
            break
    assert lines > 0, f'{kind}: 대사 줄이 한 번도 안 떴다'
    return bad


PRESSES = {
    'none': lambda it: False,
    'spam': lambda it: True,                                     # 들어오며 점프(Space)를 계속 누른다
    'pan': lambda it: it.step == 'pan',                          # 카메라가 가는 중에 한 번
    'wait': lambda it: it.step == 'wait',
    'drop': lambda it: it.step == 'drop' and it.t > 0.3,         # 그림자가 커지는 중에
}


def test_boss_is_on_screen_for_every_intro_line():
    fails = []
    for kind in ('gatekeeper', 'crasher', 'ark', 'origin'):
        for again in (False, True):
            for name, press in PRESSES.items():
                bad = _watch_lines(kind, press, again)
                if bad:
                    fails.append(f'{kind} {"again" if again else "intro"} 누름={name}: {len(bad)}프레임, 처음 {bad[0]}')
    assert not fails, '대사 동안 보스가 화면 밖:\n' + '\n'.join(fails)


def test_boss_comes_into_view_while_its_bark_is_shown():
    """페이즈·쓰러짐 한 줄: 주인공이 보스에게서 1500px(쌍권총 사거리쯤, 화면 폭의 0.8배) 떨어져 있어도 한 줄이 떠 있는 동안
    보스가 화면 안으로 들어온다(0.5초 안). 주인공도 화면 안에 남는다."""
    import boss_intro
    fails = []
    for kind in ('gatekeeper', 'crasher', 'ark', 'origin'):
        boss_intro.reset_all()
        play_mode, st, p, modes = _open(kind, intro=False)
        b = st.boss
        if kind == 'origin':
            for _ in range(int(3 / DT)):
                _step(play_mode, p)
            b = st.boss
            b.finish_intro()
        room = st.room
        far = b.x - 1500 if b.x >= room.width / 2 else b.x + 1500
        far = max(100.0, min(room.width - 100.0, far))       # 방 안에서 (N-00은 방 가운데라 1440px)
        p.x = far
        import camera
        camera.snap(p, room)
        for _ in range(5):
            _step(play_mode, p)
        boss_intro.bark(b, 'phase2')
        seen_at = None
        for i in range(int(boss_intro.bark_time(boss_intro.LINES[kind]['phase2']) / DT)):
            p.x = far
            _step(play_mode, p)
            if boss_intro.current_bark() is None:
                break
            if _inside(_box(b), _view()):
                seen_at = i * DT
                cx, cy = p.center
                assert _inside((cx, cy, cx, cy), _view(), 100), f'{kind}: 보스를 들이느라 주인공이 화면 밖으로 나갔다'
                break
        if seen_at is None or seen_at > 0.5:
            fails.append(f'{kind}: 보스 {[round(v) for v in _box(b)]}, 화면 {[round(v) for v in _view()]}, 들어온 때 {seen_at}')
    assert not fails, '한 줄 대사 동안 보스가 화면 밖:\n' + '\n'.join(fails)


# ----- 2. N-00이 쓰러진 뒤 앞 보스의 몸 -----
def _boss_bodies(play_mode):
    """world에 남아 그려지는 보스·동료 몸 (아크·N-00·동료·동료 더미·쓰러진 몸)."""
    import origin_allies
    from enemy import Corpse
    out = []
    for layer in play_mode.game_world.world:
        for o in layer:
            k = getattr(o, 'kind', None)
            if k in ('ark', 'origin', 'crasher', 'gatekeeper') or isinstance(o, (origin_allies.Ally, origin_allies.AllyPile)):
                out.append(o)
            elif isinstance(o, Corpse) and str(o.name).startswith('boss_'):
                out.append(o)
    return out


def test_ark_body_is_cleared_while_origin_descends_and_never_returns():
    import origin
    from ark import Ark
    play_mode, st, p, modes = _open('origin', intro=False)
    gone_at = None
    for i in range(int(3.2 / DT)):
        _step(play_mode, p)
        if gone_at is None and not any(isinstance(o, Ark) for o in _boss_bodies(play_mode)):
            gone_at = i * DT
    b = st.boss
    assert isinstance(b, origin.Origin)
    assert gone_at is not None, '아크의 몸이 N-00이 내려오는 동안 치워지지 않았다'
    assert gone_at <= origin.O['intro'], f'아크가 {gone_at:.2f}초에야 치워졌다 (내려오기 {origin.O["intro"]}초)'
    b.finish_intro()
    for _ in range(int(2 / DT)):
        _step(play_mode, p)
        assert not any(isinstance(o, Ark) for o in _boss_bodies(play_mode)), 'N-00 싸움 중에 아크가 다시 그려진다'


def test_only_origin_remains_after_it_falls():
    import origin
    import origin_allies
    from ark import Ark
    play_mode, st, p, modes = _open('origin', intro=False)
    for _ in range(int(3 / DT)):
        _step(play_mode, p)
    b = st.boss
    b.finish_intro()
    b.phase, b.revive_used = 2, True
    b._begin_command()                              # 동료가 나와 있는 채로 쓰러지는 경우까지 본다
    for _ in range(int(1.5 / DT)):
        _step(play_mode, p)
    alive = [a for a in b.allies if a.alive]
    assert alive, '동료가 나오지 않았다'
    alive[0].take_damage(10 ** 6, from_x=p.x)       # 하나는 결정 더미로 누워 있다
    for _ in range(int(1 / DT)):
        _step(play_mode, p)
    b.phase, b.commanding, b.command_done = 3, False, True      # 쓰러질 수 있는 3페이즈 (동료·더미는 남겨 둔 채)
    b.to_CHASE()
    b.take_damage(10 ** 7, from_x=None)
    assert not b.alive
    for t in range(int((origin.DEATH_SCENE + 4.0) / DT)):
        _step(play_mode, p)
        bodies = _boss_bodies(play_mode)
        assert not any(isinstance(o, Ark) for o in bodies), f'쓰러진 뒤 {t * DT:.1f}초에 아크의 몸이 보인다'
        others = [o for o in bodies if o is not b and not isinstance(o, origin_allies.AllyPile)]
        assert not others, f'쓰러진 뒤 {t * DT:.1f}초에 N-00 말고 남은 몸: {[type(o).__name__ for o in others]}'
        if t * DT > 1.5:
            piles = [o for o in bodies if isinstance(o, origin_allies.AllyPile)]
            assert not piles, f'쓰러진 뒤 {t * DT:.1f}초에 동료 결정 더미가 남았다'


# ----- 3. N-00 자기 게이지 이름 -----
def test_origin_gauge_is_called_haze_gauge_and_overload():
    import origin
    assert origin.GAUGE_NAME == '헤이즈 게이지'
    assert origin.BURST_WORD == '오버로드'
    for name in ('origin.py', 'ui.py', 'origin_allies.py', 'origin_hazards.py', 'boss_intro.py'):
        src = open(os.path.join(ROOT, 'src', name), encoding='utf-8').read()
        assert '과적' not in src, f'{name}에 아직 과적이 있다'


if __name__ == '__main__':
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
            print('통과', name)
    print(sum(1 for n in globals() if n.startswith('test_')), '개 통과')
