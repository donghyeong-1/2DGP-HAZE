"""전투 진행 모드. 방을 불러오고 플레이어·UI를 world에 넣어 갱신한다."""
from pico2d import (SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_F1, SDLK_F3, SDLK_F4, SDLK_F5, SDLK_F6, SDLK_F7, SDLK_F8,
                    SDLK_F2, SDLK_F9, SDLK_F10, SDLK_h, clear_canvas, get_events, hide_cursor, show_cursor, update_canvas)

import assets
import camera
import config
import effects
import game_framework
import game_world
import light
import options
from player import Player
from stage import Stage
from ui import GameUI

room = None
player = None
stage = None
clear_notice = 0.0  # "방 클리어" 안내를 보여 줄 남은 시간
clear_title = '방 클리어'   # 그 안내의 큰 글 (O3-fix: 최종 보스는 다른 한 줄)
clear_hint = None   # 그 아래 작은 글. None이면 ui가 정한다(처음 하는 사람에게만 '열린 문으로 이동하세요')
final_notice_wait = False   # 최종 보스가 쓰러지는 장면이 끝나면 안내를 띄운다
# O3-fix: 최종 보스 방은 문이 없다. 쓰러지는 장면이 끝나면 이 한 줄 뒤 저절로 엔딩(탈출 화면)으로 간다 (글 검토 전 초안)
FINAL_CLEAR_TITLE = '최종 보스 처치'
FINAL_CLEAR_HINT = '탑을 빠져나갑니다'
message = ''        # 아이템 획득·구매 실패 같은 짧은 안내
message_time = 0.0
TEST_KEYS = {SDLK_F6: 'stage1', SDLK_F7: 'stage2', SDLK_F8: 'stage3', SDLK_F9: 'boss',
             SDLK_F10: 'final'}   # 디버그 모드 바로가기 (T4: F10 최종 보스 N-00)
drill_on_enter = False    # T4: 들어가자마자 연습장에서 조작 익히기를 시작한다 (타이틀의 '조작 익히기'·처음 권유에서 '예')


def enter():
    global room, player, stage, clear_notice, message_time, clear_title, clear_hint, final_notice_wait
    message_time = 0.0
    clear_title, clear_hint, final_notice_wait = '방 클리어', None, False
    hide_cursor()  # 화면의 조준점(십자)을 대신 쓴다
    game_world.clear()
    effects.reset()
    import postfx
    postfx.clear()                                   # U1-3: 지난 판(오버로드 직후 포기 등)의 화면 연출을 새 판에 남기지 않는다
    import drama
    drama.reset()
    clear_notice = 0.0
    import drill
    drill.stop()                                     # T4: 지난 조작 익히기는 새 화면으로 넘어오지 않는다
    import meta
    meta.ensure_loaded()
    lost = meta.settle_abandoned() or meta.lost_notice    # W1: 원형의 검을 들고 나간 판을 포기했다(은신처로·타이틀로·게임 끔) -> 잃는다
    meta.lost_notice = False
    player = Player(0, 0, None)
    meta.apply_to_player(player)                      # 은신처 영구 강화와 맡겨 둔 물건 (새 판 시작)
    if options.test_mode and options.relic_slot is not None:   # T4: 타이틀의 설정에서 고른 '원형의 검 쓰기' (저장하지 않는다)
        meta.lend_relic(player, options.relic_slot)
    options.relic_slot = None
    player.gauge.listeners.append(_on_gauge_event)
    player.gauge.change_listeners.append(_on_gauge_change)
    import gauge_orbs
    gauge_orbs.attach(player)                         # W-E: 타격·처치 게이지는 적에게서 날아오는 구슬이 닿을 때 오른다
    stage = Stage(player, name='hideout')             # 판은 은신처에서 시작한다 (출발 문 -> 스테이지 1)
    stage.on_clear = _on_room_cleared
    stage.on_message = _show_message
    stage.on_pickup = _on_pickup
    stage.on_mutation = _on_mutation
    stage.on_npc = _on_npc
    stage.on_practice = _on_practice
    stage.start()
    room = stage.room
    game_world.add_object(player, game_world.LAYER_PLAYER)
    from atmosphere import Atmosphere
    from ambience import Ambience
    game_world.add_object(Atmosphere(player, stage), game_world.LAYER_UI)   # 구간 색·비네트·안개 (HUD보다 먼저 = 아래)
    game_world.add_object(Ambience(stage), game_world.LAYER_UI)             # 구역 환경음 (그림 없음)
    from tutorial import Tutorial
    game_world.add_object(GameUI(player, stage), game_world.LAYER_UI)
    from offscreen import OffscreenMarkers
    game_world.add_object(OffscreenMarkers(player, stage), game_world.LAYER_UI)  # 화면 밖 적 화살표 (큰 방·남은 적이 적을 때)
    from practice import PracticeHud
    game_world.add_object(PracticeHud(stage), game_world.LAYER_UI)          # 연습장 초당 피해 (연습장에서만 그린다)
    game_world.add_object(Tutorial(player, stage), game_world.LAYER_UI)     # 처음 안내판 (HUD 위에)
    from zone_card import ZoneCard
    card = ZoneCard(stage)
    game_world.add_object(card, game_world.LAYER_UI)                        # 구역 제목 카드 (Codex T33, 맨 위)
    from boss_intro import BossIntro
    game_world.add_object(BossIntro(stage, player, card), game_world.LAYER_UI)   # v8 보스 등장씬·보스 한 줄 대사 (카드 위)
    assets.play_music(music_for(stage))
    if lost:
        _show_message(LOST_NOTICE)
    global drill_on_enter
    if drill_on_enter:
        drill_on_enter = False
        start_drill()


def start_drill():
    """T4 조작 익히기: 연습장으로 가서(이미 있으면 그대로) 적·증강을 치우고 허수아비를 다시 세운 뒤 시작한다."""
    import drill
    import practice
    if stage.name != 'practice':
        _go_stage('practice')
    practice.reset(stage)
    practice.clear_augments(player)
    d = drill.start(player, stage)
    game_world.add_object(d, game_world.LAYER_UI)
    return d


LOST_NOTICE = '잃은 무기: 원형의 검 (판을 포기했습니다)'    # W1 초안 (글 검토 전. 이름 뒤에 받침 따라 바뀌는 조사를 붙이지 않는다)


def _begin_run():
    """판이 시작된다 (은신처를 떠남): 원형의 검을 들고 있으면 저장에 적어 둔다 (W1, 죽거나 포기하면 잃는다)."""
    import meta
    meta.begin_run(player)


def music_for(stage):
    """지금 방에 맞는 곡: 은신처 곡, 살아 있는 보스가 있으면 보스 곡(보스마다 MUSIC, 기본 'boss'),
    적이 남아 방이 잠겨 있으면 전투곡(v7), 아니면 스테이지 탐험곡. 보스 등장씬의 정적 동안은 None(곡 없음)."""
    name = getattr(stage, 'name', '')
    if name in ('hideout', 'practice'):
        return 'hideout'
    import boss_intro
    if boss_intro.music_held(stage):           # O2-1: 보스 등장씬의 정적 (이름 띠가 뜰 때 보스 곡)
        return None
    if player is not None and getattr(player, 'state', '') == 'DEAD':
        assets.music_dip(0.3, hold=0.2, release=0.8)   # Z1: 주인공이 쓰러지는 동안 음악이 가라앉는다 (사망 화면까지)
    boss = stage.boss
    own = _own_boss_music(boss)                # Z1: N-00 원형은 페이즈마다 다른 판, 쓰러지면 끝 곡(한 번만)
    if own is not None:
        return own
    if boss is not None and boss.alive:
        return getattr(boss, 'MUSIC', 'boss')
    room_ = getattr(stage, 'room', None)
    if room_ is not None and getattr(room_, 'locked', False):
        return 'combat'
    return STAGE_MUSIC.get(name, 'explore')


STAGE_MUSIC = {'stage1': 'explore', 'stage2': 'factory', 'stage3': 'tower'}   # 11/21 퀄리티 계획 2-3


def _own_boss_music(boss):
    """보스가 페이즈별 판(MUSIC_PHASES)과 끝 곡(MUSIC_END)을 가졌으면 그 이름 (Z1, N-00 원형). 아니면 None.
    config.ORIGIN_MUSIC이 False거나 파일이 없으면 None (예전처럼 MUSIC = 아크 곡)."""
    phases = getattr(boss, 'MUSIC_PHASES', None)
    if not phases or not getattr(config, 'ORIGIN_MUSIC', True):
        return None
    if boss.alive:
        name = phases[max(0, min(len(phases) - 1, getattr(boss, 'phase', 1) - 1))]
    else:
        name = getattr(boss, 'MUSIC_END', None)
    return name if name and assets.music_path(name) else None


def _on_npc(npc):
    """은신처 NPC 앞에서 F: 그 NPC의 창을 연다. 연습장 표지판이면 연습장으로."""
    if npc.kind == 'practice':
        _go_stage('practice')
        return
    import npc_mode
    npc_mode.kind = npc.kind
    npc_mode.player = player
    game_framework.push_mode(npc_mode)


def draw_frozen():
    """멈춘 게임 화면 (NPC 창이 아래에 깐다)."""
    game_world.render(_apply_shake)
    assets.draw_offset = (0, 0)


def _show_message(text):
    global message, message_time
    message, message_time = text, 2.5
    assets.play_sound('pickup')


def _on_mutation(choices):
    """변이 보상 방을 깼다: 셋 중 하나를 고르는 카드 창을 위에 쌓는다."""
    import mutation_mode
    mutation_mode.setup(player, choices)
    game_framework.push_mode(mutation_mode)


def _on_pickup(item_id, text):
    """아이템을 얻었다: 화면 아래 이름·효과 띠."""
    assets.play_sound('pickup')
    for obj in game_world.world[game_world.LAYER_UI]:
        if hasattr(obj, 'show_pickup'):
            obj.show_pickup(item_id, text)


def _on_room_cleared(stage_):
    global clear_notice, clear_title, clear_hint, final_notice_wait
    clear_title, clear_hint = '방 클리어', None
    if getattr(stage_, 'final_scene_left', lambda: 0.0)() > 0:                  # O3-fix: 최종 보스의 마지막 말·몸이 사라지는 장면 위에 일반 안내를 겹치지 않는다
        clear_notice, final_notice_wait = 0.0, True
    else:
        clear_notice = 3.0
    import drama
    assets.play_sound('kill_last')                     # 방의 마지막 적: 깊은 일격 + 종소리 (11/21)
    effects.request_hit_stop(drama.LAST_KILL_STOP)     # 그 순간 잠깐 멈춘다
    effects.add_trauma(0.2)
    boss = getattr(stage_, 'boss', None)
    effects.request_slow_motion(*(config.SLOW_BOSS if boss is not None and not boss.alive else config.SLOW_CLEAR))


# 게이지 변화 중 화면에 글자로 보여 줄 것들 (시간 경과는 너무 잦아서 뺀다)
_FLOAT_REASONS = {'hit', 'kill', 'damaged', 'enhance'}


def _on_gauge_change(delta, reason):
    if reason in config.ORB_REASONS and player.gauge.orb_spawner is not None:
        return                                     # W-E: 구슬로 오는 몫은 묶음의 마지막 구슬이 합계를 띄운다 (src/gauge_orbs.py)
    if reason in _FLOAT_REASONS and delta != 0:
        color = (130, 235, 225) if delta > 0 else (240, 110, 120)
        import drama
        drama.gauge_number(player.x, player.y + config.PLAYER_HB_H + 40, delta, color)   # v7: 피해 숫자와 같은 글꼴


def _on_gauge_event(name, gauge):
    if name == 'overload':
        assets.play_sound('overload')


def exit():
    assets.set_music_duck(1.0)                     # 다른 화면으로 가면 음악 크기를 되돌린다
    game_world.clear()
    show_cursor()


def pause():
    show_cursor()
    if player is not None:
        player.release_inputs()                    # 다른 화면이 뜬다: 누르고 있던 키를 뗀 것으로 (떼는 신호가 그 화면으로 간다)


def resume():
    hide_cursor()
    if player is not None:
        player.sync_inputs()                       # 돌아왔다: 실제로 눌려 있는 키만 다시 누른 것으로


def handle_events():
    import pause_mode
    import boss_intro
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif boss_intro.freezing and boss_intro.filter_event(event) != 'pass':   # v8 보스 등장씬: Enter·Space로 넘긴다
            if boss_intro.filter_event(event) == 'advance':
                for obj in game_world.world[game_world.LAYER_UI]:
                    if isinstance(obj, boss_intro.BossIntro):
                        obj.advance()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            game_framework.push_mode(pause_mode)
        elif event.type == SDL_KEYDOWN and event.key == SDLK_F2 and _drill_running():
            import drill
            drill.current.skip()                          # T4 조작 익히기 건너뛰기 (F2는 키 설정에 넣을 수 없는 키)
        elif event.type == SDL_KEYDOWN and event.key in TEST_KEYS and options.test_mode:
            _test_jump(TEST_KEYS[event.key])              # v7 테스트 모드 바로가기
        elif event.type == SDL_KEYDOWN and event.key == SDLK_F1:
            config.DEBUG = not config.DEBUG
        elif event.type == SDL_KEYDOWN and config.DEBUG and event.key == SDLK_F3:
            player.gauge.add(10, 'debug')
        elif event.type == SDL_KEYDOWN and config.DEBUG and event.key == SDLK_F4:
            player.gauge.add(-10, 'debug')
        elif event.type == SDL_KEYDOWN and config.DEBUG and event.key == SDLK_h:
            player.take_hit(10, source='debug')
        elif event.type == SDL_KEYDOWN and config.DEBUG and event.key == SDLK_F5:
            stage.cleared.discard(stage.coord)  # 현재 방을 처음 상태로 다시 시작한다
            stage.enter_room(stage.coord)
        else:
            player.handle_event(event)


WARM_FROZEN_MS = 8.0     # X1: 등장씬처럼 세계가 멈춘 동안 한 프레임에 미리 읽기에 쓰는 시간 (화면이 거의 멈춰 있어 넉넉히)
WARM_JOB_MS = 9.0        # X1: 싸우는 중에는 이 프레임에 남은 시간이 한 건(테두리 판 한 장 4~9ms)보다 넉넉할 때만 읽는다
WARM_MARGIN_MS = 2.0
_frame_t0 = [None]


def _warm_spare():
    """X1: 프레임 끝(그린 뒤, 화면에 내기 전)에 남는 시간으로 보스 그림·빛·곡을 미리 읽는다 (boss_warm, assets.tick_warm).
    등장씬으로 세계가 멈춘 동안은 이웃 방 구운 그림(room.preload_step, 평소 stage.update가 부른다)도 읽는다: 예전에는 멈춘 동안
    쌓였다가 싸움이 시작되는 두 프레임에 26~30ms씩 읽었다."""
    import time
    import boss_intro
    import zone_card
    if boss_intro.freezing or zone_card.freezing:
        if boss_intro.camera_moving():
            return
        import room as room_mod
        room_mod.preload_step()
        if assets.warm_left():
            assets.tick_warm(WARM_FROZEN_MS)
        return
    if not assets.warm_left():
        return
    t0 = _frame_t0[0]
    if t0 is None:
        return
    spare = game_framework.TARGET_FRAME * 1000 - WARM_MARGIN_MS - (time.perf_counter() - t0) * 1000
    if spare > WARM_JOB_MS:
        assets.tick_warm(spare, WARM_JOB_MS)


def update():
    global clear_notice, room, message_time, stage, final_notice_wait, clear_title, clear_hint
    import time
    _frame_t0[0] = time.perf_counter()
    dt = game_framework.frame_time
    import cut_in
    if cut_in.running():                         # O1 실루엣 컷인: 실제 시간으로 그것만 돌고 세계는 멈춘다 (흔들림·대사도 그 뒤에)
        cut_in.update(dt)
        return
    effects.tick_shake(dt)
    if effects.tick_hit_stop(dt):  # 명중한 순간 화면이 잠깐 멈춘다
        return
    import zone_card
    import boss_intro
    if zone_card.freezing or boss_intro.freezing:   # 보스 등장씬·등장 카드 동안은 그것만 움직이고 싸움은 멈춘다 (Codex T34, v8)
        for obj in game_world.world[game_world.LAYER_UI]:
            if isinstance(obj, (zone_card.ZoneCard, boss_intro.BossIntro)):
                obj.update(dt)
        if player is not None and hasattr(player, 'fade_trails'):
            player.fade_trails(dt)                   # X1: 멈춘 동안에도 대시 잔상·검 잔상은 수명대로 사라진다 (얼어붙지 않게)
        if boss_intro.effects_live():                # O2-2 크래셔 착지: 멈춘 동안에도 착지 이펙트(먼지·충격)는 돈다 (슬로모션 포함)
            scale = effects.time_scale()
            effects.tick_slow_motion(dt)
            light.update(dt * scale)                 # L2: 착지의 번쩍임도 같이 잦아든다
            for obj in list(game_world.world[game_world.LAYER_EFFECT]):
                if type(obj).__module__ == 'effects':
                    obj.update(dt * scale)
        assets.play_music(music_for(stage))      # 멈춘 동안에도: 이름 띠가 열리면 보스 곡 (O2-1)
        return
    scale = effects.time_scale()   # 슬로 모션: 게임 시간만 느려지고, 슬로 모션 자체는 실제 시간으로 줄어든다
    effects.tick_slow_motion(dt)
    dt *= scale
    clear_notice = max(0.0, clear_notice - dt)
    message_time = max(0.0, message_time - dt)
    if final_notice_wait and stage.final_scene_left() <= 0:    # O3-fix: 쓰러지는 장면이 끝났다 -> 최종 보스용 한 줄 (그 뒤 엔딩)
        final_notice_wait = False
        clear_notice, clear_title, clear_hint = 3.0, FINAL_CLEAR_TITLE, FINAL_CLEAR_HINT
    light.update(dt)                             # L2 움직이는 빛: 게임 시간으로 잦아든다 (타격 멈춤·컷인 동안 멈추고 느린 동작에 맞춘다)
    game_world.update(dt)
    stage.update(dt)                             # F2 1-7: 세계와 같은 게임 시간 (보상 대기는 느려진 죽는 연출에 맞춘다)
    room = stage.room
    import drill
    if drill.current is not None and drill.current.want_exit:   # T4: 조작 익히기를 마쳤거나 건너뛰었다 -> 은신처를 새로 (저장된 무기 그대로)
        drill.stop()
        import sys
        game_framework.change_mode(sys.modules[__name__])
        return
    assets.play_music(music_for(stage))
    import boss_intro
    camera.update(player, room, dt, boss_intro.bark_box(room))        # O4: 보스의 한 줄 대사 동안 말하는 보스를 화면 안으로
    if room.locked:
        clear_notice = 0.0  # 새 방에 들어오면 이전 방의 클리어 안내를 지운다
    if stage.name not in ('hideout', 'practice'):  # 은신처·연습장에서는 게이지가 줄지 않는다 (안전한 곳)
        player.gauge.tick(dt, room.is_high_haze)
    else:
        player.gauge.age_orbs(dt)                  # F2 1-12: 그래도 사라진 구슬의 양은 늦어도 ORB_MAX_AGE 뒤에 들어온다
    player.tick_run_clock(dt, stage.name)        # 판 기록의 시간 (은신처 제외)
    import drama
    drama.tick(dt, player)                       # 구간 번쩍임이 줄고, 체력이 낮거나 위험 구간이면 심장이 뛴다
    assets.set_music_duck(drama.music_duck(player.gauge.zone))   # 페이드 구간은 음악이 먹먹하게
    if stage.finished:
        import stage as stage_mod
        if stage.name == 'hideout':
            _begin_run()                                 # W1: 출발 문을 지났다
        nxt = stage_mod.next_stage(stage)              # 다음 구역 (체력·게이지·아이템·무기·조각은 그대로)
        if nxt is None:                                  # 마지막 구역(탑)을 끝냈다: 탈출
            import ending_mode
            ending_mode.result = 'clear'
            game_framework.change_mode(ending_mode)
            return
        stage = nxt
        room = stage.room
        import postfx
        postfx.clear()                                   # U1-3: 구역이 바뀌면 화면 연출을 끈다
        for obj in game_world.world[game_world.LAYER_UI]:
            if hasattr(obj, 'stage'):
                obj.stage = stage
        return
    if player.state == 'DEAD' and player.dead_time >= config.DEATH_SCREEN_DELAY:   # 쓰러지는 동작을 보여 준 뒤 사망 화면으로
        import ending_mode
        ending_mode.result = 'dead'
        game_framework.change_mode(ending_mode)


def _drill_running():
    import drill
    return drill.current is not None


def _on_practice():
    """연습장에서 F: 연습 메뉴. 조작 익히기 중이면 메뉴 대신 진열대에서 줍는다 (T4)."""
    if _drill_running():
        import drill
        drill.current.on_interact()
        return
    import practice_mode
    practice_mode.stage, practice_mode.player = stage, player
    game_framework.push_mode(practice_mode)


def _go_stage(name):
    """같은 플레이어로 name 구역의 시작 방을 연다 (연습장, 테스트 모드 바로가기)."""
    global stage, room
    import stage as stage_mod
    stage = stage_mod.jump_to(stage, name)
    if name != 'practice':
        _begin_run()                             # W1: 테스트 모드 바로가기도 판의 시작
    import postfx
    postfx.clear()                               # U1-3
    player.no_death = name == 'practice'         # 연습장: 불러낸 적에게 맞아도 쓰러지지 않는다
    room = stage.room
    for obj in game_world.world[game_world.LAYER_UI]:
        if hasattr(obj, 'stage'):
            obj.stage = stage
    camera.snap(player, stage.room)
    assets.play_music(music_for(stage))


def _test_jump(target):
    """디버그 모드: 'stage1'~'stage3'이면 그 구역 시작 방, 'boss'면 지금 구역의 보스·관문 방으로,
    'final'이면 탑 꼭대기 방의 최종 보스 N-00 앞으로 (T4: 아크는 건너뛴다)."""
    global stage, room
    import stage as stage_mod
    if target == 'final':
        if stage.name != 'stage3':
            stage = stage_mod.jump_to(stage, 'stage3')
            player.no_death = False
            _begin_run()
        coord = stage_mod.boss_room(stage)
        if coord is None:
            return
        stage.cleared.discard(coord)
        stage.enter_room(coord, 'L')
        _summon_origin()
    elif target == 'boss':
        coord = stage_mod.boss_room(stage)
        if coord is None:
            return
        stage.enter_room(coord, 'L')
    else:
        stage = stage_mod.jump_to(stage, target)
        player.no_death = False                  # W3: 연습장에서 바로 건너왔으면 연습장의 '쓰러지지 않음'을 풀어 둔다
        _begin_run()                             # W1
    import postfx
    postfx.clear()                               # U1-3
    room = stage.room
    for obj in game_world.world[game_world.LAYER_UI]:
        if hasattr(obj, 'stage'):
            obj.stage = stage
    camera.snap(player, stage.room)
    assets.play_music(music_for(stage))


def _summon_origin():
    """F10: 탑 꼭대기 방의 아크를 치우고 N-00 원형을 내려보낸다 (내려오기·등장씬은 평소대로)."""
    import origin
    for obj in list(game_world.world[game_world.LAYER_ENEMY]):
        if getattr(obj, 'kind', None) in ('ark', 'origin'):
            game_world.remove_object(obj)
    stage.boss = origin.spawn(stage.room, player)
    stage.room.locked = True


def draw():
    import postfx
    import cut_in
    clear_canvas()
    if cut_in.covers():                            # X1: 컷인이 화면을 다 덮는 동안은 그것만 (세계·HUD는 보이지 않는다)
        assets.draw_offset = (0, 0)
        cut_in.current().draw()
    else:
        postfx.begin()                             # 연출 중이면 세계 층을 그림판에 그린다 (당김·블러·왜곡, 11/24)
        game_world.render(_apply_shake)
        postfx.end()                               # UI 층이 없을 때를 대비 (이미 끝냈으면 아무 일도 없다)
    assets.draw_offset = (0, 0)
    import transition
    transition.draw()                              # 화면 전환 점묘 (계획 4-3, 가장 위)
    _warm_spare()                                  # X1: 남는 시간에 보스 그림을 미리 읽는다
    update_canvas()


def _apply_shake(layer):
    """세계 레이어에는 카메라 이동과 화면 흔들림을 걸고 UI는 제자리에 둔다. 둘 다 정수 픽셀이다."""
    if layer == game_world.LAYER_ENEMY and room is not None:
        room.draw_foreground()                     # 전경 실루엣: 타일 위, 적·보스·주인공 아래 (캐릭터가 가장 위, 11/22)
    if layer == game_world.LAYER_UI:
        import postfx
        w = getattr(player, 'weapon', None)
        if w is not None and hasattr(w, 'draw_over'):  # W3 검 비·검 감옥: 이펙트 층 다음, 세계 좌표 그대로 (섬광 위)
            w.draw_over()
        postfx.end()                               # 세계 층까지만 왜곡한다: UI는 화면에 그대로
        if player is not None:                     # X4: 머리 위 차징 바는 세계 층 맨 위(이펙트 다음, UI 아래)에 카메라 좌표로
            import charge
            sx, sy = effects.shake_offset()
            cx, cy = camera.offset()
            assets.draw_offset = (cx + sx, cy + sy)
            charge.draw(player)
    if layer < game_world.LAYER_UI:
        sx, sy = effects.shake_offset()
        cx, cy = camera.offset()
        assets.draw_offset = (cx + sx, cy + sy)
        light.draw_world(layer, room, player)      # L2 움직이는 빛 (적 층 앞)
    else:
        assets.draw_offset = (0, 0)
