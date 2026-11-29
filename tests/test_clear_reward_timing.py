"""W-E 1 (2026-11-29 사용자): 방의 마지막 적을 쓰러뜨리면 공격 동작이 나가는 도중에 증강 선택 창이 떴다.
창 없이: python tests/test_clear_reward_timing.py

- 방이 '정리됨'으로 바뀌는 판정(문 열림·클리어 기록)은 마지막 적이 쓰러진 프레임에 바로 난다.
- 보상(증강 창)은 그 프레임에 주지 않는다. 마지막 적의 죽는 연출(쓰러진 몸이 흩어짐·두 동강·조각·처형)과
  주인공의 공격 동작·슬로 모션이 모두 끝난 뒤 REWARD_GAP초를 더 기다렸다가 준다.
- 연출이 끝나지 않아도 REWARD_MAX_WAIT초가 지나면 준다 (창이 영영 안 뜨는 일이 없다).
- 보상을 기다리는 동안 출구로 나가면 그 자리에서 보상을 준다 (보상을 잃지 않는다).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)

import config  # noqa: E402
import effects  # noqa: E402
import game_world  # noqa: E402
import test_stage as ts  # noqa: E402

DT = 1 / 60


def alive():
    return [e for e in game_world.world[game_world.LAYER_ENEMY] if e.alive]


def step(stage, frames):
    for _ in range(frames):
        game_world.update(DT)
        stage.update()


def reward_room(seed_range=range(1, 12)):
    """보상이 있는 전투방(남은 물결은 지운다)에 들어간 (stage, player, 열린 카드 목록)."""
    for seed in seed_range:
        stage, p = ts.make_stage(seed=seed)
        got = []
        stage.on_mutation = got.append
        for c in sorted(stage.layout):
            if stage.type_of(c) == 'combat' and stage.reward_of(c):
                stage.enter_room(c)
                if alive():
                    stage.waves, stage.wave_timer = [], None            # 지금 서 있는 적이 마지막 물결이다
                    stage.rewards[c] = 'mutation'                       # 카드 창이 열리는 보상으로 고정
                    e = alive()[0]
                    p.x, p.y = e.x, e.y + 4                             # 문 앞이 아닌 적이 선 바닥 (문을 지나면 보상을 바로 준다)
                    p.invuln_left = 99.0
                    return stage, p, got
    raise AssertionError('보상이 있는 한 물결 전투방을 찾지 못했다')


def kill_all():
    for e in alive():
        e.take_damage(10 ** 9)


def test_room_opens_at_once_but_cards_wait_for_the_death_drama():
    stage, p, got = reward_room()
    p.gauge.value = 60.0
    p.gauge.zone = p.gauge._zone_of(60.0)
    kill_all()
    stage.update()
    assert not stage.room.locked and stage.coord in stage.cleared      # 문은 바로 열린다
    assert got == []                                                   # 마지막 적이 쓰러진 프레임에는 창이 없다
    corpses = [o for o in game_world.world[game_world.LAYER_EFFECT] if type(o).__name__ == 'Corpse']
    frames = 0
    while not got and frames < 600:
        step(stage, 1)
        frames += 1
    assert got, '보상 창이 끝내 열리지 않았다'
    waited = frames / 60
    if corpses:                                                        # 쓰러진 몸이 흩어진 뒤 + 틈
        assert waited >= config.CORPSE_TIME + config.REWARD_GAP - 0.05, waited
    else:
        assert waited >= config.REWARD_GAP - 0.02, waited
    assert waited <= config.REWARD_MAX_WAIT + 0.05, waited


def test_cards_wait_while_the_player_is_still_swinging():
    stage, p, got = reward_room()
    kill_all()
    stage.update()
    for _ in range(int((config.REWARD_MAX_WAIT - 0.4) * 60)):          # 공격 자세가 계속 남아 있다 (연타 중)
        p.swing_left = 0.3
        step(stage, 1)
    assert got == []
    step(stage, 60)                                                    # 손을 놓으면 (또는 최대 대기에 닿으면) 뜬다
    assert got


def test_cards_never_wait_forever():
    stage, p, got = reward_room()
    kill_all()
    stage.update()
    for _ in range(int(config.REWARD_MAX_WAIT * 60) + 5):
        effects.request_slow_motion(1.0, 0.3)                          # 슬로 모션이 끝나지 않는 이상한 경우에도
        step(stage, 1)
    assert got


def test_leaving_the_room_while_waiting_still_gives_the_reward():
    stage, p, got = reward_room()
    kill_all()
    stage.update()
    assert got == [] and stage.pending_reward is not None
    stage.leave_pending()                                              # 출구를 지나는 순간 (play 흐름에서는 update가 부른다)
    assert got and stage.pending_reward is None


def test_entering_another_room_flushes_a_pending_reward():
    stage, p, got = reward_room()
    here = stage.coord
    kill_all()
    stage.update()
    other = next(c for c in stage.layout if c != here)
    stage.enter_room(other)                                            # 바로가기·되돌리기로 방을 옮겨도 보상은 남지 않고 주어진다
    assert got and stage.pending_reward is None


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t()
    print(f'{len(tests)}개 통과')
