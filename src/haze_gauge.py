"""헤이즈 중독 게이지. 화면·입력과 무관한 순수 로직이라 단독으로 테스트할 수 있다."""
import config

# 구간 이름
DEAD = 'DEAD'
FADE = 'FADE'
NORMAL = 'NORMAL'
AWAKE = 'AWAKE'
CRITICAL = 'CRITICAL'
OVERLOAD = 'OVERLOAD'

_MULTIPLIERS = {
    FADE: config.MULT_FADE,
    NORMAL: config.MULT_NORMAL,
    AWAKE: config.MULT_AWAKE,
    CRITICAL: config.MULT_CRITICAL,
    OVERLOAD: config.MULT_NORMAL,
    DEAD: config.MULT_NORMAL,
}


class HazeGauge:
    def __init__(self, cap=config.GAUGE_CAP):
        self.cap = cap
        self.value = float(config.GAUGE_START)
        self.zone = self._zone_of(self.value)
        self.decay_interval = config.GAUGE_DECAY_INTERVAL
        self.enhance_cost = config.ENHANCE_COST
        self.cost_cut = 0          # 변이로 깎인 강화 비용 (mutations 'tide_cost')
        self.enhance_time_mult = 1.0   # 강화 준비 시간 배율 (강화 계열 시너지)
        self.filters = []          # 바뀌는 양을 고치는 함수 목록: f(게이지, 양) -> 양 (변이 시너지)
        self.gain_mult = 1.0       # 적중·처치로 얻는 양의 배율 (저주 '메마름', src/curse.py)
        self.rescue = None         # 0이 되는 순간 한 번 부르는 함수: f(게이지) -> 버텼으면 True (변이 '마지막 숨')
        self.enhance_timer = 0.0   # 강화 일격 준비가 남은 시간 (0이면 준비 안 됨)
        self.enhance_level = 0     # 쌓인 강화 단계 (0~ENHANCE_MAX_LEVEL). E를 누를 때마다 +1, 공격 한 번에 모두 쓰인다
        self.stun_timer = 0.0      # 오버로드 기절 남은 시간
        self._timer = 0.0          # 감소/상승 주기 타이머
        self._high_haze = False
        self.listeners = []        # 이벤트 수신 함수 목록: f(name, gauge)
        self.change_listeners = []  # 값이 바뀔 때마다 부르는 함수 목록: f(delta, reason) (화면에 +3 같은 글자를 띄울 때)
        # W-E 게이지 구슬 (2026-11-29): orb_spawner가 있으면 타격·처치로 오르는 양은 '날아오는 중' 장부(pending)에 넣고
        # 구슬이 닿을 때(absorb) 반영한다. f(게이지, [구슬 id], reason)이 구슬을 띄운다 (src/gauge_orbs.py). 없으면 예전처럼 바로.
        self.orb_spawner = None
        self.pending = {}          # 구슬 id -> [양, reason, 지난 시간]
        self._orb_id = 0
        self.overloads = 0         # 오버로드가 난 횟수 (E 강화가 오버로드로 끝났는지 알려고, F2 1-2)

    # ----- 구간 판정 -----
    def _zone_of(self, value):
        if value <= 0:
            return DEAD
        if value >= self.cap:
            return OVERLOAD
        if value >= self.cap - config.CRITICAL_MARGIN:
            return CRITICAL
        if value >= config.ZONE_NORMAL_MAX:
            return AWAKE
        if value >= config.ZONE_FADE_MAX:
            return NORMAL
        return FADE

    def _emit(self, name):
        for f in self.listeners:
            f(name, self)

    def _set_zone(self, zone):
        if zone != self.zone:
            old, self.zone = self.zone, zone
            self._emit('zone:' + zone)
            return old
        return None

    # ----- 증감 (모든 변화는 여기를 거친다) -----
    def add(self, delta, reason=''):
        if self.zone == DEAD:
            return
        if delta < 0 and reason in config.EASY_GAUGE_LOSS_REASONS:
            import options
            delta *= options.gauge_loss_mult()          # v8 초보자 모드: 피격·시간 경과로 줄어드는 양만 완화
        if delta > 0 and reason in ('hit', 'kill'):
            delta *= self.gain_mult
        for f in self.filters:
            delta = f(self, delta)
        if delta > 0 and reason in config.ORB_REASONS and self.orb_spawner is not None:
            self._defer(delta, reason)              # 양은 지금 정해 두고(배율·변이 필터까지), 구슬이 닿을 때 더한다
            return
        self._apply(delta, reason)

    def _apply(self, delta, reason):
        """정해진 양을 실제로 더하고 사망·오버로드·구간을 판정한다 (add와 구슬 흡수가 함께 쓴다)."""
        self.value += delta
        for f in self.change_listeners:
            f(delta, reason)
        if self.value <= 0 and self.pending:        # 0%가 되려는 순간 날아오는 구슬이 있으면 먼저 흡수한다 (때리고도 죽는 일이 없게)
            self._flush_into_value()
        if self.value <= 0 and self.rescue is not None and self.rescue(self):
            self._set_zone(self._zone_of(self.value))
            return
        if self.value <= 0:
            self.value = 0.0
            self._set_zone(DEAD)
            self._emit('dead')
            return
        zone = self._zone_of(self.value)
        if zone == OVERLOAD:
            self.overloads += 1
            self._set_zone(OVERLOAD)
            self._emit('overload')
            self.stun_timer = config.OVERLOAD_STUN
            self.value = float(config.OVERLOAD_RESET)
            zone = self._zone_of(self.value)
        self._set_zone(zone)

    # ----- W-E 게이지 구슬 장부 -----
    @property
    def pending_total(self):
        return sum(e[0] for e in self.pending.values())

    def _defer(self, amount, reason):
        """1%당 구슬 하나 (끝수는 마지막 구슬에). 한 번에 ORB_BURST_MAX개, 날아가는 것까지 ORB_SCREEN_MAX개까지:
        넘는 양은 마지막 구슬(자리가 없으면 가장 최근에 날아가는 구슬)에 합친다. 합은 언제나 amount 그대로다."""
        room = config.ORB_SCREEN_MAX - len(self.pending)
        if room <= 0:
            newest = max(self.pending)
            self.pending[newest][0] += amount
            return
        n = max(1, min(int(amount + 1e-9), config.ORB_BURST_MAX, room))
        parts = [1.0] * (n - 1) + [amount - (n - 1)]
        ids = []
        for part in parts:
            self._orb_id += 1
            self.pending[self._orb_id] = [part, reason, 0.0]
            ids.append(self._orb_id)
        self.orb_spawner(self, ids, reason)

    def absorb(self, orb_id):
        """구슬 하나가 주인공에게 닿았다: 그 양을 더한다. 이미 들어온(또는 없는) 구슬이면 None."""
        entry = self.pending.pop(orb_id, None)
        if entry is None or self.zone == DEAD:
            return None
        self._apply(entry[0], entry[1])
        return entry[0]

    def flush(self):
        """날아오는 구슬의 양을 모두 지금 더한다 (방을 옮길 때)."""
        for orb_id in sorted(self.pending):
            self.absorb(orb_id)

    def _flush_into_value(self):
        """사망 판정 직전: 날아오는 양을 판정 없이 값에 바로 더한다 (그 뒤 판정은 _apply가 이어서 한다)."""
        for orb_id in sorted(self.pending):
            amount, reason, _age = self.pending.pop(orb_id)
            self.value += amount
            for f in self.change_listeners:
                f(amount, reason)

    def _pull_pending(self, need):
        """날아오는 구슬에서 need만큼을 판정 없이 값으로 당겨 온다 (오래된 구슬부터, 마지막 것은 일부만).
        다 들어간 구슬은 장부에서 빠지고(그 구슬이 닿아도 아무 일 없다), 일부만 빠진 구슬은 남은 양을 그대로 가져온다."""
        for orb_id in sorted(self.pending):
            if need <= 1e-9:
                break
            entry = self.pending[orb_id]
            take = min(need, entry[0])
            entry[0] -= take
            need -= take
            self.value += take
            for f in self.change_listeners:
                f(take, entry[1])
            if entry[0] <= 1e-9:
                del self.pending[orb_id]

    def age_orbs(self, dt):
        """구슬 나이만 센다 (게이지가 줄지 않는 은신처·연습장에서도 사라진 구슬의 양이 들어오게, F2 1-12)."""
        if self.pending and self.zone != DEAD:
            self._age_pending(dt)

    def _age_pending(self, dt):
        late = []
        for orb_id, entry in self.pending.items():
            entry[2] += dt
            if entry[2] >= config.ORB_MAX_AGE:
                late.append(orb_id)
        for orb_id in sorted(late):
            self.absorb(orb_id)

    def set_value(self, value, reason='set'):
        """값을 바로 맞춘다 (v8 헤이즈 샘). 변이 필터를 거치지 않고, 사망·오버로드가 되지 않는 범위(1 ~ 한계-1) 안에서만."""
        if self.zone == DEAD:
            return
        value = max(1.0, min(self.cap - 1.0, float(value)))
        delta = value - self.value
        self.value = value
        for f in self.change_listeners:
            f(delta, reason)
        self._set_zone(self._zone_of(self.value))

    def drain(self, amount, floor=config.GAUNTLET_FLOOR):
        """건틀릿 충전용 감소. floor 아래로는 내려가지 않는다."""
        room = self.value + self.pending_total - floor   # W-E: 날아오는 구슬 몫까지 태울 수 있다
        if room > 0:
            take = min(amount, room)
            short = take - (self.value - floor)          # F2 1-10: 값만으로는 floor 아래가 되는 몫은 날아오는 구슬에서 먼저 당겨 온다
            if short > 1e-9:
                self._pull_pending(short)
            self.add(-take, 'drain')

    # ----- 시간 경과 -----
    def tick(self, dt, high_haze=False):
        if self.zone == DEAD:
            return
        if self.pending:
            self._age_pending(dt)                  # 사라진 구슬의 양도 늦어도 ORB_MAX_AGE 뒤에는 들어온다
        self.enhance_timer = max(0.0, self.enhance_timer - dt)
        if self.enhance_timer <= 0:
            self.enhance_level = 0                 # 준비 시간이 지나면 쌓인 단계가 모두 사라진다
        self.stun_timer = max(0.0, self.stun_timer - dt)
        if high_haze != self._high_haze:
            self._high_haze = high_haze
            self._timer = 0.0
        self._timer += dt
        interval = config.HIGH_HAZE_INTERVAL if high_haze else self.decay_interval
        amount = config.HIGH_HAZE_AMOUNT if high_haze else -config.GAUGE_DECAY_AMOUNT
        while self._timer >= interval and self.zone != DEAD:
            self._timer -= interval
            self.add(amount, 'haze' if high_haze else 'decay')

    # ----- E 강화 -----
    @property
    def enhance_min(self):
        return self.cost + config.ENHANCE_FLOOR

    @property
    def cost(self):
        """지금 E 한 번의 값 (변이로 깎인 만큼 뺀다)."""
        return max(1, self.enhance_cost - self.cost_cut)

    @property
    def enhanced(self):
        return self.enhance_level > 0 and self.enhance_timer > 0

    def can_enhance(self):
        """한 단계 더 쌓을 수 있는가: 최대 단계 미만이고, 쓰고 나서도 ENHANCE_FLOOR 이상 남는다."""
        return (self.zone != DEAD and self.enhance_level < config.ENHANCE_MAX_LEVEL
                and self.value + self.pending_total >= self.enhance_min)       # W-E: 날아오는 구슬까지 친다

    def consume_enhance(self):
        """강화 공격을 썼다: 쌓인 단계를 모두 쓴다 (강화는 1회성)."""
        self.enhance_timer = 0.0
        self.enhance_level = 0

    def use_enhance(self):
        """E: 게이지 enhance_cost를 내고 강화 단계를 하나 쌓는다. 준비 시간은 처음부터 다시 잰다.
        F2 1-2: 날아오는 구슬의 양은 판정 없이 값에 합친 뒤 비용을 빼고 한 번에 판정한다 (E는 게이지를 태워 오버로드를 피하는 것.
        구슬을 하나씩 흡수하면 비용을 내기 전에 오버로드가 터졌다). 그래도 오버로드가 나거나 0이 되면 강화하지 않는다."""
        if not self.can_enhance():
            return False
        self._flush_into_value()
        before = self.overloads
        self.add(-self.cost, 'enhance')
        if self.zone == DEAD or self.overloads != before:
            return False
        self.enhance_level += 1
        self.enhance_timer = config.ENHANCE_TIME * self.enhance_time_mult
        return True

    # ----- 구간 배율 -----
    def zone_multipliers(self):
        attack, speed = _MULTIPLIERS[self.zone]
        return {'attack': attack, 'speed': speed}
