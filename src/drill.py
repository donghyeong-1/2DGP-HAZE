"""조작 익히기 (T4 2026-12-14). 연습장 방에서 한 단계씩 실제로 해 보며 조작을 익힌다.

사용자 (12/14): "키 알려주는 그런 튜토리얼도 없으면 추가하자." 지금까지는 안내 카드(tutorial.py)가 처음 그 상황에 몇 초 떴다
사라질 뿐이라 차징·내려찍기·대시 무적·교체기·물약·장전을 해 보는 곳이 없었다(지휘 쪽 해석).

- 단계마다 화면 위 가운데에 지금 누를 키(키 설정·게임패드를 따른다)와 한 줄 설명이 뜬다. 그 동작을 실제로 하면 칸이 차고
  모든 칸이 차면 다음 단계로 넘어간다. 다른 동작으로는 넘어가지 않는다. REMIND_AFTER초 동안 못 하면 한 줄을 더 짚어 준다.
- 동작은 플레이어·무기의 상태를 매 프레임 살펴 알아챈다(observe). 전투 규칙·수치는 건드리지 않는다.
- 연습장의 보호를 그대로 쓴다: 쓰러지지 않고(player.no_death), 게이지가 0·100에 닿지 않는다. 강화 단계에서는 게이지를 채워 준다.
- 무기는 철파이프 한 칸으로 시작하고(차징·내려찍기 같은 기본기를 같은 무기로), 교체 단계에서 둘째 칸에 쌍권총을 준다.
  장전 단계는 그때 쌍권총을 들고 있을 때만 나온다. 끝나거나 건너뛰면 은신처를 새로 연다(저장된 무기 구성 그대로).
- 언제든 건너뛸 수 있다: 키보드 F2(키 설정에 넣을 수 없는 키라 다른 동작과 겹치지 않는다), 패드 Back. 화면 아래에 늘 보인다.
- 마치면 저장에 'drill': 'done'. 그 사람에게는 '조작' 안내 카드를 띄우지 않는다(tutorial.wanted).
- 권유: 새 저장(판을 한 번도 끝내지 않음)으로 타이틀의 '게임 시작'을 처음 누르면 한 번 묻는다(drill_ask_mode). 설정의 '처음 안내'를
  끄면 묻지 않는다. 다시 하려면 타이틀의 '조작 익히기', 연습 메뉴의 '조작 익히기'.
글은 한 줄 TEXT_MAX자 안. 그리기는 Drill.draw만 화면을 쓴다.
"""
import config
import keybinds

REMIND_AFTER = 8.0        # 이 시간 동안 못 하면 한 줄을 더 보인다
STEP_HOLD = 0.9           # 단계를 마친 뒤 다 찬 칸을 보여 주는 시간
FINISH_TIME = 2.6         # 마지막 단계 뒤 '마쳤습니다'를 보여 주는 시간
TEXT_MAX = 46             # 한 줄 글자 수 (tutorial.py와 같은 규칙)
HIGH_JUMP = 200           # '높이 뛰기': 한 번 뛰어 오른 높이(px). 끝까지 누르면 약 225, 짧게 누르면 이보다 낮다
MOVE_EACH = 160           # '왼쪽·오른쪽': 땅 위에서 그쪽으로 간 거리(px)
ENHANCE_GAUGE = 80        # 강화 단계에서 채워 주는 게이지
SECOND_WEAPON = 'pistol'  # 교체 단계에서 둘째 칸에 주는 무기 (장전 단계를 보이려고)
SKIP_PAD_BUTTON = 'back'
PAD_RELOAD = 'R스틱 누르기'   # 패드 장전: 같은 단계 묶음의 '겨누기 R스틱'과 헷갈리지 않게

# (id, 이름, 키 토큰들, 한 줄 설명, 다시 짚는 줄, [(칸 id, 칸 이름)], 이 무기를 들었을 때만)
# 키 토큰: keybinds 동작 id, 또는 'attack'(좌클릭·X), 'aim'(마우스·R스틱), 'rclick'(우클릭, 패드에는 없음)
STEPS = (
    ('move', '이동', ('left', 'right'), '좌우로 움직입니다',
     '키를 누르고 있으면 그쪽으로 걷습니다', (('move_l', '왼쪽'), ('move_r', '오른쪽')), None),
    ('jump', '점프', ('jump',), '길게 누르면 높이 뜨고, 공중에서 한 번 더 뜁니다',
     '점프 키를 끝까지 누른 뒤, 떠 있을 때 한 번 더 누르세요', (('jump_high', '높이 뛰기'), ('jump_double', '2단 점프')), None),
    ('dash', '대시', ('dash', 'rclick'), '대시하는 동안은 맞지 않고 적을 뚫고 지나갑니다',
     '허수아비 바로 앞에서 그 너머로 대시하세요', (('dash_through', '허수아비 뚫고 지나가기'),), None),
    ('attack', '공격', ('aim', 'attack'), '겨눈 쪽으로 공격합니다',
     '허수아비 쪽을 겨누고 누르세요', (('hit3', '허수아비 세 번 치기'),), None),
    ('combo', '연타·차징', ('attack',), '이어 치면 3타까지, 꾹 누르면 차징 공격입니다',
     '박자에 맞춰 세 번 친 뒤, 누른 채로 기다리세요', (('combo3', '3타'), ('charge', '차징 공격')), None),
    ('air', '공중 공격', ('jump', 'attack', 'aim'), '공중에서 공격하고, 아래를 겨누면 내려찍습니다',
     '뛰어서 공격한 뒤, 다시 뛰어 발밑을 겨누고 누르세요', (('air', '공중 공격'), ('plunge', '내려찍기')), None),
    ('enhance', '강화', ('enhance', 'attack'), f'게이지 {config.ENHANCE_COST}%를 써서 다음 공격을 강화합니다',
     '강화 키를 누른 뒤 허수아비를 치세요', (('enh_use', '강화'), ('enh_hit', '강화 공격')), None),
    ('swap', '무기 교체', ('swap', 'weapon1', 'weapon2'), '둘째 칸에 쌍권총을 넣었습니다. 바꾸면 교체기가 나갑니다',
     '왼쪽에 보이는 키로 쌍권총을 드세요', (('swap', '쌍권총으로 교체'),), None),
    ('reload', '장전', ('reload',), '쌍권총은 장전 키로 탄창을 미리 채웁니다',
     '쌍권총을 든 채로 누르세요', (('reload', '장전'),), 'pistol'),
    ('potion', '물약', ('potion',), '물약을 마시면 체력이 찹니다',
     '화면 왼쪽 위 체력 아래의 병이 물약입니다', (('potion', '물약 마시기'),), None),
    ('pickup', '줍기', ('interact',), '진열대 앞에서 누르면 줍습니다. 사람에게 말을 걸 때도 씁니다',
     '물약이 놓인 진열대 앞으로 가서 누르세요', (('pickup', '물약 줍기'),), None),
)
IDS = tuple(s[0] for s in STEPS)
FINISH_TITLE = '조작 익히기를 마쳤습니다'
FINISH_LINE = '은신처로 돌아갑니다'
FINISH_AGAIN = "다시 하려면 타이틀이나 연습 메뉴에서 '조작 익히기'를 선택하세요"
PICKUP_DESC = '물약 한 병을 채웁니다'    # 줍기 단계의 진열대 설명 (보통 물약 설명의 '(정비방 전용)'은 이 방과 맞지 않는다)
CLEAR_SOUND = 'ui_select'                # 단계의 칸이 다 찼을 때 (칸 하나는 ui_value)
CLEAR_MARK = '완료'                      # 단계의 칸이 다 찼을 때 머리 줄 끝에 붙는 표시
SKIP_LABEL = '건너뛰기'

current = None            # 지금 진행 중인 Drill (없으면 None). play_mode·tutorial·practice가 본다


def key_label(token):
    """키 토큰 -> 화면 글자 (지금 장치·키 설정). 패드에 없는 것은 None."""
    import input_device
    pad = input_device.is_pad()
    if token == 'attack':
        return input_device.PAD_LABELS['attack'] if pad else '좌클릭'
    if token == 'aim':
        return 'R스틱' if pad else '마우스'
    if token == 'rclick':
        return None if pad else '우클릭'
    if token == 'reload' and pad:
        return PAD_RELOAD
    return keybinds.label(token, first=True)


def key_labels(tokens):
    """키 토큰들 -> 겹치지 않는 글자 목록 (패드의 LB 셋은 하나)."""
    out = []
    for t in tokens:
        s = key_label(t)
        if s and s not in out:
            out.append(s)
    return out


def skip_label():
    import input_device
    return 'Back' if input_device.is_pad() else 'F2'


# ----- 권유 (저장) -----
def should_offer():
    """새 저장(판을 한 번도 끝내지 않았고 권한 적 없음)이고 '처음 안내'가 켜져 있으면 True."""
    import meta
    import options
    meta.ensure_loaded()
    s = meta.state
    if not options.show_hints or s.get('drill') is not None:
        return False
    return s.get('runs', 0) == 0 and s.get('escapes', 0) == 0 and not s.get('beaten')


def mark(value):
    """저장에 적는다: 'offered'(물었다·건너뛰었다) / 'done'(마쳤다). 'done'은 덮어쓰지 않는다."""
    import meta
    meta.ensure_loaded()
    if meta.state.get('drill') == 'done' and value != 'done':
        return
    meta.state['drill'] = value
    meta.save()


def finished_before():
    import meta
    meta.ensure_loaded()
    return meta.state.get('drill') == 'done'


class Drill:
    """연습장에서 도는 조작 익히기. UI 층 객체(update·draw). play_mode가 start로 만든다."""

    def __init__(self, player, stage):
        self.player, self.stage = player, stage
        self.index = -1
        self.got = set()
        self.time = 0.0            # 이번 단계에 머문 시간
        self.hold = 0.0            # 단계를 마친 뒤 남은 보여 주기 시간
        self.finish_left = 0.0
        self.finished = False
        self.skipped = False
        self.want_exit = False     # play_mode가 보고 은신처를 새로 연다
        self.reminded = False
        self.pad_prev = False
        self.pedestal = None
        self._takeoff = None
        self._dash_sides = None
        self._move = [0.0, 0.0]
        self._last_x = player.x
        self._hits0 = 0
        self._potions0 = 0
        self._prepare_player()
        self.next_step()

    # ----- 진행 -----
    def _prepare_player(self):
        p = self.player
        p.no_death = True
        if hasattr(p.weapon, 'on_put_away'):
            p.weapon.on_put_away()
        from weapon import WEAPONS
        p.weapons = [WEAPONS['pipe'](p), None]          # 기본기는 철파이프 한 칸으로 (교체 단계에서 둘째 칸을 준다)
        p.slot, p.weapon = 0, p.weapons[0]
        p.hp = p.max_hp

    def step(self):
        return STEPS[self.index] if 0 <= self.index < len(STEPS) else None

    def step_id(self):
        s = self.step()
        return s[0] if s else None

    def goals(self):
        s = self.step()
        return s[5] if s else ()

    def visible_steps(self):
        """화면의 '3 / 11'에 쓰는 단계 수 (무기 조건 단계도 센다)."""
        return len(STEPS)

    def _applies(self, s):
        only = s[6]
        return only is None or getattr(self.player.weapon, 'weapon_id', None) == only

    def next_step(self):
        """다음 단계로 (조건이 맞지 않는 단계는 건너뛴다). 없으면 마친다."""
        self.index += 1
        while self.index < len(STEPS) and not self._applies(STEPS[self.index]):
            self.index += 1
        if self.index >= len(STEPS):
            self.finish()
            return
        self.got = set()
        self.time = self.hold = 0.0
        self.reminded = False
        self._setup(STEPS[self.index][0])

    def _setup(self, sid):
        """그 단계에 맞게 놓는다 (게이지·체력·무기·진열대). 무기의 '마지막 공격' 표시를 지워 새로 한 것만 센다."""
        import practice
        p = self.player
        w = p.weapon
        w.last_kind, w.last_enhanced = None, False
        self._takeoff = None
        self._dash_sides = None
        self._move = [0.0, 0.0]
        self._last_x = p.x
        self._hits0 = practice.hits
        self._combo_prev = getattr(w, 'combo', 0)
        self._combo_run = 0
        if sid == 'enhance':
            practice.set_gauge(p, ENHANCE_GAUGE)
        elif sid == 'swap':
            from weapon import WEAPONS
            if p.weapons[1] is None or p.weapons[1].weapon_id != SECOND_WEAPON:
                p.weapons[1] = WEAPONS[SECOND_WEAPON](p)
        elif sid == 'reload':
            w.ammo = min(getattr(w, 'ammo', 0), 2)          # 탄창이 차 있으면 장전이 시작되지 않는다
        elif sid == 'potion':
            p.hp = max(1, p.max_hp - 40)
            p.potions = max(1, p.potions)
            p.potion_cool = 0.0
        elif sid == 'pickup':
            p.potions = min(p.potions, config.POTION_MAX - 1)
            self._spawn_pedestal()
        self._potions0 = p.potions

    def _spawn_pedestal(self):
        import game_world
        from pedestal import Pedestal
        p, room = self.player, self.stage.room
        x = p.x + 300 * (1 if p.x < room.width / 2 else -1)
        x = int(min(max(x, config.TILE * 3), room.width - config.TILE * 3)) // 2 * 2
        ped = Pedestal(x, config.TILE * 2, 'heal', 'gold')
        ped.player, ped.slot = p, -1
        ped.desc_text = PICKUP_DESC
        self.pedestal = ped
        self.stage.pedestals.append(ped)
        game_world.add_object(ped, game_world.LAYER_TILES)

    def finish(self):
        self.finished = True
        self.finish_left = FINISH_TIME
        mark('done')
        import assets
        assets.play_sound('ui_start')

    def skip(self):
        """건너뛰기: 마친 것으로 적지 않고 은신처로 (다시 권하지는 않는다)."""
        if self.want_exit:
            return
        self.skipped = True
        mark('offered')
        self.want_exit = True

    # ----- 알아채기 -----
    def note(self, goal):
        """칸 하나를 채운다 (이번 단계의 칸일 때만). 마지막 칸이면 단계 완료 소리."""
        if goal in {g for g, _n in self.goals()} and goal not in self.got:
            self.got.add(goal)
            import assets
            assets.play_sound(CLEAR_SOUND if self.cleared() else 'ui_value')

    def cleared(self):
        """이번 단계의 칸이 다 찼는가 (다음 단계로 넘어가기 전 STEP_HOLD초 동안 True)."""
        goals = {g for g, _n in self.goals()}
        return bool(goals) and goals <= self.got

    def observe(self):
        """플레이어·무기의 지금 상태를 보고 이번 단계의 칸을 채운다."""
        import practice
        p = self.player
        w = p.weapon
        sid = self.step_id()
        dx = p.x - self._last_x
        self._last_x = p.x
        if sid == 'move' and p.on_ground and p.state != 'DASH':
            if dx < 0:
                self._move[0] += -dx
            elif dx > 0:
                self._move[1] += dx
            if self._move[0] >= MOVE_EACH:
                self.note('move_l')
            if self._move[1] >= MOVE_EACH:
                self.note('move_r')
        elif sid == 'jump':
            if p.on_ground:
                self._takeoff = p.y
            elif self._takeoff is not None:
                if p.jump_count == 1 and p.y - self._takeoff >= HIGH_JUMP:
                    self.note('jump_high')
                if p.jump_count >= 2:
                    self.note('jump_double')
        elif sid == 'dash':
            self._observe_dash()
        elif sid == 'attack':
            if practice.hits - self._hits0 >= 3:
                self.note('hit3')
        elif sid == 'combo':
            combo = getattr(w, 'combo', 0)
            if combo != self._combo_prev:                   # 이 단계에서 휘두른 것만 센다 (앞 단계에서 이어진 연타는 빼고)
                if combo == self._combo_prev + 1 and self._combo_run > 0:
                    self._combo_run += 1
                else:
                    self._combo_run = 1 if combo else 0
                self._combo_prev = combo
            if self._combo_run >= 3:
                self.note('combo3')
            if w.last_kind == 'charge':
                self.note('charge')
        elif sid == 'air':
            if w.last_kind in ('spin', 'plunge', 'charge_plunge'):
                self.note('air')
            if w.last_kind in ('plunge', 'charge_plunge'):
                self.note('plunge')
        elif sid == 'enhance':
            if p.gauge.enhance_level > 0 and 'enh_use' not in self.got:
                self.note('enh_use')
                self._hits0 = practice.hits
            if w.last_enhanced and 'enh_use' in self.got and practice.hits > self._hits0:
                self.note('enh_hit')                        # 강화한 공격이 허수아비에 맞았다 (허공은 세지 않는다)
            if p.gauge.enhance_level == 0 and p.gauge.value < config.ENHANCE_COST:
                practice.set_gauge(p, ENHANCE_GAUGE)        # 헛되이 써도 다시 할 수 있게
        elif sid == 'swap':
            if getattr(p.weapon, 'weapon_id', None) == SECOND_WEAPON:
                self.note('swap')
        elif sid == 'reload':
            if getattr(w, 'reloading', False):
                if w.ammo > 0:                              # 다 쏴서 저절로 하는 장전(탄 0)은 장전 키가 아니다
                    self.note('reload')
            elif getattr(w, 'weapon_id', None) == 'pistol' and w.ammo >= config.PISTOL_MAG:
                w.ammo = 2                                  # 탄창이 가득하면 장전 키가 듣지 않는다
        elif sid == 'potion':
            if p.potions < self._potions0:
                self.note('potion')
        elif sid == 'pickup':
            if self.pedestal is not None and self.pedestal.gone:
                self.note('pickup')

    def _observe_dash(self):
        """대시하는 동안 허수아비의 반대편으로 지나갔는가 (몸 높이가 비슷한 허수아비만)."""
        import practice
        p = self.player
        if p.state != 'DASH':
            self._dash_sides = None
            return
        dummies = [d for d in practice.dummies() if abs(d.y - p.y) < 160]
        if self._dash_sides is None:
            self._dash_sides = {id(d): p.x > d.x for d in dummies}
            return
        for d in dummies:
            before = self._dash_sides.get(id(d))
            if before is not None and before != (p.x > d.x):
                self.note('dash_through')

    def on_interact(self):
        """연습장에서 상호작용 키 (조작 익히기 중에는 연습 메뉴 대신): 진열대 앞이면 줍는다."""
        ped = self.pedestal
        p = self.player
        if ped is None or ped.gone or not ped.near(p):
            return False
        import items
        if not items.can_take(p, ped.item_id):
            return False
        text = getattr(ped, 'desc_text', None) or items.describe(p, ped.item_id)
        items.apply(p, ped.item_id)
        ped.gone = True
        if self.stage.on_pickup:
            self.stage.on_pickup(ped.item_id, text)
        return True

    # ----- 매 프레임 -----
    def _pad_skip(self):
        """패드 Back을 새로 눌렀는가 (패드가 없으면 False)."""
        try:
            import gamepad
            state = gamepad.read()
        except Exception:            # noqa: BLE001 (패드를 못 읽어도 조작 익히기는 계속)
            state = None
        down = state is not None and SKIP_PAD_BUTTON in state.buttons
        pressed = down and not self.pad_prev
        self.pad_prev = down
        return pressed

    def update(self, dt):
        if self.want_exit:
            return
        if self._pad_skip():
            self.skip()
            return
        if self.finished:
            self.finish_left -= dt
            if self.finish_left <= 0:
                self.want_exit = True
            return
        self.observe()
        if self.cleared():
            if self.hold <= 0:
                self.hold = STEP_HOLD
            else:
                self.hold -= dt
                if self.hold <= 0:
                    self.next_step()
            return
        self.time += dt
        if self.time >= REMIND_AFTER and not self.reminded:
            self.reminded = True

    # ----- 그리기 -----
    CARD_W, CARD_TOP = 1000, config.SCREEN_H - 214

    def lines(self):
        """화면에 보일 (머리, 설명, 다시 짚는 줄 또는 None). 테스트에서도 쓴다."""
        if self.finished:
            return '', FINISH_TITLE, FINISH_LINE
        s = self.step()
        if s is None:
            return '', '', None
        head = f'{self.index + 1} / {self.visible_steps()}   {s[1]}'
        if self.cleared():
            head += '   ' + CLEAR_MARK
        return head, s[3], (s[4] if self.reminded and not self.cleared() else None)

    def draw(self):
        """화면 위 가운데 안내 카드. 바탕은 불투명(H1 HUD 판과 같은 가는 선 + 어두운 바탕, 뒤가 비치지 않게).
        단계의 칸이 다 차면 테두리가 인광색으로 바뀌고 머리 줄 끝에 '완료'가 붙는다."""
        import game_world
        if game_world.quiet or self.want_exit:
            return
        import assets
        import hud_kit as kit
        import mist_menu as mm
        mist = kit.is_mist()
        head, line, remind = self.lines()
        W = config.SCREEN_W
        w = self.CARD_W
        h = 150 if (remind or self.finished) else 120
        x, top = (W - w) // 2, self.CARD_TOP
        y = top - h
        done = self.cleared()
        kit.hud_panel('panel', x, y, w, h, 'ph' if (done or self.finished) and mist else 'line', alpha=1.0)
        if self.finished:                                   # 마침: 큰 줄 하나와 그 아래 작은 줄 둘 (건너뛰기는 숨긴다)
            kit.text(W // 2, top - 46, line, mm.PH if mist else (236, 240, 246), center=True)
            kit.text(W // 2, top - 90, remind, mm.PH_TEXT if mist else (205, 215, 235), small=True, center=True)
            kit.text(W // 2, top - 122, FINISH_AGAIN, mm.PH_SOFT if mist else kit.FAINT, small=True, center=True)
            return
        kit.text(x + 30, top - 28, head, (mm.PH if done else mm.PH_SOFT) if mist else kit.FAINT, small=True)
        gx = x + w - 30
        for gid, name in reversed(self.goals()):            # 오른쪽 위: 칸 (찬 칸은 밝게)
            on = gid in self.got
            tw = assets.text_width(name, True)
            kit.text(gx - tw, top - 28, name, mm.PH if on else mm.PH_DIM_TEXT, small=True)
            bx = gx - tw - 22
            if on:
                assets.draw_rect_color(bx, top - 36, 12, 12, mm.PH)
            else:
                mm.frame(bx - 2, top - 38, 16, 16, 'ph_dim', well=False)
            gx = bx - 26
        kx = x + 30
        ky = top - 84
        for label in key_labels(self.step()[2]):
            kx += _keycap(kx, ky, label) + 10
        kx += 10
        kit.text(kx, ky + 15, line, mm.PH if mist else (236, 240, 246))
        if remind:
            kit.text(x + 30, ky - 30, remind, mm.PH_SOFT if mist else kit.FAINT, small=True)
        if done:                                            # 넘어가는 동안은 화면 아래 줄을 비운다 (얻은 띠와 겹치지 않게)
            return
        label = skip_label()                                # 건너뛰기: 화면 아래 가운데에 늘
        total = max(34, assets.text_width(label, True) + 16) + 10 + assets.text_width(SKIP_LABEL, True)
        sx = (W - total) // 2
        kw = _keycap(sx, 34, label)
        kit.text(sx + kw + 10, 34 + 15, SKIP_LABEL, mm.PH_SOFT if mist else kit.FAINT, small=True)


def _keycap(x, y, label):
    """키 하나 (mist면 가는 인광 테두리, 다른 스킨은 hud_kit.keycap). 폭을 돌려준다."""
    import hud_kit as kit
    if kit.is_mist():
        import mist_menu as mm
        return mm.keycap(x, y, label)
    return kit.keycap(x, y, label)


def start(player, stage):
    """연습장에서 조작 익히기를 시작한다 (play_mode가 부른다). 만든 Drill을 돌려준다."""
    global current
    current = Drill(player, stage)
    return current


def stop():
    global current
    current = None
