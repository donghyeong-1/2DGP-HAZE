"""타일 충돌을 받는 몸(플레이어·적 공통). 축을 나눠 x -> y 순서로 움직이고 겹친 타일에서 밀어낸다.

쓰는 쪽은 x, y(발 아래 중앙), vx, vy, on_ground, drop_timer, room, hb_w, hb_h 를 가져야 한다.

E1 (2026-12-09): 이미 벽에 겹친 몸을 벽 반대편으로 넘기지 않는다(B0 조사 3-5의 5번, well_room 간수가 방 밖으로 튕김).
움직이는 쪽 앞에 있는 벽만 막고, 몸이 벽에 박혀 있으면 가장 가까운 빈자리로 최소 거리만 빼낸다(_unstick).
fit_body(room, x, y, w, h)는 "이 자리에 이 크기의 몸이 설 수 있는가, 안 되면 가장 가까운 설 수 있는 자리"를 돌려준다.
스폰·증원·순간이동·임시 벽(기둥)이 모두 이것을 쓴다 (보스 쪽 E2도 가져다 쓴다).
"""

import config
import room as room_module

EPS = 1.0  # 충돌 판정에서 모서리 접촉을 겹침으로 보지 않기 위한 여유(px)


class TileBody:
    hb_w = config.PLAYER_HB_W
    hb_h = config.PLAYER_HB_H
    drop_timer = 0.0
    stop_on_wall = True  # 벽에 부딪히면 vx를 0으로 만든다 (대시 중인 플레이어는 끈다)

    def move_with_tiles(self, dt):
        dx, dy = self.vx * dt, self.vy * dt
        self.x += dx
        if dx != 0:
            self._resolve_x(dx)
        prev_y = self.y
        self.y += dy
        self.on_ground = False
        if dy != 0:
            self._resolve_y(dy, prev_y)
        if self._unstick():                                   # E1: 박혀 있던 몸은 가까운 빈자리로
            self.on_ground = _on_floor(self.room, self.x, self.y, self.hb_w) and self.vy <= 0

    def _tile_range_x(self):
        hw = self.hb_w / 2
        return self.room.col_of(self.x - hw + EPS), self.room.col_of(self.x + hw - EPS)

    def _resolve_x(self, dx):
        """가로로 dx만큼 움직인 뒤 앞쪽 벽에 막는다. 움직이기 전 몸 가운데보다 앞에 있는 벽만 본다:
        이미 겹쳐 있던 뒤쪽 벽을 기준으로 밀면 몸이 그 벽 반대편으로 넘어가 버린다(예전 버그). 남은 겹침은 _unstick이 푼다."""
        hw = self.hb_w / 2
        r = self.room
        prev_x = self.x - dx
        row_top = r.row_of(self.y + self.hb_h - EPS)
        row_bottom = r.row_of(self.y + EPS)
        lo = min(self.x, prev_x) - hw                          # 지나온 길 전체 (한 번에 크게 끌려도 벽을 건너뛰지 않는다)
        hi = max(self.x, prev_x) + hw
        for row in range(row_top, row_bottom + 1):
            for col in range(r.col_of(lo), r.col_of(hi) + 1):
                if r.tile_at(col, row) != room_module.SOLID:
                    continue
                if dx > 0:
                    if col * config.TILE < prev_x - EPS:          # 몸 가운데 뒤에 있던 벽: 넘어가지 않는다
                        continue
                    self.x = min(self.x, col * config.TILE - hw)
                else:
                    if (col + 1) * config.TILE > prev_x + EPS:
                        continue
                    self.x = max(self.x, (col + 1) * config.TILE + hw)
                if self.stop_on_wall:
                    self.vx = 0.0

    def embedded(self):
        """몸이 단단한 벽(임시 벽·잠긴 문 포함)에 겹쳐 있는가 (모서리 접촉은 겹침이 아니다)."""
        return _hits_solid(self.room, self.x, self.y, self.hb_w, self.hb_h)

    def _unstick(self):
        """벽에 박힌 몸을 가장 가까운 빈자리로 최소 거리만 빼낸다. 가까이(UNSTICK_DIST) 빈자리가 없으면 그대로 둔다."""
        if self.room is None or not self.embedded():
            return False
        spot = fit_body(self.room, self.x, self.y, self.hb_w, self.hb_h, grounded=False, max_dist=UNSTICK_DIST,
                        spikes=False, bounds=False)
        if spot is None:
            return False
        nx, ny = spot
        if ny > self.y + 0.5 and self.vy < 0:
            self.vy = 0.0
        if abs(nx - self.x) > 0.5 and self.stop_on_wall:
            self.vx = 0.0
        self.x, self.y = nx, ny
        return True

    def _resolve_y(self, dy, prev_y):
        r = self.room
        col_a, col_b = self._tile_range_x()
        top = self.y + self.hb_h
        row_top = r.row_of(top)
        row_bottom = r.row_of(self.y)
        for row in range(row_top, row_bottom + 1):
            for col in range(col_a, col_b + 1):
                ch = r.tile_at(col, row)
                if ch == room_module.SOLID:
                    if dy < 0 and r.tile_top(row) <= prev_y + EPS:
                        self.y = max(self.y, r.tile_top(row))
                        self.vy = 0.0
                        self.on_ground = True
                    elif dy > 0 and r.tile_bottom(row) >= prev_y + self.hb_h - EPS:
                        self.y = min(self.y, r.tile_bottom(row) - self.hb_h)
                        self.vy = 0.0
                elif ch == room_module.ONEWAY and dy < 0 and self.drop_timer <= 0:
                    tile_top = r.tile_top(row)
                    if prev_y >= tile_top - EPS and self.y < tile_top + EPS:
                        self.y = max(self.y, tile_top)
                        self.vy = 0.0
                        self.on_ground = True


# ----- E1 (2026-12-09) 몸이 설 자리 -----
UNSTICK_DIST = 2.5 * config.TILE      # 박힌 몸을 빼낼 때 찾는 거리(px)


def _cells(room, x, y, w, h):
    """몸 사각형(모서리 EPS 여유)이 걸치는 칸 (열, 줄)."""
    hw = w / 2
    c0, c1 = room.col_of(x - hw + EPS), room.col_of(x + hw - EPS)
    r0, r1 = room.row_of(y + h - EPS), room.row_of(y + EPS)
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            yield col, row


def _hits_solid(room, x, y, w, h):
    for col, row in _cells(room, x, y, w, h):
        if room.tile_at(col, row) == room_module.SOLID:
            return True
    return False


def _on_floor(room, x, y, w):
    """발 바로 아래(1px)에 벽·얇은 발판이 있는가."""
    hw = w / 2
    row = room.row_of(y - 1)
    if abs(room.tile_top(row) - y) > 1.0:
        return False                                           # 발이 칸 경계에 있지 않다 (공중)
    for col in range(room.col_of(x - hw + EPS), room.col_of(x + hw - EPS) + 1):
        if room.tile_at(col, row) in (room_module.SOLID, room_module.ONEWAY):
            return True
    return False


def fits(room, x, y, w, h, spikes=False, bounds=True):
    """(x, y)(발 아래 가운데)에 너비 w, 키 h의 몸이 벽에 겹치지 않고 들어가는가.
    bounds: 방 안(위·아래 끝 포함)이어야 한다. spikes: 가시 칸에도 겹치지 않아야 한다."""
    if bounds and (x - w / 2 < 0 or x + w / 2 > room.width or y < 0 or y + h > room.height):
        return False
    for col, row in _cells(room, x, y, w, h):
        ch = room.tile_at(col, row)
        if ch == room_module.SOLID or (spikes and ch == room_module.SPIKE):
            return False
    return True


def _rect_overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def fit_body(room, x, y, w, h, grounded=True, max_dist=600.0, avoid=(), spikes=True, bounds=True):
    """그 자리에 그 크기의 몸이 설 수 있으면 (x, y), 아니면 가장 가까운 설 수 있는 자리 (x, y). max_dist 안에 없으면 None.

    grounded: 발 아래에 바닥(벽·얇은 발판)이 있어야 한다 (y는 칸 경계 = 바닥 윗면만 후보).
    avoid: 겹치면 안 되는 다른 몸들의 사각형 (left, bottom, right, top). spikes: 가시 칸에 겹치지 않는다.
    빈자리의 경계는 늘 칸 경계(또는 다른 몸의 경계)에서 몸 절반만큼 떨어진 곳이므로, 그 후보들만 거리순으로 본다."""
    t = config.TILE
    hw = w / 2
    avoid = list(avoid)

    def ok(cx, cy):
        if not fits(room, cx, cy, w, h, spikes, bounds):
            return False
        if grounded and not _on_floor(room, cx, cy, w):
            return False
        body = (cx - hw, cy, cx + hw, cy + h)
        return not any(_rect_overlap(body, a) for a in avoid)

    if ok(x, y):
        return (x, y)
    xs = {x}
    for k in range(room.cols + 1):
        bx = k * t
        for off in (hw + 0.5, -(hw + 0.5), hw - 2.0, -(hw - 2.0)):
            xs.add(bx + off)
    for a in avoid:
        xs.add(a[0] - hw - 0.5)
        xs.add(a[2] + hw + 0.5)
    if grounded:
        ys = {room.tile_top(r) for r in range(room.nrows + 1)}
    else:
        ys = {y}
        for k in range(room.nrows + 1):
            by = k * t
            ys.update((by + 0.5, by - h - 0.5))
        for a in avoid:
            ys.update((a[1] - h - 0.5, a[3] + 0.5))
    lim = max_dist * max_dist
    cands = []
    for cy in ys:
        dy2 = (cy - y) ** 2
        if dy2 > lim:
            continue
        for cx in xs:
            d2 = (cx - x) ** 2 + dy2
            if d2 <= lim:
                cands.append((d2, cx, cy))
    cands.sort()
    for _d, cx, cy in cands:
        if ok(cx, cy):
            return (cx, cy)
    return None


def body_rect(o):
    """다른 몸의 사각형 (fit_body의 avoid)."""
    hw = o.hb_w / 2
    return (o.x - hw, o.y, o.x + hw, o.y + o.hb_h)
