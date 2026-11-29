"""적·보스는 PixelLab v6 그림만 그린다 (창 없이, G2 2026-11-29). 실행: python tests/test_enemy_art_v6.py

사용자: "몬스터 일부는 아직도 예전 에셋이 가끔 튀어나옴."
원인 둘:
1. 간수가 멈춰 서 있을 때(대기·추적 중 정지)와 그 자세로 쓰러질 때의 조각·두 동강·처형 실루엣이
   예전 정지 그림 sprites/unified/enemy_guard_idle.png를 그렸다. skin_guard.json의 대응표에
   'enemy_guard'만 있고 게임이 쓰는 이름 'enemy_guard_idle'(config 'sprite')이 빠져 있었다.
2. 헤이즈 심장 본체·손은 그리기 함수가 따로라, 처형·강타 실루엣·컷인이 쓰는 그림 고르기(weapon.enemy_frame)가
   일반 적 규칙으로 넘어가 config의 정지 그림 이름 'boss_ark_idle' = 아크 그림을 집었다.

v6 그림 = skin_*.json(PixelLab 그림을 게임에 넣는 도구가 쓴다)과 hero6.json에 등록된 세트.
예외 없음: 지금 모든 적·보스의 모든 동작에 v6 그림이 있다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')

import config  # noqa: E402
import sprites  # noqa: E402


def _v6(name):
    return name in sprites.SKIN_FRAMES or name in sprites.HERO6


def test_config_names_all_map_to_v6():
    """config.ENEMY_STATS의 정지 그림·동작 그림 이름은 모두 v6 세트로 바뀐다 (빠진 이름 = 예전 그림)."""
    bad = []
    for kind, s in config.ENEMY_STATS.items():
        names = [s.get('sprite')] + list(s.get('frames', {}).values())
        for name in names:
            if name and not _v6(sprites.resolve(name, 0)[0]):
                bad.append((kind, name))
    assert not bad, bad


def test_guard_standing_is_v6():
    name, n = sprites.resolve('enemy_guard_idle', 0)
    assert name == 'v6_guard_idle' and n == 1, (name, n)
    assert sprites.path(name, n) == 'sprites/unified/v6_guard_idle_1.png'


def test_heart_effect_frames_are_heart():
    """처형·강타 실루엣이 고르는 심장 그림은 심장 그림이다 (아크 그림이 아니다)."""
    import audit_enemy_art as audit
    import weapon
    room, p, floor = audit._world()
    core = audit._make('heart', room, p, floor)
    hand = audit._make('heart_hand', room, p, floor)
    for e in (core, hand):
        name, n = weapon.enemy_frame(e)
        assert name.startswith('heart_'), (type(e).__name__, name)
        assert _v6(sprites.resolve(name, n)[0])
    assert hand.face_dir == hand.side                 # 실루엣도 그림처럼 손 쪽을 본다 (왼손은 뒤집힌 그림)


def test_audit_finds_no_old_art():
    """모든 적·보스를 상태 조합 수천 개로 그려 보고 부른 그림이 모두 v6인지 (그리기·쓰러짐·조각·두 동강·실루엣)."""
    import audit_enemy_art as audit
    out, hits, _names = audit.old_uses(samples=800)
    assert len(hits) >= 16, sorted(hits)              # 일반 11종 + 보스 넷(심장 손 따로)
    assert not out, [(k, r, s[:3]) for k, r, s in out]


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    failed = 0
    for t in tests:
        try:
            t()
            print('통과', t.__name__)
        except AssertionError as ex:
            failed += 1
            print('실패', t.__name__, ex)
    if failed:
        sys.exit(1)
    print(f'{len(tests)}개 통과')
