"""W1 (2026-12-10) N-00이 쓰러진 자리에 남는 검 여섯 자루 (원형의 검).

사용자 (2026-12-09): "최종보스 죽이면 해당 무기 들고 갈 수 있다. 대신에 죽거나 하면 잃음"
- N-00이 쓰러지는 순간 N-00의 검 여섯이 흩어지지 않고 몸 위 한 점으로 모여, 천천히 도는 고리로 떠 있다.
- 주인공이 다가가 상호작용 키를 누르면 고르기 창(relic_mode: 가져갑니다 / 두고 떠납니다). 시간이 지나도 저절로 넘어가지 않는다.
- 고를 때까지 N-00의 쓰러지는 장면이 끝나지 않은 것으로 본다(Origin.death_scene_left): 최종 안내·엔딩이 기다린다.
- 가져가면 검이 차례로 주인공에게 날아들어 사라지고 영구 저장에 남는다(meta.take_relic). 두고 떠나면 검이 결정으로 부서진다.
- 이미 가지고 있으면 남지 않는다(wanted).
그림은 N-00의 검(origin_blade_00~15) 그대로: 쓰러진 보스의 무기라는 것이 보이게. 실행 중 회전·확대 없음(16방향 그림을 고른다).
"""
import math

import assets
import effects
import game_world
import meta
import sprites

ENABLED = True            # 끄면 N-00 뒤에 검이 남지 않는다 (봇 시뮬레이션·예전 흐름 비교용)
GATHER = 1.1              # 흩어진 검이 고리 자리로 모이는 시간 (초). 이 뒤부터 고를 수 있다
RING_R = 74               # 고리 반지름 (px, 세로는 0.5배: 비스듬히 본 고리)
SPIN = 28.0               # 도는 빠르기 (도/초)
LIFT = 170                # 바닥에서 고리 가운데까지 (px)
REACH = (150, 260)        # 상호작용 거리 (가로, 세로 px)
TAKE_FLY = 0.42           # 가져갈 때 검 하나가 주인공에게 날아드는 시간
TAKE_GAP = 0.07           # 그 사이 간격 (여섯이 차례로)
NAME = '원형의 검'


def wanted(player):
    """N-00이 쓰러질 때 검을 남기는가: 아직 갖지 않았고 주인공이 살아 있다."""
    return ENABLED and player is not None and getattr(player, 'state', '') != 'DEAD' and not meta.owns_relic()


def drop(boss):
    """N-00의 검 자리에서 시작하는 Relic을 world에 넣고 돌려준다."""
    floor = getattr(boss, 'floor_y', boss.y)
    starts = [(b.x, b.y) for b in getattr(boss, 'blades', [])] or None
    r = Relic(boss.x, floor, owner=boss.player, starts=starts)
    game_world.add_object(r, game_world.LAYER_EFFECT)
    return r


class Relic:
    is_relic = True

    def __init__(self, x, floor_y, owner=None, starts=None):
        self.x, self.floor_y = x, floor_y
        self.y = floor_y + LIFT
        self.player = owner
        self.time = 0.0
        self.settle_time = GATHER
        self.pending = True             # 아직 고르지 않았다 (엔딩이 기다린다)
        self.choice = None              # True 가져감 / False 두고 감
        self.after = 0.0                # 고른 뒤 흐른 시간
        n = 6
        self.starts = starts or [(x + math.cos(i * math.tau / n) * RING_R, self.y) for i in range(n)]
        self.pos = list(self.starts)
        self.gone = [False] * n

    # ----- 조회 -----
    @property
    def ready(self):
        return self.pending and self.time >= self.settle_time

    def near(self, p):
        return abs(p.x - self.x) <= REACH[0] and abs(p.center[1] - self.y) <= REACH[1]

    def slot(self, i):
        """검 i의 고리 자리 (x, y)와 칼끝 각도. 위아래로 숨 쉬듯 흔들린다."""
        a = math.radians(90.0 + i * 60.0 + self.time * SPIN)
        bob = 5 * math.sin(self.time * 1.6 + i * 1.1)
        return (self.x + math.cos(a) * RING_R, self.y + math.sin(a) * RING_R * 0.5 + bob), math.degrees(a)

    # ----- 고르기 -----
    def choose(self, take):
        if not self.pending:
            return
        self.pending, self.choice, self.after = False, bool(take), 0.0
        if take:
            meta.take_relic()
            assets.play_sound('enhance')
        else:
            assets.play_sound('hit_crystal')
            for i in range(len(self.pos)):
                x, y = self.pos[i]
                effects.spawn('origin-death' if i == 0 else 'origin-blade-hit', x, y, duration=0.5 if i == 0 else 0.3)
            effects.add_trauma(0.3)

    def open_choice(self):
        """고르기 창을 위에 쌓는다 (relic_mode)."""
        import game_framework
        import relic_mode
        relic_mode.relic = self
        game_framework.push_mode(relic_mode)

    # ----- 갱신 -----
    def update(self, dt):
        self.time += dt
        p = self.player
        if self.pending:
            k = min(1.0, self.time / GATHER)
            ease = 1 - (1 - k) ** 3
            for i in range(len(self.pos)):
                (tx, ty), _ = self.slot(i)
                sx, sy = self.starts[i]
                self.pos[i] = (sx + (tx - sx) * ease, sy + (ty - sy) * ease)
            if p is not None and self.ready and getattr(p, 'interact_pressed', False) and self.near(p):
                p.interact_pressed = False      # stage.interact보다 먼저 가져간다 (같은 프레임에 다른 것을 줍지 않게)
                self.open_choice()
            return
        self.after += dt
        if self.choice:
            done = True
            for i in range(len(self.pos)):
                t = self.after - i * TAKE_GAP
                if self.gone[i]:
                    continue
                done = False
                if t < 0:
                    continue
                k = min(1.0, t / TAKE_FLY)
                px, py = p.center if p is not None else (self.x, self.y)
                sx, sy = self.pos[i]
                e = k * k
                self.pos[i] = (sx + (px - sx) * e, sy + (py - sy) * e)
                if k >= 1.0:
                    self.gone[i] = True
                    effects.spawn('origin-blade-dock', px, py, duration=0.2)
                    effects.spawn_bloom(px, py, (255, 58, 84), life=0.16, strength=0.6)
            if done:
                if p is not None:
                    effects.spawn_ring(*p.center, (255, 58, 84), radius_max=150, life=0.3)
                game_world.remove_object(self)
        elif self.after >= 0.35:
            game_world.remove_object(self)

    # ----- 그리기 -----
    def draw(self):
        if not self.pending and not self.choice:
            return
        for i, (x, y) in enumerate(self.pos):
            if self.gone[i]:
                continue
            if self.pending:
                _, ang = self.slot(i)
            else:
                px, py = self.player.center if self.player is not None else (self.x, self.y)
                ang = math.degrees(math.atan2(py - y, px - x))
            sprites.draw(sprites.origin_blade(ang), 1, int(x) // 2 * 2, int(y) // 2 * 2, 1)
        if self.ready and not game_world.quiet:            # 고르기 창 뒤에 깔린 멈춘 화면에서는 이름표·안내를 빼고 (NPC와 같다)
            self._draw_label()

    def _draw_label(self):
        import npc
        top = self.y + RING_R * 0.5 + 70
        import hud_kit as kit
        kit.text(int(self.x), int(top), NAME, (255, 120, 140), small=True, center=True)
        p = self.player
        if p is not None and self.near(p):
            import keybinds
            npc.draw_prompt(int(self.x), int(top + 36), f"{keybinds.label('interact', first=True)} 검 살펴보기")
