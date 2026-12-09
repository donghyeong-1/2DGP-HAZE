"""시연 영상의 장면들 (tools/record_demo.py가 부른다). 장면 하나 = 상황 만들기 + 몇 초 돌리기.

순서(ORDER)는 발표 대본 docs/script_3rd.md의 시연 부분과 같다: 타이틀 -> 은신처 -> 전투와 게이지(각성·오버로드·페이드)
-> 증강 선택 -> 무기 넷 -> 보스 -> 최종 보스와 탈출 화면.
"""
import random

import sdl2

import record_demo as rd
from record_demo import P, bot, clear_enemies, foes, key, scene, seconds, set_gauge, spawn, start_run, tick

ORDER = ['title', 'hideout', 'fight', 'dash', 'overload', 'fade', 'augment', 'pipe', 'pistol', 'chain', 'gauntlet', 'boss', 'final']


def _skip_cards(n=200):
    """구역 제목 카드·보스 등장씬을 Enter로 넘긴다."""
    import boss_intro
    import zone_card
    for _ in range(n):
        if not (zone_card.freezing or boss_intro.freezing):
            return
        key(sdl2.SDLK_RETURN)
        tick(1)


def _hide_zone_card():
    """구역 제목 띠를 띄우지 않는다 (장면이 짧아 띠가 전투를 가린다)."""
    import game_world
    import play_mode
    import zone_card
    for o in game_world.world[game_world.LAYER_UI]:
        if isinstance(o, zone_card.ZoneCard):
            o.seen, o.t = play_mode.stage.name, None
    zone_card.showing = zone_card.freezing = False


def _encounter(weapon, zone, seed, x, gauge, enemies):
    """같은 바닥에 적을 배치해 무기와 적이 한 화면에 들어오게 한다."""
    import camera
    import play_mode
    import transition
    other = 'pistol' if weapon == 'pipe' else 'pipe'
    p = start_run(weapon, other, zone=zone, seed=seed)
    clear_enemies()
    _hide_zone_card()
    transition.tick(transition.DURATION)
    p.x = x
    camera.snap(p, play_mode.stage.room)
    set_gauge(gauge)
    for kind, dx, hp in enemies:
        spawn(kind, dx, hp=hp)
    play_mode.stage.room.locked = bool(enemies)
    return p


def _aim(target=None, direction=1):
    p = P()
    p.mouse_x, p.mouse_y = target.center if target else (p.x + direction * 600, p.center[1])


def _nearest():
    p = P()
    return min(foes(), key=lambda e: abs(e.x - p.x), default=None)


def _click():
    P().request_attack()


def _held(down):
    P().attack_held = down
    if down:
        _click()


def _enhance(i, at, fire):
    if i in at:
        if P().gauge.enhance_level == 0 and P().gauge.value + P().gauge.pending_total < 80:
            set_gauge(84)                 # 다음 무기를 시연할 수 있도록 E 3회분을 준비한다
        P().request_enhance()
    if i == fire:
        _click()


def _ready_ultimate():
    with rd.unrecorded():
        for _ in range(3):
            if not P().request_enhance():
                raise RuntimeError('궁극기 시연에 필요한 강화 3단계를 준비하지 못했다')


@scene
def scene_title():
    """타이틀: 번개 한 번, 게임 시작."""
    import game_framework
    import title_mode
    import transition
    while game_framework.stack:
        game_framework.stack.pop().exit()
    game_framework.stack.append(title_mode)
    random.seed(2)
    title_mode.enter()
    transition.tick(transition.DURATION)
    tick(1)
    storm = title_mode._get_storm()
    storm.wait = 0.9                             # 0.9초 뒤 센 번개
    storm.roll_weak = lambda: False
    tick(161)


@scene
def scene_hideout():
    """은신처: 판이 시작하는 곳. NPC 앞을 지나 출발 문 쪽으로 걷는다."""
    import game_framework
    import play_mode
    import title_mode
    if game_framework.stack and game_framework.stack[-1] is title_mode:
        key(sdl2.SDLK_RETURN)
        tick(1)
        frames = 149
    else:
        start_run('pipe', 'chain')
        frames = 150
    def walk(i):
        P().right = True
    tick(frames, walk)
    P().right = False


@scene
def scene_fight():
    """구역 1 전투: 타격과 구슬 흡수, 지상 차징, 점프 차징 내려찍기."""
    p = _encounter('pipe', 'stage1', 7, 510, 40, (('slum', 125, 60), ('guard', 345, 190), ('hound', 590, 145)))
    follow = bot('dodge', god=False)

    def fight(i):
        _aim(_nearest())
        p.invuln_left = max(p.invuln_left, 0.08)
        p.right = (i < 86 and p.mouse_x - p.x > 140) or 140 <= i < 151
        if i == 12:
            _click()
        elif i == 31:
            _held(True)
        elif i == 119:
            _held(False)
        elif i == 157:
            p.request_jump()
        elif i == 164:
            _aim()
            _held(True)
        elif i == 218:
            _held(False)
        elif i >= 245:
            follow(i)
    seconds(4.7, fight)


@scene
def scene_dash():
    """같은 적에게 대시 공격을 세 번 맞혀 표식이 채워지고 처형이 나가는 장면."""
    p = _encounter('pipe', 'stage1', 8, 580, 55, (('guard', 170, 185), ('slum', 680, 90)))
    guard = foes()[0]

    def dash(i):
        p.invuln_left = max(p.invuln_left, 0.08)
        if i in (20, 75, 130):
            _aim(direction=1 if guard.x >= p.x else -1)
            p.request_dash()
            _click()
        elif i > 171:
            _aim(_nearest())
    seconds(3.3, dash)


@scene
def scene_overload():
    """게이지가 100%에 닿으면 오버로드 폭발."""
    _encounter('pipe', 'stage1', 11, 550, 89, (('slum', 175, 400), ('slum', 300, 400),
                                              ('hound', 460, 400), ('thrower', 700, 400)))
    seconds(5.0, bot('stand', god=False))


@scene
def scene_fade():
    """페이드 상태에서 시간 경과로 0%가 되어 쓰러지는 흐름."""
    p = _encounter('pipe', 'stage1', 5, 770, 1, (('guard', 800, 90),))
    p.room.is_high_haze = False
    p.gauge._timer = 1.4         # 이미 줄던 게이지. 사망 결과를 읽을 시간도 남긴다.

    def falter(i):
        p.left = i < 48
        p.right = 60 <= i < 91
        _aim(_nearest())
        if i == 69:
            _click()
    seconds(4.3, falter)


@scene
def scene_augment():
    """방을 깨면 증강 셋 중 하나 (가끔 저주 카드)."""
    import curse
    import game_framework
    import mutation_mode
    import mutations
    import play_mode
    p = _encounter('pipe', 'stage1', 3, 560, 55, ())
    cards = mutations.offer(p, random.Random(4))[:2] + [curse.CARD + 'frail']
    play_mode._on_mutation(cards)
    opening = rd.R.frame
    seconds(1.5)
    key(sdl2.SDLK_d)
    seconds(0.9)
    key(sdl2.SDLK_d)
    seconds(1.4)
    key(sdl2.SDLK_a)
    seconds(0.85)
    key(sdl2.SDLK_RETURN)
    for _ in range(36):                          # 고른 카드가 밝아지고 창이 닫힌다
        if game_framework.stack[-1] is not mutation_mode:
            break
        tick(1)
    tick(max(0, 306 - (rd.R.frame - opening)))


@scene
def scene_pipe():
    """철파이프 궁극기: 적 사이를 잇는 순간이동 베기와 마지막 빛줄기."""
    p = _encounter('pipe', 'stage1', 19, 820, 87, (('slum', -290, 115), ('guard', 195, 235),
                                                 ('hound', 380, 175), ('slum', -465, 140)))

    def attack(i):
        _aim()
        p.invuln_left = max(p.invuln_left, 0.08)
        _enhance(i, (8, 18, 28), 39)
    seconds(2.15, attack)


@scene
def scene_pistol():
    """쌍권총 평타·수동 장전·차징 관통탄·궁극기 기탄 포격."""
    p = _encounter('pistol', 'stage2', 21, 510, 79, (('guard', 460, 320), ('thrower', 690, 240),
                                                    ('guard', 960, 350)))

    def attack(i):
        p.invuln_left = max(p.invuln_left, 0.08)
        _aim(_nearest() if i < 198 else None)
        if i in (6, 16):
            _click()
        elif i == 26:
            p.request_reload()
        elif i == 78:
            _held(True)
        elif i == 157:
            _held(False)
        _enhance(i, (158, 169, 180), 198)
    seconds(5.35, attack)


@scene
def scene_chain():
    """사슬 채찍·3타 회오리·공중에 펼치는 차징·빛나는 사슬 궁극기."""
    p = _encounter('chain', 'stage2', 22, 900, 51, (('guard', 290, 320), ('thrower', 515, 250),
                                                   ('guard', -385, 320), ('hound', 430, 240)))

    def attack(i):
        p.invuln_left = max(p.invuln_left, 0.08)
        _aim(_nearest())
        if i == 6:
            _click()
        elif i == 32:
            _held(True)
        elif i == 124:
            _held(False)
    tick(176, attack)

    _encounter('chain', 'stage2', 24, 845, 86, (('guard', -335, 235), ('thrower', 315, 230),
                                                 ('hound', 445, 240), ('guard', -185, 220)))
    _ready_ultimate()
    _aim(_nearest())
    tick(4)
    _click()
    tick(84)


@scene
def scene_gauntlet():
    """건틀릿 주먹 3연타·차징 돌진·궁극기 연쇄 추돌."""
    p = _encounter('gauntlet', 'stage3', 23, 700, 55, (('knight', 120, 350), ('hound', 340, 290),
                                                       ('knight', 615, 320), ('slum', 800, 220)))

    def attack(i):
        p.invuln_left = max(p.invuln_left, 0.08)
        _aim(_nearest())
        p.right = i < 19 and p.mouse_x - p.x > 120
        if i in (4, 24):
            _click()
        elif i == 45:
            _held(True)
        elif i == 132:
            _held(False)
    tick(139, attack)

    _encounter('gauntlet', 'stage3', 25, 930, 87, (('knight', 158, 290), ('hound', 326, 245),
                                                   ('slum', 486, 210)))
    _ready_ultimate()
    _aim()
    tick(4)
    _click()
    tick(97)


@scene
def scene_boss():
    """구역 2 보스 크래셔의 착지, 관통 일섬, 무기 교체와 근접전."""
    import boss_intro
    import camera
    import play_mode
    import transition
    p = start_run('pistol', 'pipe', zone='stage2', seed=31)
    boss_intro.seen.clear()
    set_gauge(70)
    play_mode._test_jump('boss')
    boss = play_mode.stage.boss
    p.x = boss.x - 640
    camera.snap(p, p.room)
    transition.tick(transition.DURATION)
    start = rd.R.frame
    seconds(2.8)                                 # 크래셔가 위에서 떨어지는 등장씬
    _skip_cards()
    fight = bot('dodge', god=False, keep_gauge=(20, 89))

    def attack(i):
        _aim(boss)
        if i in (12, 26):
            p.request_enhance()
        elif i == 41:
            _click()
        elif i == 84:
            p.request_jump()
        elif i == 92:
            _held(True)
        elif i == 132:
            _held(False)
        elif i == 146:
            p.swap_weapon(1, strike=True)
        elif i > 146:
            fight(i)
    tick(534 - (rd.R.frame - start), attack)


@scene
def scene_final():
    """탑 꼭대기: 헤이즈 심장을 쓰러뜨리고 탈출 화면까지."""
    import game_framework
    import game_world
    import impact_frame
    import play_mode
    import transition
    each = bot('dodge', keep_gauge=(50, 85))
    with rd.unrecorded():                        # 아크를 쓰러뜨려 N-00 원형이 내려오는 부분을 준비한다 (O3)
        start_run('pistol', 'pipe', zone='stage3', seed=41)
        set_gauge(72)
        play_mode._test_jump('boss')
        st = play_mode.stage
        for _ in range(3000):
            boss = st.boss
            if boss is not None and boss.kind == 'origin':
                break
            if boss is not None and boss.kind == 'ark' and boss.alive:
                boss.hp = min(boss.hp, 1)
            _skip_cards(2)
            tick(1, each)
        else:
            raise RuntimeError('헤이즈 심장이 나타나지 않았다')
        _skip_cards()
        tick(60, each)
        if (impact := impact_frame._current()) is not None:
            game_world.remove_object(impact)       # 준비 중에 아크를 맞힌 컷은 촬영 시작에 남기지 않는다
    transition.tick(transition.DURATION)
    st.boss.hp = min(st.boss.hp, 420)
    opening = rd.R.frame
    for i in range(240):                         # 4초 싸운다
        _skip_cards(2)
        tick(1, each)
    if st.boss is not None and st.boss.alive:
        st.boss.hp = 1
    while rd.R.frame - opening < 551:            # 결과 화면을 읽을 수 있게 마지막 1.5초 이상을 남긴다
        if game_framework.stack[-1] is not play_mode:
            break
        _skip_cards(2)
        if not foes() and P() is not None:
            P().right = True
            tick(1)
        else:
            tick(1, each)
    if game_framework.stack[-1] is play_mode:
        raise RuntimeError('시연 시간 안에 헤이즈 심장 방을 나가지 못했다')
    tick(731 - (rd.R.frame - opening))
