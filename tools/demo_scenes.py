"""시연 영상의 장면들 (tools/record_demo.py가 부른다). 장면 하나 = 상황 만들기 + 몇 초 돌리기.

순서(ORDER)는 발표 대본 docs/script_3rd.md의 시연 부분과 같다: 타이틀 -> 은신처 -> 전투와 게이지(각성·오버로드·페이드)
-> 증강 선택 -> 무기 넷 -> 보스 -> 최종 보스와 탈출 화면.
"""
import random

import sdl2

import record_demo as rd
from record_demo import P, bot, clear_enemies, foes, key, scene, seconds, set_gauge, spawn, start_run, tick

ORDER = ['title', 'hideout', 'fight', 'overload', 'fade', 'augment', 'pistol', 'chain', 'gauntlet', 'boss', 'final']


def _skip_cards(n=200):
    """구역 제목 카드·보스 등장씬을 Enter로 넘긴다 (찍지 않는 프레임이 아니라 그대로 찍힌다: 짧게만)."""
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


@scene
def scene_title():
    """타이틀: 번개 한 번, 게임 시작."""
    import game_framework
    import title_mode
    while game_framework.stack:
        game_framework.stack.pop().exit()
    game_framework.stack.append(title_mode)
    title_mode.enter()
    tick(1)
    storm = title_mode._get_storm()
    storm.wait = 0.9                             # 0.9초 뒤 센 번개
    storm.roll_weak = lambda: False
    seconds(2.7)
    key(sdl2.SDLK_RETURN)
    tick(2)


@scene
def scene_hideout():
    """은신처: 판이 시작하는 곳. NPC 앞을 지나 출발 문 쪽으로 걷는다."""
    import game_framework
    import play_mode
    if not game_framework.stack or game_framework.stack[-1] is not play_mode:
        start_run('pipe', 'chain')
    P().set_loadout('pipe', 'chain')
    P().swap_weapon(0)

    def walk(i):
        P().right = True
    seconds(2.5, walk)
    P().right = False


@scene
def scene_fight():
    """구역 1 전투: 철파이프로 때리면 구슬이 날아와 게이지가 오른다. E로 게이지를 써서 강화."""
    p = start_run('pipe', 'chain', zone='stage1')
    clear_enemies()
    p.swap_weapon(0)
    set_gauge(34)
    for kind, dx in (('slum', 460), ('hound', 700), ('slum', -420), ('thrower', 900), ('slum', 1100), ('guard', -760), ('slum', 1300),
                     ('hound', -1000)):
        spawn(kind, dx, hp=90)
    seconds(8.0, bot('dodge', enhance_at=(250,), keep_gauge=(20, 86)))      # 오버로드는 다음 장면에서만


@scene
def scene_overload():
    """게이지가 100%에 닿으면 오버로드 폭발."""
    p = start_run('pipe', 'chain', zone='stage1', seed=11)
    clear_enemies()
    _hide_zone_card()
    p.swap_weapon(0)
    set_gauge(88)
    for kind, dx in (('slum', 300), ('slum', 420), ('hound', 560), ('slum', -340), ('thrower', 760)):
        spawn(kind, dx, hp=400)
    seconds(5.0, bot('stand'))


@scene
def scene_fade():
    """게이지가 바닥나면 페이드: 화면이 바래고 힘이 빠진다. 때려서 되찾는다."""
    p = start_run('pipe', 'chain', zone='stage1', seed=5)
    clear_enemies()
    _hide_zone_card()
    p.swap_weapon(0)
    set_gauge(9)
    for kind, dx in (('slum', 700), ('slum', 880), ('hound', -700)):
        spawn(kind, dx)
    seconds(4.2, bot('dodge'))


@scene
def scene_augment():
    """방을 깨면 증강 셋 중 하나 (가끔 저주 카드)."""
    import curse
    import game_framework
    import mutation_mode
    import mutations
    import play_mode
    p = start_run('pipe', 'chain', zone='stage1', seed=3)
    clear_enemies()
    _hide_zone_card()
    set_gauge(55)
    seconds(0.4)
    cards = mutations.offer(p, random.Random(4))[:2] + [curse.CARD + 'frail']
    play_mode._on_mutation(cards)
    seconds(1.3)
    key(sdl2.SDLK_d)
    seconds(0.9)
    key(sdl2.SDLK_d)
    seconds(1.2)
    key(sdl2.SDLK_a)
    seconds(0.8)
    key(sdl2.SDLK_RETURN)
    for _ in range(90):                          # 고른 뒤 창이 닫힐 때까지
        if game_framework.stack[-1] is not mutation_mode:
            break
        tick(1)
    seconds(0.5)


def _weapon_scene(first, second, zone, seed, kinds, secs, enhance_at, gauge=96, hp=None):
    p = start_run(first, second, zone=zone, seed=seed)
    clear_enemies()
    _hide_zone_card()
    p.swap_weapon(0)
    set_gauge(gauge)
    for kind, dx in kinds:
        spawn(kind, dx, hp=hp)
    seconds(secs, bot('dodge', enhance_at=enhance_at, keep_gauge=(45, 88)))


@scene
def scene_pistol():
    """쌍권총: E를 세 번 쌓으면 궁극기."""
    _weapon_scene('pistol', 'pipe', 'stage2', 21, (('guard', 520), ('thrower', 760), ('hound', 940), ('drone', 640), ('guard', 1150)),
                  5.5, (20, 50, 80), hp=260)


@scene
def scene_chain():
    """사슬: 멀리서 끌어오고 묶는다."""
    _weapon_scene('chain', 'pipe', 'stage2', 22, (('hound', 520), ('guard', 700), ('thrower', 900), ('cart', -700)),
                  5.2, (120, 150, 180), hp=260)


@scene
def scene_gauntlet():
    """건틀릿: 주먹 연타와 돌진."""
    _weapon_scene('gauntlet', 'pipe', 'stage3', 23, (('knight', 420), ('hound', 640), ('eye', 820), ('wraith', -600), ('knight', -820), ('hound', 1000)),
                  5.2, (150, 180, 210), hp=420)


@scene
def scene_boss():
    """구역 2의 보스 크래셔: 등장씬 뒤 싸움."""
    import boss_intro
    import play_mode
    p = start_run('pipe', 'chain', zone='stage2', seed=31)
    boss_intro.seen.clear()
    set_gauge(70)
    play_mode._test_jump('boss')
    p.swap_weapon(0)
    seconds(2.8)                                 # 등장씬
    _skip_cards()
    seconds(6.0, bot('dodge', enhance_at=(60, 100, 140), keep_gauge=(45, 88)))


@scene
def scene_final():
    """탑 꼭대기: 헤이즈 심장을 쓰러뜨리고 탈출 화면까지."""
    import game_framework
    import play_mode
    import transition
    rd.R.skip = True                             # 아크를 쓰러뜨려 심장이 내려올 때까지는 찍지 않는다
    start_run('pipe', 'pistol', zone='stage3', seed=41)
    set_gauge(72)
    play_mode._test_jump('boss')
    _skip_cards()
    st = play_mode.stage
    each = bot('dodge', keep_gauge=(50, 85))
    for _ in range(3000):
        b = st.boss
        if b is not None and getattr(b, 'kind', '') == 'heart':
            break
        if b is not None and getattr(b, 'kind', '') == 'ark' and b.alive:
            b.hp = min(b.hp, 1)
        _skip_cards(2)
        tick(1, each)
    _skip_cards()
    tick(60, each)
    rd.R.skip = False
    transition.reveal()
    st.boss.hp = min(st.boss.hp, 420)
    for i in range(240):                         # 4초 싸운다
        _skip_cards(2)
        tick(1, each)
    if st.boss is not None and st.boss.alive:
        st.boss.hp = 1
    for i in range(900):                         # 쓰러뜨리고 출구로 걸어 탈출 화면(ending_mode)이 뜰 때까지
        if game_framework.stack[-1] is not play_mode:
            break
        _skip_cards(2)
        if not foes() and P() is not None:
            P().right = True
            tick(1)
        else:
            tick(1, each)
    seconds(3.6)
