"""W2 (2026-12-10) 실제 게임 흐름의 프레임 순서로 원형의 검의 모든 동작과 다섯 무기의 궁극기를 그려 본다. python tests/test_w2_frames.py

사용자 (12/10) "원형의 검 현재 궁극기 사용시 게임이 꺼진다": 시전 정지 동안 update 없이 draw만 불려 _start 전 속성을 읽다가 죽었다.
창 없는 테스트는 그리기를 거치지 않아 못 잡았다. 여기서는 보이지 않는 그림판(SDL dummy + 소프트웨어 렌더러)에 play_mode.draw 전체를
그리고, 한 프레임을 입력 -> draw -> update -> draw로 돈다 (tools/frame_check.py, 촬영 도구 tools/shoot_w2.py와 같은 장면).
정지(hit stop)는 지우지 않는다. 한 장면이라도 예외가 나면 실패. 동작이 실제로 나갔는지(피해가 들어갔는지)도 본다.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

import frame_check as fc  # noqa: E402


def _run(scenes):
    bad = []
    for name, scene in scenes:
        r = fc.Runner(thin=True)
        t = time.time()
        ok = scene(r)                      # 예외가 나면 그대로 실패 (게임이 꺼지는 것과 같다)
        print(f'  {name}: 그림 {r.draws}장, {time.time() - t:.1f}초', '' if ok else '(동작이 안 나감)')
        assert r.draws > 30, name
        if not ok:
            bad.append(name)
    assert not bad, bad


def test_reproduces_the_old_crash():
    """고치기 전 모양(클래스 기본값·started 막이 없음)이면 이 흐름에서 실제로 죽는다: 하네스가 그 순서를 거친다는 증거."""
    import blades
    saved = blades.BladesUlt.great_y, blades.BladesUlt.draw
    del blades.BladesUlt.great_y

    def old_draw(self):
        if self.great_y is None:
            return
    blades.BladesUlt.draw = old_draw
    try:
        fc.scene_ult(1)(fc.Runner())
    except AttributeError as e:
        assert 'great_y' in str(e)
    else:
        raise AssertionError('예전 모양인데 죽지 않았다: 시전 정지 동안 draw를 거치지 않는다')
    finally:
        blades.BladesUlt.great_y, blades.BladesUlt.draw = saved


def test_every_blades_move_survives_real_frame_order():
    _run(fc.BLADES_SCENES)


def test_every_blades_move_with_all_12_mutations_survives():
    """증강 12개(박힌 검·돌아오는 검·맴도는 검, 진화 셋 포함)를 모두 든 채로 같은 장면들 (진화가 부르는 검 비·부채 베기·검 감옥이 그리기를 거친다)."""
    ids = fc.blade_mutations()
    assert len(ids) == 14, ids                     # W2 12개 + W3 검 거두기·검 장막
    fc.GIVE[:] = ids
    try:
        _run([(n, s) for n, s in fc.BLADES_SCENES if n in ('combo', 'enh1', 'charge', 'air', 'plunge', 'dash', 'exec', 'swap', 'ult1', 'ult_room', 'ult_death')])
    finally:
        fc.GIVE[:] = []


def test_ult_name_is_not_covered_by_the_gauge_number():
    """궁극기를 쓴 E의 게이지 숫자(-25%)가 머리 위에서 솟아 기술 이름 글자('진홍 심판')와 겹쳤다 (실제 창 W2_frames_all.png).
    궁극기가 시작되면 머리 위 게이지 숫자는 지운다 (모든 무기 같은 Ultimate.__init__)."""
    import drama
    import game_world
    import play_mode
    for w in ('blades', 'pipe'):
        seen = set()

        def on_draw(r):
            p = play_mode.player
            if p is not None and p.active_ult is not None:
                seen.update(o.text for o in game_world.world[game_world.LAYER_EFFECT]
                            if isinstance(o, drama.DamageNumber) and o.size == 'tiny')
        assert (fc.scene_ult(1) if w == 'blades' else fc.scene_ult(1, w))(fc.Runner(thin=True, on_draw=on_draw)), w
        assert not seen, (w, seen)


def test_other_weapon_ultimates_survive_real_frame_order():
    _run(fc.OTHER_ULTS)


if __name__ == '__main__':
    fc.open_headless()
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    for name, fn in tests:
        fn()
        print('통과', name)
    print(f'모두 통과 ({len(tests)}개)')
