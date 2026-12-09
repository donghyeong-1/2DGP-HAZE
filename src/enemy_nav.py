"""E1 길찾기 (2026-12-09): 일반 적이 방을 알고 주인공이 어디 있든 찾아간다.

잠긴 방(문 = 벽)을 몸 크기·도약 힘마다 '설 수 있는 칸' 그래프로 한 번 만들고(임시 벽 extra_solids가 바뀌면 다시),
주인공 칸까지의 거리장(Dijkstra)을 같은 그래프를 쓰는 적끼리 나눠 쓴다. 적은 0.4~0.6초마다 엇갈려 목표를 다시 보고
거리장을 따라 다음 칸으로 걷기·떨어지기·발판 아래로 내려가기·뛰어오르기를 한다.

칸 (열, 줄): 그 칸 바로 아래 줄의 윗면에 발을 딛고 선 자리. 줄 0이 맨 위 (room.row_of와 같다).
간선:
  walk  옆 칸으로 걷는다
  fall  낭떠러지로 걸어 나가 곧장 아래로 떨어진다 (떨어지는 길·내릴 자리에 가시가 있으면 간선이 없다)
  drop  얇은 발판(=) 위에서 아래로 빠져 내려간다 (몸 아래가 전부 얇은 발판일 때)
  jump  뛰어올라(또는 건너뛰어) 다른 칸에 내린다: 먼저 곧게 올라가 목표 바닥보다 MARGIN 높아진 뒤 옆으로 간다.
        도약 높이·공중 속도로 닿는지, 올라가는 기둥·옆으로 가는 길·내려가는 기둥이 비었는지 칸 합 표로 본다.
벽 검사는 칸마다 단단함의 누적 합(prefix sum)이라 사각형 하나를 O(1)에 본다 (그래프 한 장 수 ms).
"""
import heapq
import math

import config
import room as room_module

T = config.TILE
EPS = 1.0
MARGIN = 14.0            # 뛰어오를 때 발이 목표 바닥보다 이만큼 높아진 뒤 옆으로 간다(px)
JUMP_SAFETY = 0.9        # 도약 높이의 이 비율까지만 믿는다
REACH_SAFETY = 0.9       # 공중에서 가는 가로 거리의 이 비율까지만 믿는다 (E1-fix: 칸 끝 여유를 FOOTING만큼 줄인 대신 0.85에서)
JUMP_COST = 90.0         # 뛰기 한 번의 덧셈 비용(px): 걸어서 갈 수 있으면 걷는다
FAIL_PENALTY = 600.0     # 뛰었다가 목표에 못 내린 간선에 더하는 비용 (그래프를 나눠 쓰는 적 모두 피한다)
PLAN_MIN, PLAN_MAX = 0.4, 0.6     # 목표를 다시 보는 간격(초): 적마다 엇갈린다
ARRIVE = 4.0             # 목표 x에 이만큼 가까우면 도착
TAKEOFF = 8.0            # 뛰기 전 출발 칸 x에 이만큼 가까우면 뛴다
DROP_TIME = 0.12         # 얇은 발판 아래로 빠질 때 발판을 무시하는 시간(초). E1-fix: 0.3이면 3줄 아래 발판(0.32초)까지
                         # 지나쳐 가시 바닥에 떨어졌다. 지금 발판만 빠져나가면 된다 (두 줄 낙하 0.26초보다 넉넉히 짧게)
FOOTING = 16.0           # E1-fix: 설 칸은 몸이 바닥(벽·얇은 발판)에 이만큼(px) 넘게 걸친 자리. 몸 끝 1~2px만 걸치면 떨어진다
FIELD_CACHE = 12         # 그래프마다 기억하는 거리장 수
UNDER_COST = 150.0       # 닿을 수 없을 때 설 자리: 머리 위가 막힌 칸(발판 아래)은 이만큼 멀게 본다 (착지 자리를 지킨다)
TAKEN_COST = 500.0       # 다른 적이 이미 고른 자리 가까이는 이만큼 멀게 본다 (한 자리에 몰리지 않는다)


def air_speed(stats):
    """길찾기로 뛸 때 공중에서 옆으로 가는 속도: 걷기의 1.4배, 적어도 NAV_AIR_SPEED (느린 슬럼도 함정 구덩이를 건넌다)."""
    return max(stats['speed'] * 0.85 * 1.4, config.NAV_AIR_SPEED)


class NavGraph:
    """한 방, 한 몸 크기(w, h), 한 도약 힘(leap, 0이면 못 뛴다)의 칸 그래프."""

    def __init__(self, room, w, h, leap, air):
        self.room, self.w, self.h, self.hw = room, w, h, w / 2
        self.leap, self.air = leap, air
        self.cols, self.nrows, self.height = room.cols, room.nrows, room.height
        self.sig = signature(room)
        self.penalty = {}            # (a, b) -> 더한 비용
        self.fields = {}             # 목표 칸 묶음 -> 거리장
        self.reach_cache = {}
        self._stand_memo, self._col_memo = {}, {}
        self._grids()
        self.nodes = {}              # (열, 줄) -> (x, y)
        self._find_nodes()
        self.edges = {n: [] for n in self.nodes}     # n -> [(m, 종류, 비용, 덧붙임)]
        self.back = {n: [] for n in self.nodes}
        self._find_edges()
        self._stand_memo = self._col_memo = None              # 만들 때만 쓴다

    # ----- 칸 합 표 -----
    def _grids(self):
        r = self.room
        cols, rows = self.cols, self.nrows
        solid = [[0] * cols for _ in range(rows)]
        plat = [[0] * cols for _ in range(rows)]
        spike = [[0] * cols for _ in range(rows)]
        extra = r.extra_solids
        for row in range(rows):
            line = r.rows[row]
            for col in range(cols):
                ch = line[col]
                if ch == room_module.SOLID or ch in room_module.DOOR_CHARS or (col, row) in extra:   # 문은 잠긴 벽으로 본다
                    solid[row][col] = 1
                elif ch == room_module.ONEWAY:
                    plat[row][col] = 1
                elif ch == room_module.SPIKE:
                    spike[row][col] = 1
        self.solid, self.plat, self.spike = solid, plat, spike
        self.p_solid, self.p_plat, self.p_spike = _prefix(solid), _prefix(plat), _prefix(spike)

    def _count(self, p, c0, c1, r0, r1):
        return p[r1 + 1][c1 + 1] - p[r0][c1 + 1] - p[r1 + 1][c0] + p[r0][c0]

    def free(self, xa, xb, ya, yb, spikes=False, plat=False):
        """몸이 x는 xa~xb, 발 높이는 ya~yb 사이를 쓸고 지나갈 때 벽(그리고 고르면 가시·얇은 발판)에 닿지 않는가.
        방 밖(옆·위·아래)은 벽으로 본다."""
        hw = self.hw
        left, right = min(xa, xb) - hw + EPS, max(xa, xb) + hw - EPS
        bottom, top = min(ya, yb) + EPS, max(ya, yb) + self.h - EPS
        if left < 0 or right >= self.cols * T or bottom < 0 or top >= self.height:
            return False
        c0, c1 = int(left // T), int(right // T)
        r0, r1 = int((self.height - top) // T), int((self.height - bottom) // T)
        if self._count(self.p_solid, c0, c1, r0, r1):
            return False
        if spikes and self._count(self.p_spike, c0, c1, r0, r1):
            return False
        if plat and self._count(self.p_plat, c0, c1, r0, r1):
            return False
        return True

    def _floor_under(self, x, y):
        """발 아래 줄에서 몸 너비가 걸치는 칸들: (단단한 칸 수, 얇은 발판 칸 수)."""
        row = int((self.height - y) // T)                    # 발이 칸 윗면에 있으면 그 칸의 줄
        if row >= self.nrows:
            return 0, 0
        c0, c1 = int((x - self.hw + EPS) // T), int((x + self.hw - EPS) // T)
        c0, c1 = max(c0, 0), min(c1, self.cols - 1)
        return self._count(self.p_solid, c0, c1, row, row), self._count(self.p_plat, c0, c1, row, row)

    def footing(self, x, y):
        """발 아래 줄에서 몸(x-hw~x+hw)과 겹치는 벽·얇은 발판의 가로 길이(px)."""
        row = int((self.height - y) // T)
        if row >= self.nrows or row < 0:
            return 0.0
        left, right = x - self.hw, x + self.hw
        got = 0.0
        sr, pr = self.solid[row], self.plat[row]
        for col in range(max(0, int(left // T)), min(self.cols - 1, int(right // T)) + 1):
            if sr[col] or pr[col]:
                got += max(0.0, min(right, (col + 1) * T) - max(left, col * T))
        return got

    def foot_y(self, row):
        return self.height - (row + 1) * T

    # ----- 칸 -----
    def _find_nodes(self):
        hw = self.hw
        for row in range(self.nrows - 1):
            y = self.foot_y(row)
            for col in range(self.cols):
                for x in (col * T + T / 2, col * T + hw + 0.5, (col + 1) * T - hw - 0.5):
                    if int(x // T) != col or not self.free(x, x, y, y, spikes=True):
                        continue
                    if self.footing(x, y) >= FOOTING:
                        self.nodes[(col, row)] = (x, y)
                        break

    def node_x(self, n):
        return self.nodes[n][0]

    # ----- 간선 -----
    def _add(self, a, b, kind, cost, extra=None):
        self.edges[a].append((b, kind, cost, extra))
        self.back[b].append((a, kind, cost, extra))

    def _find_edges(self):
        nodes = self.nodes
        by_row = {}
        for (c, r) in nodes:
            by_row.setdefault(r, []).append(c)
        for a, (xa, ya) in nodes.items():
            c, r = a
            linked = set()
            for d in (-1, 1):                                   # 걷기
                b = (c + d, r)
                if b in nodes and self.free(xa, nodes[b][0], ya, ya, spikes=True):
                    self._add(a, b, 'walk', abs(nodes[b][0] - xa))
                    linked.add(b)
            for d in (-1, 1):                                   # 낭떠러지로 걸어 나가 떨어지기
                if (c + d, r) in nodes:
                    continue
                x2 = (c + d) * T + T / 2
                edge = c * T if d < 0 else (c + 1) * T              # E1-fix: 떨어지는 x는 몸이 떠나는 바닥에 걸치지 않는 곳
                x2 = min(x2, edge - self.hw - 1.0) if d < 0 else max(x2, edge + self.hw + 1.0)
                if int(x2 // T) != c + d or self.footing(x2, ya) > 0:
                    continue
                if not self.free(xa, x2, ya, ya, spikes=True):
                    continue
                b = self._fall_to(c + d, x2, r, ya)
                if b is not None:
                    self._add(a, b, 'fall', abs(nodes[b][0] - xa) + 0.3 * (ya - nodes[b][1]), x2)
                    linked.add(b)
            s, p = self._floor_under(xa, ya)                    # 얇은 발판 아래로 빠지기
            if p and not s:
                b = self._fall_to(c, xa, r + 1, ya)
                if b is not None and b != a:
                    self._add(a, b, 'drop', 40 + 0.3 * (ya - nodes[b][1]))
                    linked.add(b)
            if self.leap > 0:
                self._jumps(a, xa, ya, by_row, linked)

    def _fall_to(self, col, x, row, y_from):
        """col 열에서 x로 몸을 두고 row 줄부터 곧장 떨어져 처음 내리는 칸. 가시에 내리거나 벽에 막히면 None."""
        nodes = self.nodes
        for r2 in range(row + 1, self.nrows):
            y2 = self.foot_y(r2)
            if not self.free(x, x, y2, y2):
                return None
            if not self.free(x, x, y2, y2, spikes=True):
                return None                                     # 가시 구덩이로 떨어진다
            n = (col, r2)
            if n in nodes:
                nx = nodes[n][0]
                if self.free(x, x, y2, y_from) and abs(nx - x) < T:
                    return n
                return None
            s, p = self._floor_under(x, y2)
            if s or p:                                          # 바닥에 닿았는데 설 칸이 아니다 (몸이 걸친다)
                return None
        return None

    def _jumps(self, a, xa, ya, by_row, linked):
        g = config.GRAVITY
        leap = self.leap
        h_max = leap * leap / (2 * g) - leap / 120.0 - 4.0     # 한 프레임씩 적분하면 이론 높이보다 조금 낮다
        rise_rows = int(h_max // T) + 1
        reach = self.air * (2 * leap / g) + 2 * T
        lip = T / 2 + self.hw - FOOTING                         # 칸 끝에서 뛰고 칸 끝에 내릴 수 있다 (몸이 바닥에 FOOTING만큼 걸친다)
        c, r = a
        nodes = self.nodes
        for r2 in range(max(0, r - rise_rows), min(self.nrows, r + 8)):
            for c2 in by_row.get(r2, ()):
                b = (c2, r2)
                if b == a or b in linked:
                    continue
                xb, yb = nodes[b]
                if abs(xb - xa) > reach:
                    continue
                if r2 == r and abs(c2 - c) == 1:
                    continue                                    # 바로 옆은 걷기로 간다 (막혔으면 못 간다)
                top = max(ya, yb) + MARGIN
                if top - ya > h_max:
                    continue
                t_up = (leap - math.sqrt(max(0.0, leap * leap - 2 * g * (top - ya)))) / g
                fall_h = ya + leap * leap / (2 * g) - yb             # 꼭대기에서 목표 바닥까지
                t_land = leap / g + math.sqrt(max(0.0, 2 * fall_h / g))
                can = self.air * (t_land - t_up) * REACH_SAFETY      # 공중에서 옆으로 갈 수 있는 거리
                if abs(xb - xa) - 2 * lip > can:
                    continue
                d = 1 if xb > xa else -1 if xb < xa else 0
                half = lip / 2
                for k0, k1 in ((0.0, 0.0), (lip, 0.0), (0.0, lip), (lip, lip), (half, half), (lip, half), (half, lip)):
                    if (k0 or k1) and d == 0:                   # 칸 가운데에서, 안 되면 칸 끝에서 뛰고 칸 끝에 내린다
                        break
                    x0, x1 = xa + d * k0, xb - d * k1
                    if (x1 - x0) * d < 0:
                        continue
                    if (k0 and not self._standing(x0, ya)) or (k1 and not self._standing(x1, yb)):
                        continue
                    if abs(x1 - x0) <= can and self._jump_ok(x0, ya, x1, yb, top):
                        self._add(a, b, 'jump', abs(xb - xa) + abs(yb - ya) * 1.5 + JUMP_COST, (top, x0, x1))
                        break

    def _standing(self, x, y):
        key = (x, y)
        got = self._stand_memo.get(key)
        if got is None:
            got = self._stand_memo[key] = bool(self.footing(x, y) >= FOOTING and self.free(x, x, y, y, spikes=True))
        return got

    def _jump_ok(self, xa, ya, xb, yb, top):
        """곧게 오르는 기둥, 꼭대기 높이에서 옆으로 가는 길, 목표 위에서 내려가는 기둥이 비었는가 (기둥은 기억해 둔다)."""
        up = self._col_memo.get((xa, ya, top))
        if up is None:
            up = self._col_memo[(xa, ya, top)] = self.free(xa, xa, ya, top)
        if not up:
            return False
        down = self._col_memo.get((xb, yb, top, 1))
        if down is None:
            down = self._col_memo[(xb, yb, top, 1)] = self.free(xb, xb, yb, top, plat=(top - yb > MARGIN + 1))
        return down and self.free(xa, xb, top, top, spikes=True)

    # ----- 거리장 -----
    def cost(self, a, b, base):
        return base + self.penalty.get((a, b), 0.0)

    def punish(self, a, b):
        self.penalty[(a, b)] = min(self.penalty.get((a, b), 0.0) + FAIL_PENALTY, FAIL_PENALTY * 4)
        self.fields.clear()

    def field(self, goals):
        """goals(칸 묶음)까지 남은 비용 {칸: 비용}. 같은 묶음이면 기억해 둔 것을 준다."""
        key = tuple(sorted(goals))
        f = self.fields.get(key)
        if f is not None:
            return f
        dist = {}
        heap = [(0.0, n) for n in key]
        for n in key:
            dist[n] = 0.0
        while heap:
            d, n = heapq.heappop(heap)
            if d > dist.get(n, 1e18):
                continue
            for m, _kind, base, _extra in self.back[n]:
                nd = d + self.cost(m, n, base)
                if nd < dist.get(m, 1e18):
                    dist[m] = nd
                    heapq.heappush(heap, (nd, m))
        if len(self.fields) >= FIELD_CACHE:
            self.fields.pop(next(iter(self.fields)))
        self.fields[key] = dist
        return dist

    def reachable(self, start):
        """start에서 갈 수 있는 칸들."""
        got = self.reach_cache.get(start)
        if got is not None:
            return got
        seen, stack = {start}, [start]
        while stack:
            n = stack.pop()
            for m, *_ in self.edges[n]:
                if m not in seen:
                    seen.add(m)
                    stack.append(m)
        self.reach_cache[start] = seen
        return seen

    def step(self, a, dist):
        """a에서 거리장을 따라 다음으로 갈 간선 (칸, 종류, 덧붙임). 이미 목표이거나 길이 없으면 None."""
        here = dist.get(a, 1e18)
        if here <= 0.0 or here >= 1e18:
            return None
        best, best_v = None, 1e18
        for m, kind, base, extra in self.edges[a]:
            dm = dist.get(m, 1e18)
            v = self.cost(a, m, base) + dm
            if dm < here and v < best_v:
                best, best_v = (m, kind, extra), v
        return best

    def path(self, a, dist, limit=60):
        """a에서 목표까지 [(칸, 종류, 덧붙임)]."""
        out = []
        while len(out) < limit:
            s = self.step(a, dist)
            if s is None:
                break
            out.append(s)
            a = s[0]
        return out

    # ----- 자리 -----
    def locate(self, x, y):
        """발이 (x, y)에 있는 몸이 선 칸 (없으면 None)."""
        row = int((self.height - y - 1) // T)
        if abs(self.foot_y(row) - y) > 2.0:
            return None
        col = int(x // T)
        best = None
        for c in (col, col - 1, col + 1):
            n = (c, row)
            if n in self.nodes and (best is None or abs(self.nodes[n][0] - x) < abs(self.nodes[best][0] - x)):
                best = n
        if best is not None and abs(self.nodes[best][0] - x) > T * 1.2:
            return None
        return best

    def goals_near(self, x, foot_y):
        """발이 foot_y에 있는 x 근처(주인공)의 목표 칸들. 그 줄에 이 몸이 설 칸이 가까이 없으면 빈 목록."""
        row = int((self.height - foot_y - 1) // T)
        out = [n for n in ((c, row) for c in range(int(x // T) - 1, int(x // T) + 2)) if n in self.nodes]
        if not out:
            out = [n for n in ((c, row) for c in range(int(x // T) - 3, int(x // T) + 4)) if n in self.nodes]
        return out

    def wait_spot(self, cells, x, y, taken=()):
        """닿을 수 없는 주인공 (x, 발 y)을 기다릴 칸: 가까운 곳, 머리 위가 트인 곳(발판 아래 말고 내려올 자리),
        다른 적이 고른 자리(taken = [(x, y)])와 겹치지 않는 곳."""
        best, bd = None, 1e18
        gap = self.w + 40
        for n in cells:
            nx, ny = self.nodes[n]
            d = math.hypot(nx - x, (ny - y) * 1.3)
            if not self.free(nx, nx, ny, ny + 4 * T):                # 머리 위 네 칸 안에 바닥이 덮였다
                d += UNDER_COST
            for tx, ty in taken:
                if abs(ty - ny) < T and abs(tx - nx) < gap:
                    d += TAKEN_COST
            if d < bd:
                best, bd = n, d
        return best

    def nearest(self, cells, x, y):
        """cells 가운데 (x, y)에 가장 가까운 칸 (높이 차는 조금 더 무겁게)."""
        best, bd = None, 1e18
        for n in cells:
            nx, ny = self.nodes[n]
            d = (nx - x) ** 2 + ((ny - y) * 1.3) ** 2
            if d < bd:
                best, bd = n, d
        return best


def _prefix(grid):
    rows, cols = len(grid), len(grid[0])
    p = [[0] * (cols + 1) for _ in range(rows + 1)]
    for r in range(rows):
        acc = 0
        pr, cr = p[r], p[r + 1]
        line = grid[r]
        for c in range(cols):
            acc += line[c]
            cr[c + 1] = pr[c + 1] + acc
    return p


def signature(room):
    return frozenset(room.extra_solids)


_cache = {}
CACHE_MAX = 48               # 기억하는 그래프 수 (방 틀 x 몸 x 임시 벽)


def graph_for(room, w, h, leap, air):
    """방 틀(텍스트)·임시 벽·몸·도약마다 한 장. 같은 틀의 방에 다시 들어와도 다시 만들지 않는다."""
    layout = getattr(room, '_nav_layout', None)
    if layout is None:
        layout = room._nav_layout = hash(tuple(room.rows))
    key = (layout, signature(room), round(w), round(h), round(leap), round(air))
    g = _cache.get(key)
    if g is None:
        if len(_cache) >= CACHE_MAX:
            _cache.pop(next(iter(_cache)))
        g = NavGraph(room, w, h, leap, air)
        _cache[key] = g
    elif g.room is not room:
        g.room = room
    return g


def graph_of(e):
    s = e.stats
    return graph_for(e.room, e.hb_w, e.hb_h, s.get('leap', 0.0), air_speed(s))


def hero_foot(room, p):
    """주인공이 딛고 있는(떠 있으면 떨어질) 바닥 높이."""
    if getattr(p, 'on_ground', False):
        return p.y
    import projectile
    y = projectile.floor_below(room, p.x, p.y + 1)
    return p.y if y is None else y


class Navigator:
    """적 하나의 길 따라가기. Enemy._nav_chase가 쓴다."""

    def __init__(self, e):
        self.e = e
        self.timer = e.rng.uniform(0.0, PLAN_MAX)     # 처음 계산도 엇갈린다
        self.goal = None              # (x, 발 y)
        self.graph = None
        self.dist = None
        self.goals = []
        self.unreachable = False
        self.spot = None              # 닿을 수 없을 때 갈 칸
        self.jump = None              # 뛰는 중: (출발 칸, 목표 칸, 꼭대기 y)
        self.air_x = None             # 떨어지는 중 맞출 x
        self.edge = None              # 지금 따라가는 간선 (출발 칸, 도착 칸, 종류)
        self.edge_time = 0.0
        self.face = 0                 # 길을 따라가는 방향 (0 = 주인공 쪽을 본다)
        self.high = False             # E1-fix: 높이 뛰기 그래프(도약 x NAV_HIGH_LEAP)로 가는 중
        self.wind = 0.0               # 높이 뛰기 전 웅크린 남은 시간
        self.wind_edge = None         # 웅크리는 간선 (출발 칸, 도착 칸)

    def force(self):
        """다시 계산한다 (오래 멈췄다): 지금 간선이 막혔다고 보고 그 간선에 비용을 더한다."""
        if self.graph is not None and self.edge is not None:
            self.graph.punish(self.edge[0], self.edge[1])
        self.timer = 0.0

    def _plan(self, gx, gy):
        e = self.e
        g = graph_of(e)
        self.graph = g
        self.goal = (gx, gy)
        self.goals = g.goals_near(gx, gy)
        self.dist = g.field(self.goals) if self.goals else {}
        here = g.locate(e.x, e.y)
        self.unreachable = here is not None and here not in self.dist
        self.spot = None
        self.high = False
        if self.unreachable and self.goals and self._plan_high(here, gx, gy):
            return
        if self.unreachable or (here is not None and not self.goals):
            self.unreachable = True
            cells = g.reachable(here)
            self.spot = g.wait_spot(cells, gx, gy, self._taken(g))
            self.dist = g.field([self.spot]) if self.spot is not None else {}

    def _plan_high(self, here, gx, gy):
        """E1-fix: 보통 뜀으로 닿을 수 없을 때, 뛰는 적은 높이 뛰기 그래프(도약 x NAV_HIGH_LEAP)로 길이 있는지 본다.
        있으면 그 그래프를 따른다 (보통 뜀으로 되는 간선은 보통 뜀으로, 안 되는 간선만 웅크렸다 높이 뛴다)."""
        e = self.e
        s = e.stats
        if s.get('leap', 0.0) <= 0 or config.NAV_HIGH_LEAP <= 1.0:
            return False
        hg = graph_for(e.room, e.hb_w, e.hb_h, s['leap'] * config.NAV_HIGH_LEAP, air_speed(s))
        goals = hg.goals_near(gx, gy)
        dist = hg.field(goals) if goals else {}
        if here not in dist:
            return False
        self.graph, self.goals, self.dist = hg, goals, dist
        self.unreachable, self.high = False, True
        return True

    def _plain_jump(self, a, b):
        """보통 뜀 그래프에 a -> b 뛰기 간선이 있으면 그 덧붙임 (꼭대기, 뛰는 x, 내리는 x), 없으면 None."""
        for m, kind, _c, extra in graph_of(self.e).edges.get(a, ()):
            if m == b and kind == 'jump':
                return extra
        return None

    def _taken(self, g):
        """같은 그래프를 쓰는 다른 적들이 기다리려고 고른 자리."""
        import game_world
        out = []
        for o in game_world.world[game_world.LAYER_ENEMY]:
            nav = getattr(o, 'nav', None)
            if o is self.e or nav is None or not o.alive or nav.spot is None or nav.graph is not g:
                continue
            out.append(g.nodes[nav.spot])
        return out

    @property
    def spot_xy(self):
        return self.graph.nodes[self.spot] if self.spot is not None and self.graph is not None else None

    def drive(self, dt, gx, gy, speed):
        """목표 (gx, 발 gy)로 간다. 돌려주는 값:
        'direct'      같은 바닥으로 이어져 있다 (부르는 쪽이 주인공 쪽으로 다가가고 공격한다)
        'move'        길을 따라 움직이는 중 (공중 포함)
        'unreachable' 닿을 수 없어 가장 가까운 자리에 와 있다 (종류마다 다른 행동)
        'lost'        그래프 위에 있지 않다 (부르는 쪽이 예전처럼 움직인다)"""
        e = self.e
        self.face = 0
        if not e.on_ground:
            return self._air(dt)
        if self.jump is not None:                           # 내렸다: 목표 칸이 아니면 그 간선을 피한다
            a, b, _top = self.jump
            g = self.graph
            landed = g.locate(e.x, e.y) if g is not None else None
            near_b = landed == b or any(m == landed and k == 'walk' for m, k, _c, _x in (g.edges.get(b, ()) if g else ()))
            if g is not None and not near_b:
                self.graph.punish(a, b)
                self.timer = 0.0
            self.jump = None
        self.air_x = None
        self.timer -= dt
        moved_goal = self.goal is None or abs(gx - self.goal[0]) > T * 1.5 or abs(gy - self.goal[1]) > 1
        if self.timer <= 0 or self.graph is None or self.graph.sig != signature(e.room) or (moved_goal and self.timer <= PLAN_MIN / 2):
            self.timer = e.rng.uniform(PLAN_MIN, PLAN_MAX)
            self._plan(gx, gy)
        g = self.graph
        here = g.locate(e.x, e.y)
        if here is None:
            return 'lost'
        if here not in self.dist:
            self._plan(gx, gy)
            if here not in self.dist:
                return 'lost'
        if self.unreachable and self.spot is not None:          # 기다릴 자리 근처: 부르는 쪽이 서성이고 원거리 행동을 한다
            sx, sy = g.nodes[self.spot]
            if abs(e.y - sy) < 2 and abs(e.x - sx) <= T * 0.6 + config.PROWL_DIST:
                self.edge = None
                return 'unreachable'
        path = g.path(here, self.dist, limit=40)
        if self.unreachable:
            if not path:
                return self._settle(g, here, speed, dt)
        elif not path or all(k == 'walk' for _m, k, _x in path):
            self.edge = None
            return 'direct'
        # 걷는 길은 이어 붙여 한 번에 간다 (칸마다 서지 않는다)
        i, prev = 0, here
        while i < len(path) and path[i][1] == 'walk':
            prev = path[i][0]
            i += 1
        if i == len(path):                                  # 닿을 수 없는 쪽: 마지막 칸까지 걷는다
            return self._walk_to(g.node_x(prev), speed, dt, 'move', (here, prev, 'walk'))
        nxt, kind, extra = path[i]
        self.edge = (prev, nxt, kind)
        boost = False
        if kind == 'jump' and self.high:                    # 높이 뛰기 길: 보통 뜀으로 되는 간선은 보통 뜀으로
            plain = self._plain_jump(prev, nxt)
            if plain is not None:
                extra = plain
            else:
                boost = True
        if self.wind_edge is not None and self.wind_edge != (prev, nxt):
            self.wind, self.wind_edge = 0.0, None           # 웅크리던 간선이 바뀌었다
        fx = extra[1] if kind == 'jump' else g.node_x(prev)
        if kind == 'fall':
            self.air_x = extra if extra is not None else g.node_x(nxt)     # 몸이 바닥을 다 떠나는 x까지 걸어 나간다
            return self._walk_to(self.air_x, speed, dt, 'move', self.edge, overshoot=True)
        if abs(e.x - fx) > (TAKEOFF if kind == 'jump' else ARRIVE):
            return self._walk_to(fx, speed, dt, 'move', self.edge)
        e.vx = 0.0
        if kind == 'drop':
            e.drop_timer = DROP_TIME
            self.air_x = fx
            return 'move'
        if kind == 'jump' and e.leap_cooldown <= 0:
            if boost:                                       # 높이 뛰기: 먼저 웅크린다 (먼지가 인다)
                if self.wind_edge is None:
                    self.wind, self.wind_edge = config.NAV_HIGH_WINDUP, (prev, nxt)
                    import effects
                    effects.spawn('puff', e.x, e.y + 10, duration=0.3)
                self.wind -= dt
                if self.wind > 0:
                    return 'move'
                self.wind, self.wind_edge = 0.0, None
            e.vy = e.stats['leap'] * (config.NAV_HIGH_LEAP if boost else 1.0)
            e.leap_cooldown = config.NAV_LEAP_GAP
            self.jump = (prev, nxt, extra[0])
            self.air_x = extra[2]
            self.face = 1 if self.air_x > e.x else -1 if self.air_x < e.x else 0
        return 'move'

    def _settle(self, g, here, speed, dt):
        """닿을 수 없는 주인공에 가장 가까운 칸에 선다 (그 칸 가운데로 맞춘 뒤 멈춘다)."""
        x = g.node_x(here)
        if abs(self.e.x - x) > T * 0.6:
            self._walk_to(x, speed, dt, 'move', None)
        else:
            self.e.vx = 0.0
        return 'unreachable'

    def _walk_to(self, tx, speed, dt, status, edge, overshoot=False):
        e = self.e
        dx = tx - e.x
        if edge is not None:
            if self.edge != edge:
                self.edge_time = 0.0
            self.edge = edge
        self.edge_time += dt
        if abs(dx) <= ARRIVE and not overshoot:
            e.vx = 0.0
            return status
        d = 1 if dx > 0 else -1
        e.vx = d * min(speed, abs(dx) / max(dt, 1e-3))
        if overshoot and abs(dx) <= ARRIVE:
            e.vx = d * speed * 0.5
        self.face = d
        import devices
        if devices.hazard_at(e.x + d * (e.hb_w / 2 + config.HAZARD_LOOKAHEAD), e.y, e.y + e.hb_h):
            e.vx = 0.0                                      # 켜진 증기·레이저 앞에서는 꺼질 때까지 기다린다
        return status

    def _air(self, dt):
        """공중: 뛰는 중이면 꼭대기 높이까지는 옆이 막힌 동안 곧게 오르고, 그다음 목표 x로. 떨어지는 중이면 목표 x로."""
        e = self.e
        if self.air_x is None:
            return 'move'
        g = self.graph
        tx = self.air_x
        dx = tx - e.x
        d = 1 if dx > 0 else -1
        air = g.air if g is not None else e._speed()
        if self.jump is not None and g is not None:
            top = self.jump[2]
            if e.y < top - 2 and e.vy > 0:
                ahead = e.x + d * min(abs(dx), air * 0.12)
                if not g.free(ahead, ahead, e.y, top):
                    e.vx = 0.0
                    return 'move'
        if abs(dx) <= 2:
            e.vx = 0.0
        else:
            e.vx = d * min(air, abs(dx) / max(dt, 1e-3))
            self.face = d
        return 'move'
