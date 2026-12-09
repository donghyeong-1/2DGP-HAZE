"""보스 세 명(문지기·크래셔·아크)이 같이 쓰는 패턴 고르기 규칙 (E2 보스 개편, 2026-12-09).

사용자(2026-12-09): "보스의 패턴, 스킬 패턴, 맵에 끼는 등의 버그 방지(똑똑하게 주인공을 공격)".
B0 조사(docs/project/enemy_audit_1209.md)가 찾은 교착: 크래셔는 계단 옆에서 도약만 13번, 문지기는 붙으면 내려찍기만 9번,
문지기·크래셔는 발판 위 주인공을 못 때린다. 그래서 세 보스가 아래 규칙을 같이 쓴다.

1. 같은 패턴은 연달아 REPEAT_CAP(2)번까지. 다른 후보가 있으면 바로 앞 패턴은 피한다.
2. 헛돈 패턴(제자리 착지, 판정이 주인공 근처에도 못 감) 다음에는 그 패턴을 고르지 않는다.
3. 3초(STALL_LIMIT) 넘게 아무 일도 못 했으면(쫓는 중 제자리, 공격도 못 함) 자리를 다시 잡는 패턴을 고른다.
4. 패턴을 가로 거리만으로 고르지 않는다: 보스마다 _options()가 주인공의 높이·거리·시야를 보고 가중치를 주고,
   _reaches(이름)이 '지금 주인공 자리에 닿는 패턴인가'를 답한다. 닿는 패턴이 가중치의 절반 아래면 닿는 쪽을 올린다.
"""
REPEAT_CAP = 2            # 같은 패턴을 연달아 쓰는 최대 횟수
LAND_LOOKAHEAD = 0.05     # E3: 도약·뛰어 찍기 착지 때 이만큼(초) 앞의 높이로 발판 지나치기를 판단한다 (빠르면 한 프레임에 낮은 발판을 건너뛰었다)
STALL_LIMIT = 3.0         # 이만큼(초) 아무 일도 못 하면 자리를 다시 잡는다
ABOVE_DY = 110            # 주인공 발이 보스 발보다 이만큼 높으면 '위'
LEVEL_DY = 70             # 이 안이면 같은 높이


class BossBrain:
    """Enemy를 이어받은 보스 클래스에 섞어 쓴다. __init__ 끝에서 brain_init()을 부르고 update에서 brain_tick(dt)."""

    def brain_init(self):
        self.history = []          # 끝낸 패턴 이름 (최근 것이 끝)
        self.whiffed = None        # 바로 전에 헛돈 패턴
        self.stall_time = 0.0      # 쫓는 중 제자리에 서서 아무것도 못 한 시간
        self._stall_x = self.x

    # ----- 상태 -----
    def brain_tick(self, dt):
        if (self.state == 'CHASE' and self.on_ground and abs(self.x - self._stall_x) < 2.0
                and getattr(self, 'cooldown', 0.0) <= 0):         # 쿨다운을 기다리는 것은 막힘이 아니다
            self.stall_time += dt
        else:
            self.stall_time = 0.0
        self._stall_x = self.x

    def on_attack_start(self):
        """패턴을 시작할 때 기록한다 (끝나기 전에 끊겨도 연속 횟수에 든다)."""
        super().on_attack_start()
        name = self.pattern if hasattr(self, 'pattern') else self.move
        self.history.append(name)
        del self.history[:-8]
        self._open = name

    def note_end(self, name, whiff=False):
        """패턴 하나가 끝났다. 헛돌았으면 다음에 그 패턴을 피한다. (시작 기록이 없으면 여기서 기록한다)"""
        if getattr(self, '_open', None) != name:
            self.history.append(name)
            del self.history[:-8]
        self._open = None
        self.whiffed = name if whiff else None
        self.stall_time = 0.0

    # ----- 주인공과의 관계 -----
    def rel(self):
        """(가로 거리, 높이 차 = 주인공 발 - 보스 발). 높이 차가 +이면 주인공이 위."""
        return abs(self.player.x - self.x), self.player.y - self.y

    def player_above(self):
        return self.player.y - self.y >= ABOVE_DY

    def player_level(self):
        return abs(self.player.y - self.y) < LEVEL_DY

    def sight_blocked(self):
        """보스 가슴 높이에서 주인공 가슴까지 벽이 있는가 (발판은 막지 않는다)."""
        cx, cy = self.center
        px, py = self.player.center
        return self.room.line_blocked(cx, cy, px, py)

    # ----- 고르기 -----
    def _allowed(self, name):
        """연속 상한·헛돈 패턴 규칙에 걸리지 않는가."""
        if name == self.whiffed:
            return False
        recent = self.history[-REPEAT_CAP:]
        return not (len(recent) == REPEAT_CAP and all(h == name for h in recent))

    def _pick(self, options):
        """가중치 표에서 하나를 고른다. 규칙(연속 상한·헛돈 패턴)을 먼저 걸러 내고, 닿는 패턴이 절반 이상이 되게 맞춘다.
        다른 후보가 있으면 바로 앞 패턴도 피한다(예전 규칙: 같은 패턴 연달아 금지)."""
        opts = {k: w for k, w in options.items() if w > 0 and self._allowed(k)}
        if not opts:                                          # 걸러 내면 아무것도 없다: 헛돈 패턴만 빼고 다시
            opts = {k: w for k, w in options.items() if w > 0 and k != self.whiffed} or dict(options)
            last = self.history[-REPEAT_CAP:]
            if len(last) == REPEAT_CAP and len(set(last)) == 1 and len(opts) > 1:
                opts.pop(last[0], None)
        last = self.history[-1] if self.history else None
        if last in opts and len(opts) > 1:
            fresh = {k: w for k, w in opts.items() if k != last}
            if any(self._reaches(k) for k in fresh):
                opts = fresh
        good = sum(w for k, w in opts.items() if self._reaches(k))
        total = sum(opts.values())
        if 0 < good < total * 0.5:                            # 닿는 패턴이 너무 적다: 닿는 쪽만 남긴다
            opts = {k: w for k, w in opts.items() if self._reaches(k)}
        if not opts:
            return None
        total = sum(opts.values())
        r = self.rng.uniform(0, total)
        for name, weight in opts.items():
            r -= weight
            if r <= 0:
                return name
        return name

    def _balanced(self, opts):
        """닿는 패턴의 가중치가 절반 아래면 닿지 않는 패턴을 줄여 절반에 맞춘다 (안전 자리를 없앤다)."""
        opts = {k: w for k, w in opts.items() if w > 0}
        good = sum(w for k, w in opts.items() if self._reaches(k))
        bad = sum(opts.values()) - good
        if good > 0 and bad > good:
            k = good / bad
            opts = {n: (w if self._reaches(n) else w * k) for n, w in opts.items()}
        return opts

    # 보스마다 채운다
    def _options(self):
        raise NotImplementedError

    def _reaches(self, name):
        return True


# ----- 자리 정하기 (E1 body.fit_body 위에 '발 가운데가 바닥 위' 조건만 더한다) -----
def footed(room, x, y, w):
    """몸 가운데 쪽(가운데·양쪽 1/4 지점 중 하나)이 바닥 위인가. fit_body는 몸 끝이 2px만 걸쳐도 서는 자리로 보지만,
    보스가 뛰어내리거나 증원이 나오는 자리는 발판 끝에 매달리지 않게 한다."""
    import room as room_module
    return any(room.tile_at_world(x + k, y - 4) in (room_module.SOLID, room_module.ONEWAY) for k in (-w / 4, 0, w / 4))


def stand_spot(room, x, y, w, h, reach=300, avoid=(), floor_y=None, step=30):
    """(x, y) 근처에서 몸이 설 수 있고(fit_body) 발이 바닥 위인 자리. floor_y를 주면 그 높이의 바닥만. 없으면 None.
    가까운 x부터 좌우로 본다."""
    from body import fit_body
    order = [0]
    for k in range(step, int(reach) + 1, step):
        order += [k, -k]
    for dx in order:
        spot = fit_body(room, x + dx, y, w, h, max_dist=max(60, step * 2), avoid=avoid)
        if spot is None or not footed(room, spot[0], spot[1], w):
            continue
        if floor_y is not None and abs(spot[1] - floor_y) > 4:
            continue
        return spot
    return None
