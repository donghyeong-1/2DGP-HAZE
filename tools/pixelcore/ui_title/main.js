// @ts-check
// 《헤이즈》 UX1 타이틀 배경: 비 오는 밤의 슬럼을 위 들보의 감시 카메라가 내려다본 장면 (계획은 DECISIONS.md).
// 같은 장면을 빛 상태만 바꿔 찍는다 (tools/bake_ui.py title이 합친다):
//   ?light=night            평소 (게임의 기본 배경)
//   ?light=flash&bolt=1..3  번쩍: 번개 자리 쪽 위에서 센 찬빛, 밝은 하늘 (줄기 그림은 게임 쪽 PixelLab 조각을 얹는다)
//   ?light=glow             잔광: 평소보다 하늘·찬빛이 한 단 밝다 (게임이 불투명도를 줄이며 덮는다)
//   ?light=night&flick=k    등불 깜빡임 k번째 프레임 (등 세기만 다르다. 게임은 평소 판과 다른 px만 얹는다)
// 960x540 = 게임 화면의 절반(도트 2px). 좌표는 그림 px, y는 아래로.
import {
  createApp, setFrame, withUrlEnv, bakeScene, layerStack, buildPalette, paletteBudget, registerPalette, hexToLinear, rampFrom,
  mixRamps, paintSurface, shapeRect, shapeFn, shapePoly, shapeEdge, formBevel, formPlane, formRound, formRidged,
  patternOf, patternSum, OCC_CAST, Z, bakeOcclusion, hash2, valueNoise, mergeEnv, keyLight,
} from './engine/pixelcore.js';

const Q = new URLSearchParams(globalThis.location?.search ?? '');
const LIGHT = Q.get('light') || 'night';
const BOLT = Number(Q.get('bolt') || 1);
const FLICK = Number(Q.get('flick') ?? -1);
const FLASH = LIGHT === 'flash', GLOW = LIGHT === 'glow';
const W = 960, H = 540;
setFrame(W, H);

// ---------------------------------------------------------------- 색 (어두움 -> 밝음). HUD 남색·캐릭터 푸른 회색 쪽, 채도는 낮게
const STEEL = rampFrom([0x07090e, 0x141a24, 0x252d3a, 0x3a4352, 0x56606f, 0x7c8594], 9);   // 들보·관·쇠줄
const ROOF = rampFrom([0x080b12, 0x151c29, 0x243042, 0x36445a, 0x4d5d74, 0x6c7d93], 9);    // 젖은 골함석 지붕
const PLANK = rampFrom([0x0a0a0d, 0x1b1a1f, 0x2c2a2f, 0x403b3e, 0x564e4e, 0x6d6460], 8);   // 판잣집 벽 판자 (바랜 회갈)
const RUST = rampFrom([0x0e0908, 0x281813, 0x42271c, 0x5d3a28, 0x7a5136], 7);             // 녹 덧댄 판
const WALL = rampFrom([0x070a10, 0x111724, 0x1c2537, 0x29354b, 0x384660], 7);             // 먼 성벽 (안개 속)
const TOWERR = rampFrom([0x05070c, 0x0b0f18, 0x141b29, 0x1f293b], 6);                     // 감시탑: 밝은 수평선 띠 앞 어두운 실루엣
const FARH = rampFrom([0x080c16, 0x111a2c, 0x1b2842, 0x283a5a, 0x34486a], 6);             // 먼 판자촌 앞 단·메뉴 뒤 뒷줄 (안개 속)
const FARB = rampFrom([0x0f1626, 0x18243a, 0x22324f, 0x2e4264, 0x3a5074], 6);             // 먼 판자촌 뒤 단 (더 옅고 푸르다)
const TIN = rampFrom([0x090c12, 0x161d27, 0x252f3c, 0x384452, 0x4f5b6a, 0x6a7686], 8);   // 함석 판 (푸른 회색)
const PLY = rampFrom([0x0b0b0d, 0x1d1b1c, 0x302c2a, 0x45403b, 0x5c5550], 7);             // 합판 (바랜 회갈)
const NEAR = rampFrom([0x030408, 0x080b12, 0x0f141e, 0x18202d], 5);                       // 땅 (가장 어둡다)
const LAMP = rampFrom([0x6a3410, 0xc46d1c, 0xf5a845, 0xffe2a0], 5);                       // 등 몸
const WIN = rampFrom([0x4a2410, 0x9a5418, 0xe09440, 0xf7cc80], 4);                        // 창 불빛
const HAZE = rampFrom([0x0b3a3c, 0x16706c, 0x2bb2a6, 0x7ef0e0], 5);                       // 헤이즈 배기관 김 (청록 = 헤이즈)
const SKY_N = rampFrom([0x04060d, 0x080d1a, 0x0d1528, 0x152038, 0x1f2c48, 0x2a3a58], 8);  // 밤 폭풍 하늘
const SKY_F = rampFrom([0x5c6890, 0x7d8ab4, 0x9aa8d2, 0xb0bee8, 0xc6d2f4], 7);            // 번쩍일 때 하늘

// 빛 (선형 rgb)
const LAMP_C = hexToLinear(0xffb766), WIN_C = hexToLinear(0xffa955), HAZE_C = hexToLinear(0x5fe8da);
const BOLT_C = hexToLinear(0xc8d6ff), NIGHT_C = hexToLinear(0x8ea4d8);
// 번개 자리 (그림 px x. 게임 tools/make_ui_mist.py BOLT_SPOTS/BOLT_END의 줄기 아래 끝을 절반으로): 1 가운데 오른쪽, 2 가운데 왼쪽, 3 오른쪽
const BOLT_X = { 1: 548, 2: 380, 3: 808 }[BOLT] ?? 548;

const stack = layerStack({ planes: 2, sky: true, haze: { color: FLASH ? 0x56648c : 0x34476e, from: 0.25, to: 0.7 } });
const [L_FAR, L_WALL] = stack.planes;                 // bg1 먼 판자촌 / bg2 성벽·탑. 가까운 판자촌은 놀이 판(surface)에 둔다: 등·창 빛이 닿게
const zS = Z.SURFACE;
const rnd = (/** @type {number} */ a, /** @type {number} */ b, /** @type {number} */ s) => hash2(a, b, s);

// 감시탑 탐조등 빛줄기: 탑 꼭대기에서 오른쪽 위로 뻗는 쐐기. 가운데일수록 한 단 더 밝다 (계단식 두 단, 반투명 없음)
const TOWER = [262, 168];
function beam(/** @type {number} */ x, /** @type {number} */ y) {
  const dx = x - TOWER[0], dy = TOWER[1] - y;
  if (dx < 8 || dy < -4) return 0;
  const ang = Math.atan2(dy, dx), mid = 0.42, half = 0.06 + Math.min(0.03, dx / 9000);
  const off = Math.abs(ang - mid);
  if (off > half) return 0;
  const d = Math.hypot(dx, dy);
  if (d > 300) return 0;
  return off < half * 0.4 && d < 200 ? 2 : 1;
}

// ---------------------------------------------------------------- 하늘: 폭풍 구름 띠 (하늘은 빛을 받지 않는다: 상태마다 칠한다)
function paintSky(/** @type {any} */ L) {
  const R = FLASH ? SKY_F : SKY_N;
  L.brush({ z: 0.99, occ: 0 });
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    // 수평선(y 250) 쪽이 조금 밝고, 구름 덩어리는 가로로 길게
    const t = Math.min(1, Math.max(0, (y - 20) / 260));
    const n = valueNoise(x / 170, y / 16, 3) * 0.75 + valueNoise(x / 60, y / 7, 4) * 0.25;
    let k = 2.0 + t * 3.2 + (n - 0.5) * 1.8;
    k += Math.max(0, 1 - Math.abs(y - 232) / 60) * 1.6;               // 성벽 뒤 수평선 띠 (먼 도시 불빛이 낮은 구름에 비친다)
    if (FLASH) k = 3.6 + (n - 0.5) * 3.2 - t * 0.6 + Math.max(0, 1 - Math.abs(x - BOLT_X) / 260) * 1.4;
    if (GLOW) k += 0.8;
    let step = Math.max(0, Math.min(R.length - 1, Math.round(k)));
    const b = FLASH ? 0 : beam(x, y);                                    // 탐조등: 구름 무늬 없이 깨끗한 두 단 쐐기
    if (b) step = Math.min(R.length - 1, Math.max(step, 3 + b));
    L.put(x, y, R[step]);
  }
}

// ---------------------------------------------------------------- 성벽과 감시탑 (bg2)
function paintWall(/** @type {any} */ L, /** @type {number} */ z) {
  const top = 236;
  const wall = shapeFn(90, top - 12, 790, 80, (x, y) => {
    const crenel = (Math.floor(x / 9) % 2 === 0) ? 0 : 4;              // 성가퀴
    const sag = Math.round(6 * Math.sin((x - 90) / 790 * Math.PI));   // 멀리 휘어 보이는 성벽 (가운데가 높다)
    return y >= top - sag + crenel ? 1 : 0;
  });
  paintSurface(L, wall, formBevel(wall, { width: 2, profile: 'bevel' }),
    { ramp: WALL, body: 3, pattern: patternOf('courses', { cell: 4, jitter: 0.3, seed: 21 }), occ: 0, detail: L_WALL.detail, seed: 22 }, { z });
  for (const bx of [170, 330, 520, 690, 820]) {                       // 버팀벽
    const b = shapeRect(bx, top - 4, 8, 40);
    paintSurface(L, b, formRound({ of: 'cylinder', box: [bx, top - 4, 8, 40] }), { ramp: WALL, body: 3, occ: 0, detail: L_WALL.detail, seed: bx }, { z: z - 0.004 });
  }
  // 감시탑: 기둥 + 위 오두막 + 지붕, 오두막 창 하나 불빛
  const [tx, ty] = TOWER;                                             // 탑 꼭대기 (탐조등 자리)
  const shaft = shapePoly([tx - 9, 252, tx + 9, 252, tx + 5, ty + 26, tx - 5, ty + 26]);
  paintSurface(L, shaft, formRound({ of: 'cylinder', box: [tx - 9, ty + 26, 18, 252 - ty - 26] }),
    { ramp: TOWERR, body: 3, pattern: patternOf('courses', { cell: 3, seed: 23 }), occ: 0, detail: L_WALL.detail, seed: 24 }, { z: z - 0.01 });
  const cab = shapeRect(tx - 15, ty + 8, 30, 19);
  paintSurface(L, cab, formBevel(cab, { width: 2, profile: 'round' }), { ramp: TOWERR, body: 3, pattern: patternOf('boards', { along: 'v', cell: 3, seed: 25 }), occ: 0, detail: L_WALL.detail, seed: 26 }, { z: z - 0.012 });
  const roof = shapePoly([tx - 20, ty + 9, tx + 20, ty + 9, tx + 4, ty - 4, tx - 4, ty - 4]);
  paintSurface(L, roof, formPlane({ origin: [tx, ty - 4], pitch: 40 }), { ramp: TOWERR, body: 4, occ: 0, detail: L_WALL.detail, seed: 27 }, { z: z - 0.014 });
  L.brush({ z: z - 0.016, occ: 0, emis: 110 });
  L.rect(tx - 11, ty + 13, 22, 6, WIN[2]);
  L.brush({ z: z - 0.018, occ: 0, emis: 0 });
  for (let x = tx - 10; x < tx + 11; x += 5) L.vline(x, ty + 13, ty + 18, TOWERR[1]);
  L.brush({ z: z - 0.02, occ: 0, emis: FLASH ? 0 : 125 });              // 탐조등 머리 (오른쪽 위를 본다)
  L.rect(tx + 12, ty + 4, 5, 4, FLASH ? TOWERR[2] : 0xe8f0ff);
}

// ---------------------------------------------------------------- 판잣집 레시피: 큰 판 몇 장으로 된 벽 + 젖은 골함석 지붕 + 창 (집마다 다르다)
// 벽은 고른 그물코가 아니라 판 2~4장(골함석·판자·합판·녹 슨 함석)을 이어 붙인 덩어리다. 판마다 재질과 밝기가 다르고 이음매에 어두운 줄.
const SHEETS = [
  { ramp: () => TIN, p: 0.36, corr: true },
  { ramp: () => PLANK, p: 0.3, boards: true },
  { ramp: () => PLY, p: 0.22 },
  { ramp: () => RUST, p: 0.12 },
];
function sheetOf(/** @type {number} */ r) {
  let acc = 0;
  for (const s of SHEETS) { acc += s.p; if (r < acc) return s; }
  return SHEETS[0];
}
/**
 * @param {any} L @param {number} x 왼쪽 @param {number} y 벽 위 @param {number} w @param {number} h 벽 높이 @param {number} seed
 * @param {{ ramp?: number[], roofRamp?: number[], z: number, detail: number, lit?: number, occ?: number, roofMax?: number, unlit?: boolean, far?: boolean, dark?: boolean, matte?: boolean }} o
 */
function shack(L, x, y, w, h, seed, o) {
  const rr = o.roofRamp ?? ROOF, occ = o.occ ?? 0;
  const lightP = o.unlit ? { unlit: true } : {};
  const n = o.ramp || o.far || w < 16 ? 1 : Math.max(1, Math.min(4, Math.round(w / (15 + rnd(seed, 50, 7) * 14))));
  const cuts = [x];
  for (let i = 1; i < n; i++) cuts.push(x + Math.round(w * i / n + (rnd(seed, 51 + i, 7) - 0.5) * w / (n * 2.2)));
  cuts.push(x + w);
  for (let i = 0; i < n; i++) {
    const sx = cuts[i], sw = cuts[i + 1] - sx;
    if (sw < 2) continue;
    const kind = sheetOf(rnd(seed, 60 + i, 7));
    const ramp = o.ramp ?? kind.ramp();
    // 판 하나는 위·아래가 조금씩 다르다 (덧댄 판은 벽 위로 1~2px 솟거나 아래가 짧다)
    const top = y + (n > 1 ? Math.round((rnd(seed, 70 + i, 7) - 0.6) * 3) : 0);
    const sh = shapeEdge(shapeRect(sx, top, sw, y + h - top), { kind: 'wobble', amp: 1, cell: 5, seed: seed + i, sides: 'bottom' });
    // 판 한 장은 무늬 없이 한 덩어리 (물 자국 줄만 옅게). 판마다 밝기 단계가 1~2 다르다
    const form = formBevel(sh, { width: 1, profile: 'chamfer' });
    const pattern = patternOf('streaks', { along: 'v', amount: 0.2 + rnd(seed, 80 + i, 7) * 0.25, seed: seed + 1 + i });
    const body = o.dark ? 2 : 1 + Math.round(rnd(seed, 90 + i, 7) * 2.4);
    paintSurface(L, sh, form, { ramp, body, pattern, wear: 0.2, vary: 0.1, occ, detail: o.detail, seed: seed + 2 + i, light: lightP }, { z: o.z - i * 0.0004 });
    L.brush({ z: o.z - 0.0035, occ: 0 });
    if (i > 0 && !o.far) L.vline(sx, top + 1, y + h - 1, ramp[0]);                     // 판 이음매
    if (!o.far && !o.ramp && kind.boards && sw > 9) {                                   // 판자 판: 판자 이음 한두 줄만 (뜻 있는 세부만)
      for (let k = 1; k <= 1 + (seed + i) % 2; k++) L.vline(sx + Math.round(sw * k / (2 + (seed + i) % 2)), top + 2, y + h - 2, ramp[1]);
    }
    if (!o.far && !o.ramp && kind.corr && sw > 6) L.hline(sx + 1, sx + sw - 2, top + 1, ramp[Math.min(ramp.length - 1, body + 2)]);   // 함석 판 윗단: 빛 받는 접힌 끝
  }
  // 지붕: 골함석. 외쪽 지붕(한쪽으로 기움) 또는 박공(가운데가 높다), 기울기·내민 길이·두께가 집마다 다르다.
  // 위에서 내려다보는 카메라라 지붕 윗면이 보인다: 윗면(젖어 번들거림)과 처마 끝 한 줄을 따로 칠한다
  const gable = rnd(seed, 6, 7) < 0.4;
  const lean = rnd(seed, 2, 7) < 0.5 ? -1 : 1, over = 1 + Math.round(rnd(seed, 3, 7) * 5), rise = 2 + Math.round(Math.pow(rnd(seed, 4, 7), 0.8) * Math.min(14, w * 0.35));
  const thick = Math.min(o.roofMax ?? 9, Math.max(3, Math.round(w * (0.08 + rnd(seed, 8, 7) * 0.1))));
  const rgloss = o.unlit ? { unlit: true } : o.matte ? { gloss: 0, receive: 0.35 } : { gloss: 0.6, receive: 0.9 };
  const corr = { along: /** @type {'u'} */ ('u'), period: 4, profile: /** @type {'round'} */ ('round'), seed: seed + 3 };
  if (gable) {
    const mx = x + Math.round(w * (0.35 + rnd(seed, 5, 7) * 0.3));
    for (const [side, yaw] of [[-1, 18], [1, -18]]) {
      const pts = side < 0 ? [x - over, y + 1, mx, y - rise, mx, y - rise - thick, x - over, y + 1 - thick]
        : [mx, y - rise, x + w + over, y + 1, x + w + over, y + 1 - thick, mx, y - rise - thick];
      paintSurface(L, shapePoly(pts), formRidged(formPlane({ origin: [mx, y - rise], pitch: 50, yaw }), corr),
        { ramp: rr, body: o.far ? 3 : o.matte ? 2 : 4, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: seed + 4 + side }), wear: 0.25, occ, detail: o.detail, seed: seed + 5, light: rgloss }, { z: o.z - 0.004 });
    }
  } else {
    const ya = y - (lean > 0 ? rise : 0), yb = y - (lean > 0 ? 0 : rise);
    const roof = shapePoly([x - over, ya + 1, x + w + over, yb + 1, x + w + over, yb + 1 - thick, x - over, ya + 1 - thick]);
    paintSurface(L, roof, formRidged(formPlane({ origin: [x, y - rise], pitch: 55, yaw: lean * 14 }), corr),
      { ramp: rr, body: o.far ? 3 : o.matte ? 2 : 4, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: seed + 4 }), wear: 0.25, occ, detail: o.detail, seed: seed + 5, light: rgloss }, { z: o.z - 0.004 });
    L.brush({ z: o.z - 0.005, occ });                                    // 처마 끝 (아래를 본다, 어둡다)
    for (let k = -over; k <= w + over; k++) L.put(x + k, Math.round(ya + 1 + (yb - ya) * (k + over) / (w + 2 * over)) + 1, rr[1]);
  }
  // 창: 집마다 0~2개, 몇 개만 불이 켜져 있다. 창 크기도 집마다 다르다
  const nwin = o.far ? (w > 20 ? 1 : 0) : Math.min(2, Math.floor(w / 16));
  const wins = /** @type {any} */ ([]);
  const wramp = o.ramp ?? PLANK;
  for (let i = 0; i < nwin; i++) {
    if (rnd(seed, 10 + i, 7) < 0.3) continue;
    const ww = o.far ? 3 : 4 + Math.round(rnd(seed, 15 + i, 7) * 3), wh = o.far ? 3 : 4 + Math.round(rnd(seed, 16 + i, 7) * 3);
    const wx = x + 3 + Math.round((w - ww - 6) * (nwin === 1 ? rnd(seed, 17, 7) : i / (nwin - 1))), wy = y + 3 + Math.round(rnd(seed, 20 + i, 7) * Math.max(0, h - wh - 8));
    const lit = rnd(seed, 30 + i, 7) < (o.lit ?? 0.35);
    L.brush({ z: o.z - 0.006, occ: 0, emis: lit ? 105 : 0 });
    L.rect(wx, wy, ww, wh, lit ? WIN[2] : wramp[0]);
    if (lit) { L.rect(wx, wy + wh - 2, ww, 2, WIN[1]); wins.push([wx + (ww >> 1), wy + (wh >> 1)]); }
    L.brush({ z: o.z - 0.008, occ: 0, emis: 0 });
    if (!o.far && ww > 4) L.vline(wx + (ww >> 1), wy, wy + wh - 1, wramp[1]);
  }
  wins.roofY = y - rise - thick;
  wins.gable = gable;
  return wins;
}

// ---------------------------------------------------------------- 지붕 위·벽의 눈에 걸리는 것 (드문드문, 같은 것이 이웃하지 않게)
/** @param {any} L @param {string} kind @param {number} x 가운데 @param {number} y 지붕 위(또는 벽 위) @param {number} seed @param {number} z @param {number[]} ramp */
function prop(L, kind, x, y, seed, z, ramp = STEEL) {
  const lp = FLASH ? { gloss: 0.3 } : { gloss: 0.3 };
  if (kind === 'tank') {                                                 // 물탱크: 다리 넷 위 원통 + 뚜껑
    const tw = 10 + (seed % 3) * 2, th = 8 + (seed % 2) * 3, legs = 5;
    L.brush({ z: z + 0.001, occ: 0 });
    for (const lx of [x - tw / 2 + 1, x + tw / 2 - 2]) L.vline(Math.round(lx), y - legs, y, STEEL[2]);
    L.hline(Math.round(x - tw / 2 + 1), Math.round(x + tw / 2 - 2), y - 2, STEEL[1]);
    const bx = Math.round(x - tw / 2), by = y - legs - th;
    paintSurface(L, shapeRect(bx, by, tw, th), formRound({ of: 'cylinder', box: [bx, by, tw, th] }),
      { ramp: seed % 2 ? RUST : TIN, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.4, seed }), occ: 0, seed, light: lp }, { z });
    paintSurface(L, shapePoly([bx - 1, by + 1, bx + tw + 1, by + 1, x + 2, by - 3, x - 2, by - 3]), formPlane({ origin: [x, by - 3], pitch: 40 }),
      { ramp: TIN, body: 3, occ: 0, seed: seed + 1, light: lp }, { z: z - 0.001 });
  } else if (kind === 'antenna') {                                       // 안테나: 기둥 + 가로대 둘~셋
    const ah = 14 + (seed % 9);
    L.brush({ z, occ: 0 });
    L.vline(x, y - ah, y, STEEL[3]);
    for (let k = 0; k < 2 + (seed % 2); k++) { const bw = 6 - k * 2; L.hline(x - bw, x + bw, y - ah + 2 + k * 4, STEEL[2]); }
  } else if (kind === 'chimney') {                                       // 굴뚝: 녹 슨 관 + 모자
    const ch = 9 + (seed % 6);
    paintSurface(L, shapeRect(x - 2, y - ch, 4, ch), formRound({ of: 'cylinder', box: [x - 2, y - ch, 4, ch] }), { ramp: RUST, body: 3, occ: 0, seed, light: lp }, { z });
    L.brush({ z: z - 0.001, occ: 0 });
    L.hline(x - 3, x + 3, y - ch - 1, STEEL[2]);
  } else if (kind === 'sign') {                                          // 기운 간판: 벽에서 내민 팔 + 기운 판 (글자 없음, 바랜 칠 두 띠)
    const sw = 12 + (seed % 5), sh = 7, tilt = (seed % 2 ? 1 : -1) * (2 + (seed % 2));
    L.brush({ z: z + 0.001, occ: 0 });
    L.hline(x, x + 5, y, STEEL[2]);
    const pts = [x + 3, y + 1, x + 3 + sw, y + 1 + tilt, x + 3 + sw, y + 1 + tilt + sh, x + 3, y + 1 + sh];
    paintSurface(L, shapePoly(pts), formPlane({ origin: [x + 3, y + 1], pitch: 85 }), { ramp, body: 3, pattern: patternOf('streaks', { along: 'u', amount: 0.5, seed }), occ: 0, seed, light: lp }, { z });
    L.brush({ z: z - 0.001, occ: 0 });
    for (let k = 2; k < sw - 2; k++) L.put(x + 3 + k, y + 4 + Math.round(tilt * k / sw), ramp[1]);
  } else if (kind === 'stair') {                                         // 바깥 계단: 벽을 따라 비스듬히 오르는 디딤판 + 난간
    const steps = 6 + (seed % 4), dir = seed % 2 ? 1 : -1;
    L.brush({ z, occ: 0 });
    for (let k = 0; k < steps; k++) L.hline(x + dir * k * 3, x + dir * k * 3 + 3 * dir, y - k * 3, STEEL[2]);
    for (let k = 0; k <= steps * 3; k++) L.put(x + dir * k, y - k - 5, STEEL[1]);
  }
}

/** 빨랫줄: 두 점 사이에 처진 줄과 옷 몇 장 (바랜 색) */
function laundry(/** @type {any} */ L, /** @type {number} */ xa, /** @type {number} */ ya, /** @type {number} */ xb, /** @type {number} */ yb, /** @type {number} */ seed, /** @type {number} */ z) {
  const cloth = [PLY[3], TIN[4], RUST[3], PLANK[4], TIN[3]];
  const sag = 3 + (seed % 4);
  L.brush({ z, occ: 0 });
  let k = 0;
  for (let x = xa; x <= xb; x++) {
    const t = (x - xa) / Math.max(1, xb - xa), y = Math.round(ya + (yb - ya) * t + sag * Math.sin(Math.PI * t));
    L.put(x, y, STEEL[2]);
    if (x > xa + 2 && x < xb - 4 && rnd(x, seed, 91) < 0.16) {
      const cw = 2 + Math.round(rnd(x, seed, 92) * 3), ch = 3 + Math.round(rnd(x, seed, 93) * 4);
      L.rect(x, y + 1, cw, ch, cloth[(k++ + seed) % cloth.length]);
      x += cw + 1;
    }
  }
}

// ---------------------------------------------------------------- 먼 판자촌 (bg1): 비탈 위에 흩어진 집들 (줄 없이, 앞뒤 세 단이 섞인다)
function paintFar(/** @type {any} */ L, /** @type {number} */ z) {
  const wins = [];
  const ridge = (/** @type {number} */ x) => 258 + Math.round(26 * (valueNoise(x / 150, 0, 37) - 0.5) + 12 * (valueNoise(x / 47, 1, 38) - 0.5)) - Math.round(10 * Math.max(0, 1 - Math.abs(x - 480) / 420));
  // 집들 뒤의 비탈 덩어리: 집 사이로 하늘이 비치지 않게 (번쩍일 때 집 사이가 하얗게 뚫려 보였다)
  const hill = shapeFn(60, 240, 840, 220, (x, y) => (y >= ridge(x) + 14 ? 1 : 0));
  paintSurface(L, hill, formPlane({ origin: [480, 268], pitch: 30 }), { ramp: FARB, body: 1, pattern: patternOf('grain', { seed: 35 }), occ: 0, detail: L_FAR.detail, seed: 36 }, { z: z + 0.01 });
  // 집: x를 따라 가며 폭은 작게·크게 섞고(드물게 큰 창고), 깊이 단(0 먼, 2 가까운)은 집마다 고른다. 이웃 집과 겹쳐도 된다
  const houses = [];
  let x = 50, i = 0;
  while (x < 912) {
    const r = rnd(x, 0, 31);
    const w = r < 0.08 ? 40 + Math.round(rnd(x, 9, 31) * 20) : 8 + Math.round(Math.pow(rnd(x, 1, 31), 1.8) * 26);
    houses.push({ x, w, i, band: Math.floor(rnd(x, 2, 31) * 3) });
    x += Math.max(5, Math.round(w * (0.35 + rnd(x, 6, 31) * 0.8)));
    i++;
  }
  houses.sort((a, b) => a.band - b.band || a.x - b.x);                   // 뒤 단부터 (나중에 칠한 것이 위)
  for (const { x, w, i, band } of houses) {
    const y = ridge(x) + band * 22 + Math.round(rnd(x, 3, 31) * 16);
    const h = 18 + Math.round(rnd(x, 4, 31) * 22) + band * 8;
    const ramp = band === 0 ? FARB : FARH;
    wins.push(...shack(L, x, y, w, h, x * 7 + band * 131 + 3, { ramp, roofRamp: ramp, far: true, z: z - band * 0.004 - (i % 7) * 0.0002, detail: L_FAR.detail, lit: band === 0 ? 0.05 : 0.12, roofMax: 2 + band }));
    const pr = rnd(x, 5, 31);
    L.brush({ z: z - band * 0.004 - 0.002, occ: 0 });
    if (pr < 0.07) L.vline(x + (w >> 1), y - 16 - band * 3, y - 2, ramp[1]);                       // 안테나
    else if (pr < 0.11 && w > 12) L.rect(x + 2, y - 9, 6, 5, ramp[1]);                              // 물탱크 덩이
  }
  // 먼 데 눈에 걸리는 것 둘: 높은 공장 굴뚝(옅은 연기)과 큰 물탱크 탑
  const sx = 612, sy = ridge(sx) - 30;
  L.brush({ z: z - 0.014, occ: 0 });
  L.rect(sx, sy, 6, 60, FARB[2]); L.rect(sx - 1, sy, 8, 2, FARB[3]);
  for (let k = 0; k < 4; k++) { const cx = sx + 3 + k * 5, cy = sy - 5 - k * 5, rx = 3 + k, ry = 2 + (k >> 1); for (let dy = -ry; dy <= ry; dy++) for (let dx = -rx; dx <= rx; dx++) if ((dx / rx) ** 2 + (dy / ry) ** 2 <= 1) L.put(cx + dx, cy + dy, FARB[k < 2 ? 3 : 2]); }
  const tx = 372, ty = ridge(tx) - 24;
  L.rect(tx - 7, ty, 14, 9, FARB[2]); L.hline(tx - 8, tx + 7, ty - 1, FARB[3]);
  for (const lx of [tx - 6, tx + 5]) L.vline(lx, ty + 9, ty + 30, FARB[1]);
  for (let k = 0; k < 12; k++) L.put(tx - 6 + k, ty + 10 + k + (k > 5 ? -2 * (k - 5) : 0), FARB[1]);
  return wins;
}

// ---------------------------------------------------------------- 가까운 쪽 판자촌 (놀이 판): 양옆으로 쌓이고 가운데는 낮다
function paintMid(/** @type {any} */ L, /** @type {number} */ z) {
  const wins = [];
  const PROPS = ['tank', 'antenna', 'chimney', 'sign', 'stair'];
  let lastProp = '';
  /** 지붕 위나 벽에 소품 하나 (드물게, 같은 것이 이어지지 않게) */
  const maybeProp = (/** @type {number} */ sx, /** @type {number} */ sw, /** @type {number} */ wy, /** @type {any} */ wl, /** @type {number} */ seed, /** @type {number} */ zz, /** @type {number} */ chance) => {
    if (rnd(sx, seed, 55) >= chance) return;
    let kind = PROPS[Math.floor(rnd(sx, seed, 56) * PROPS.length)];
    if (kind === lastProp) kind = PROPS[(PROPS.indexOf(kind) + 2) % PROPS.length];
    lastProp = kind;
    const px = sx + 4 + Math.round(rnd(sx, seed, 57) * Math.max(1, sw - 8));
    if (kind === 'sign') prop(L, kind, sx + sw - 2, wy + 6, seed, zz - 0.009, PLY);
    else if (kind === 'stair') prop(L, kind, sx + 2, wy + 24, seed, zz - 0.009);
    else prop(L, kind, px, Math.round(wl.roofY + 2), seed, zz - 0.009);
  };
  // 비탈 위로 쌓인 판잣집: 층마다 안쪽으로 물러나고, 집 사이에 골목 틈이 있다. 아래층이 앞(가깝다)
  const stacks = [
    { x0: -10, x1: 236, base: 452, floors: 10, seed: 100, left: true },
    { x0: 720, x1: 972, base: 452, floors: 10, seed: 200, left: false },
  ];
  // 그리기는 뒤(위층)부터 앞(아래층)으로: 나중에 칠한 것이 위에 남는다. 그래야 아래층 지붕 윗면이 위층 벽 앞에 보인다
  for (const s of stacks) {
    const floors = [];
    let yb = s.base;
    for (let f = 0; f < s.floors; f++) {
      const h = 26 + Math.round(rnd(s.seed, f, 41) * 16);
      floors.push({ f, yb, h });
      yb -= h - 4 - Math.round(rnd(s.seed, f, 39) * 6);
    }
    for (const { f, yb: fb, h } of floors.reverse()) {
      const inset = Math.min(s.x1 - s.x0 - 56 - f * 2, Math.round(f * (12 + f * 1.6)) + Math.round(rnd(s.seed, f, 40) * 14));   // 위층일수록 더 물러난다 (비탈), 맨 위 몇 층은 가장자리에만
      let x = s.left ? s.x0 - Math.round(rnd(s.seed, f, 45) * 8) : s.x0 + inset;
      const xe = s.left ? s.x1 - inset : s.x1;
      let prev = /** @type {number[] | null} */ (null);
      while (x < xe - 12) {
        const big = rnd(x, f + s.seed, 42) < 0.18;
        const w = Math.min(xe - x, big ? 46 + Math.round(rnd(x, f, 49) * 22) : 22 + Math.round(Math.pow(rnd(x, f + s.seed, 43), 1.4) * 30));
        const dy = Math.round(rnd(x, f, 44) * 14) - 4;
        const hh = h - dy + Math.round(rnd(x, f, 46) * 8);
        const zz = z + (s.floors - f) * -0.003;
        const seed = x * 13 + f * 101 + s.seed;
        const wl = shack(L, x, fb - hh, w, hh + 6, seed, { z: zz, detail: 1, lit: 0.3, occ: 0 });
        wins.push(...wl);
        maybeProp(x, w, fb - hh, wl, seed, zz, 0.3);
        if (prev && rnd(x, f, 58) < 0.22 && x - prev[0] < 70) laundry(L, prev[0], prev[1], x + 2, fb - hh + 4, seed, zz - 0.01);
        prev = [x + w - 2, fb - hh + 4];
        x += w + 1 + (rnd(x, f, 47) < 0.35 ? 3 + Math.round(rnd(x, f, 48) * 9) : 0);
      }
    }
  }
  // 바닥: 판잣집 아래 진흙 골목 (메뉴 아래쪽 어두운 땅, 젖어 있다)
  const ground = shapeFn(0, 400, W, 140, (x, y) => (y >= 420 + Math.round(8 * valueNoise(x / 50, 0, 49)) ? 1 : 0));
  paintSurface(L, ground, formRidged(formPlane({ origin: [0, 420], pitch: 70 }), { along: 'v', period: 7, profile: 'round', jitter: 0.8, seed: 52 }),
    { ramp: NEAR, body: 2, pattern: patternSum(patternOf('streaks', { along: 'u', amount: 0.4, seed: 50 }), patternOf('marks', { amount: 0.3, seed: 53 })), occ: 255, detail: 1, seed: 51,
      light: { receive: 0.26, gloss: 0 } }, { z: z + 0.012 });
  // 아래 가장자리의 가까운 잔해 (2~3 톤 실루엣, 끊어진 가장자리)
  const junk = shapeFn(0, 480, W, 60, (x, y) => {
    const heap = y > 526 - Math.round(12 * valueNoise(x / 26, 0, 96) * (0.4 + 0.6 * Math.abs(x - 480) / 480)) ? 1 : 0;
    const rail = (y === 506 || y === 507) && Math.floor(x / 23) % 4 !== 2 ? 1 : 0;
    return heap || rail;
  });
  paintSurface(L, junk, formBevel(junk, { width: 1, profile: 'round' }), { ramp: NEAR, body: 1, occ: 0, detail: 1, seed: 97, light: { receive: 0.25 } }, { z: z - 0.05 });
  // 메뉴 뒤 가운데: 낮은 지붕 두 줄. 뒷줄은 안개에 묻혀 옅고(먼 판자촌 쪽), 앞줄은 낮고 어둡다. 줄 사이·집 사이 틈으로 안개가 비친다.
  // 메뉴 글자 바로 뒤(x 404~556)의 집에는 불 켠 창을 두지 않는다 (글자 대비). 번쩍일 때는 둘 다 빛을 받지 않는 어두운 실루엣
  // (mist 대비 판의 검은 땅과 같은 역할: 빛을 받으면 옆에서 친 번개에 모서리가 하얗게 서고, 글자 뒤 어둠을 깔면 회색 얼룩이 된다)
  const rows = [
    { y0: 338, dy: 22, ramp: FARH, z: z + 0.008, lit: 0.08, gapP: 0.55, wmin: 16, wmax: 42, hmin: 12, hv: 12 },
    { y0: 370, dy: 26, ramp: null, z: z + 0.004, lit: 0.22, gapP: 0.35, wmin: 20, wmax: 54, hmin: 14, hv: 14 },
  ];
  rows.forEach((row, ri) => {
    let x = 196 + ri * 9;
    while (x < 766) {
      const w = row.wmin + Math.round(Math.pow(rnd(x, ri, 47), 1.3) * (row.wmax - row.wmin));
      const y = row.y0 + Math.round(rnd(x, ri + 2, 47) * row.dy);
      const behind = x + w > 404 && x < 556;
      // 메뉴 글자 바로 뒤의 뒷줄은 벽이 땅까지 내려온다: 기둥 사이로 비치는 밝은 안개가 글자 대비를 깎았다 (7.42 -> 7.36)
      const h = behind && ri === 0 ? 404 - y + Math.round(rnd(x, 9, 47) * 8) : row.hmin + Math.round(rnd(x, ri + 5, 47) * row.hv);
      const seed = x * 17 + ri * 7 + 5;
      const ramp = FLASH ? NEAR : row.ramp;
      const opt = FLASH ? { z: row.z, detail: 1, lit: behind ? 0 : row.lit * 0.6, ramp: NEAR, roofRamp: NEAR, unlit: true }
        : row.ramp || behind ? { z: row.z, detail: 1, lit: behind ? 0 : row.lit, ramp: row.ramp ?? FARH, roofRamp: row.ramp ?? FARH, dark: true, matte: behind }
          : { z: row.z, detail: 1, lit: row.lit };
      const wl = shack(L, x, y, w, h, seed, opt);
      wins.push(...wl);
      // 집 아래 기둥: 바닥까지 몇 개, 사이로 뒤쪽 안개가 비친다. 가운데 하나는 비스듬한 버팀
      const sr = ramp ?? STEEL;
      L.brush({ z: row.z + 0.001, occ: 0 });
      const posts = Math.max(2, Math.round(w / 12));
      for (let k = 0; k < posts; k++) {
        const px = x + 1 + Math.round((w - 3) * k / (posts - 1));
        for (let yy = y + h; yy < 438; yy++) { L.put(px, yy, sr[1]); if (w > 30) L.put(px + 1, yy, sr[0]); }
      }
      if (h < 438 - y - 6) for (let k = 0; k < Math.min(w - 2, 438 - y - h); k++) L.put(x + 1 + k, y + h + k, sr[1]);
      L.hline(x - 1, x + w, y + h, sr[0]);
      if (!FLASH && !behind && ri === 1) maybeProp(x, w, y, wl, seed, row.z, 0.25);
      x += w + 1 + (rnd(x, ri + 3, 47) < row.gapP ? 5 + Math.round(rnd(x, ri + 4, 47) * 14) : 0);
    }
  });
  // 헤이즈 배기관 둘: 지붕 위 관에서 청록 김이 새어 나온다 (청록 = 헤이즈)
  const vents = [[118, 268], [842, 250]];
  for (const [vx, vy] of vents) {
    paintSurface(L, shapeRect(vx - 3, vy, 6, 18), formRound({ of: 'cylinder', box: [vx - 3, vy, 6, 18] }), { ramp: STEEL, body: 3, occ: 0, detail: 1, seed: vx }, { z: z - 0.02 });
    L.brush({ z: z - 0.022, occ: 0, emis: 120 });
    L.rect(vx - 2, vy - 2, 4, 2, HAZE[3]);
    for (let k = 0; k < 4; k++) {                                        // 김: 위로 오르며 퍼지고 어두워지는 덩이 넷 (바람에 오른쪽으로)
      const cy = vy - 5 - k * 7, rx = 3 + k * 2, ry = 2 + k, cx = vx + k * 3;
      L.brush({ z: z - 0.022 - k * 0.001, occ: 0, emis: 100 - k * 22 });
      for (let dy = -ry; dy <= ry; dy++) for (let dx = -rx; dx <= rx; dx++) {
        if ((dx / rx) ** 2 + (dy / ry) ** 2 > 1) continue;
        L.put(cx + dx, cy + dy, HAZE[Math.max(0, 2 - k + ((dy < 0 && k < 2) ? 1 : 0))]);
      }
    }
  }
  return { wins, vents };
}

// ---------------------------------------------------------------- 가까운 것 (surface): 위 들보·죔쇠·매단 관·쇠줄·등·매단 판잣집
const COLLARS = [70, 236, 460, 640, 856];
const LAMPS = [[245, 96], [675, 100]];
function paintNear(/** @type {any} */ L) {
  const by = 12, bh = 16;                                               // 들보: 큰 강철 관 (가로 원통), 이음매 띠
  paintSurface(L, shapeRect(0, by, W, bh), formRound({ of: 'cylinderX', box: [0, by, W, bh] }),
    { ramp: STEEL, body: 4, pattern: patternSum(patternOf('panels', { cell: [120, 16], seed: 61 }), patternOf('streaks', { along: 'u', amount: 0.25, seed: 62 })),
      wear: 0.3, occ: OCC_CAST, seed: 63, light: { gloss: 0.45 } }, { z: zS });
  COLLARS.forEach((cx, i) => {                                          // 죔쇠: 자리마다 폭이 다름, 몇 곳은 아래로 매단 관
    const cw = 14 + Math.round(rnd(i, 1, 71) * 8), ch = bh + 8;
    const col = shapeRect(cx - cw / 2, by - 4, cw, ch);
    paintSurface(L, col, formRound({ of: 'cylinder', box: [cx - cw / 2, by - 4, cw, ch] }), { ramp: STEEL, body: 3, wear: 0.4, occ: OCC_CAST, seed: 72 + i, light: { gloss: 0.4 } }, { z: zS - 0.004 });
    const pl = 30 + Math.round(rnd(i, 2, 71) * 50);
    if (i % 2 === 0 || i === 3) {
      const pw = 6 + (i % 2) * 2;
      paintSurface(L, shapeRect(cx - pw / 2, by + bh + 4, pw, pl), formRound({ of: 'cylinder', box: [cx - pw / 2, by + bh + 4, pw, pl] }),
        { ramp: STEEL, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: 73 + i }), occ: 0, seed: 74 + i, light: { gloss: 0.4 } }, { z: zS - 0.006 });
    }
  });
  for (let i = 0; i < COLLARS.length - 1; i++) {                        // 늘어진 쇠줄 두 가닥 (죔쇠 사이마다 처짐이 다르다)
    const xa = COLLARS[i], xb = COLLARS[i + 1];
    for (const [off, sagK] of [[0, 1], [5, 0.8]]) {
      const sag = (18 + rnd(i, off, 81) * 20) * sagK;
      L.brush({ z: zS - 0.008, occ: 0 });
      for (let x = xa; x <= xb; x++) {
        const t = (x - xa) / (xb - xa), y = Math.round(by + bh + 2 + off + sag * Math.sin(Math.PI * t));
        L.put(x, y, STEEL[(x + i) % 5 === 0 ? 3 : 2]);
        if ((x - xa) % 5 === 0) L.put(x, y + 1, STEEL[1]);
      }
    }
  }
  const lampWins = [];
  for (const [lx, ly] of LAMPS) {                                       // 매단 등 둘: 줄 + 갓 + 전구
    L.brush({ z: zS - 0.01, occ: 0 });
    L.vline(lx, by + bh, ly - 8, STEEL[2]);
    const shade = shapePoly([lx - 7, ly - 2, lx + 7, ly - 2, lx + 3, ly - 8, lx - 3, ly - 8]);
    paintSurface(L, shade, formRound({ of: 'dome', box: [lx - 7, ly - 8, 14, 7] }), { ramp: RUST, body: 3, occ: 0, seed: lx, light: { gloss: 0.3 } }, { z: zS - 0.012 });
    L.brush({ z: zS - 0.014, occ: 0, emis: 125 });
    L.rect(lx - 3, ly - 2, 6, 4, LAMP[3]);
    L.rect(lx - 2, ly + 2, 4, 1, LAMP[2]);
  }
  // 매단 판잣집 넷: 바닥 판 + 벽 + 지붕, 들보에서 쇠줄로 매단다 (등 아래에서 지붕이 빛을 받는다)
  const hung = [[-10, 128, 120, 42, 301], [884, 118, 90, 44, 304]];
  for (const [hx, hy, hw, hh, seed] of hung) {
    L.brush({ z: zS - 0.002, occ: 0 });
    for (const cx of [hx + 10, hx + hw - 10]) if (cx > 0 && cx < W) L.vline(cx, by + bh, hy - 8, STEEL[1]);
    lampWins.push(...shack(L, hx, hy, hw, hh, seed, { z: zS - 0.003, detail: 1, lit: 0.5, occ: 255, roofMax: 6 }));
    const deck = shapeRect(hx - 4, hy + hh, hw + 8, 5);
    paintSurface(L, deck, formBevel(deck, { width: 1, profile: 'bevel' }), { ramp: PLANK, body: 2, pattern: patternOf('boards', { along: 'u', cell: 4, seed }), occ: 255, seed: seed + 9 }, { z: zS - 0.004 });
    L.brush({ z: zS - 0.005, occ: 0 });                                 // 바닥 아래 버팀
    for (let x = hx; x < hx + hw; x += 14) { for (let k = 0; k < 7; k++) L.put(x + k, hy + hh + 5 + Math.floor(k / 2), STEEL[1]); }
  }
  bakeOcclusion(L, { reach: 4, contact: 0.7, crevice: 0.5 });
  return lampWins;
}

// ---------------------------------------------------------------- 굽기
let MIDINFO = { wins: /** @type {number[][]} */ ([]), vents: /** @type {number[][]} */ ([]) };
let NEARWINS = /** @type {number[][]} */ ([]);
const stages = [
  { name: 'sky', paint(/** @type {any} */ ctx) { paintSky(ctx.layers.sky); } },
  { name: 'wall', paint(/** @type {any} */ ctx) { paintWall(ctx.layers[L_WALL.slot], L_WALL.z); } },
  { name: 'far', paint(/** @type {any} */ ctx) { paintFar(ctx.layers[L_FAR.slot], L_FAR.z); } },
  { name: 'mid', paint(/** @type {any} */ ctx) { MIDINFO = paintMid(ctx.layers.surface, zS + 0.03); } },
  { name: 'near', paint(/** @type {any} */ ctx) { NEARWINS = paintNear(ctx.layers.surface); } },
];

// 빛의 세기 (상태마다)
const KEY = FLASH ? { color: BOLT_C, intensity: 2.2 } : GLOW ? { color: NIGHT_C, intensity: 1.3 } : { color: NIGHT_C, intensity: 1.0 };
const AZ = FLASH ? 90 + Math.max(-50, Math.min(50, (480 - BOLT_X) / 6)) : 100;
const near = FLASH ? [0.07, 0.08, 0.11] : GLOW ? [0.36, 0.4, 0.5] : [0.28, 0.31, 0.41];
const flick = FLICK < 0 ? [1, 1] : [[1, 0.92], [0.86, 1], [1, 0.78], [0.7, 0.95], [0.95, 1], [1, 0.88], [0.9, 0.7], [0.8, 1]][FLICK % 8];

// 팔레트: 재질 램프 + 등·창·헤이즈·키 아래의 색
const slice = (/** @type {number[]} */ r, /** @type {number} */ b, n = 2) => r.slice(Math.max(0, b - n), b + n + 1);
const lampCore = LAMP_C.map((c) => c * 1.6 * 3), winCore = WIN_C.map((c) => c * 0.4 * 3), hazeCore = HAZE_C.map((c) => c * 0.8 * 3);
const keyMax = KEY.color.map((c) => c * KEY.intensity * 1.75);
const o = { steps: 6, from: 0, to: 1, litClamp: 0.75, fill: near };
const PAL = {
  ramps: [STEEL, ROOF, PLANK, RUST, TIN, PLY, WALL, TOWERR, FARH, FARB, NEAR, LAMP, WIN, HAZE, FLASH ? SKY_F : SKY_N,
    ...mixRamps([slice(STEEL, 4), slice(ROOF, 4), slice(PLANK, 3), slice(RUST, 3), slice(TIN, 3), slice(PLY, 3)], [lampCore], o),
    ...mixRamps([slice(ROOF, 4), slice(PLANK, 3), slice(TIN, 3)], [winCore, hazeCore], { ...o, steps: 4 }),
    ...mixRamps([slice(STEEL, 4), slice(ROOF, 4), slice(PLANK, 3), slice(TIN, 3), slice(PLY, 2), slice(WALL, 3), slice(NEAR, 2)], [keyMax], { ...o, steps: FLASH ? 7 : 4 }),
  ],
};
const budget = paletteBudget(PAL);
registerPalette('title', buildPalette(PAL));

const ENV = withUrlEnv(stack.apply(mergeEnv({
  palette: 'title',
  sky: { top: hexToLinear(FLASH ? 0x9aa8d2 : 0x070b16), bottom: hexToLinear(FLASH ? 0xc6d2f4 : 0x1f2c48) },
  ambient: { near, far: FLASH ? [0.16, 0.18, 0.24] : GLOW ? [0.4, 0.45, 0.58] : [0.34, 0.39, 0.52] },
  sun: { color: KEY.color, intensity: KEY.intensity },
  gi: { sky: FLASH ? [0.12, 0.13, 0.18] : [0.02, 0.03, 0.05], emissiveGain: 2.4 },
  dark: 0.3, darkFar: 0.2, darkAmbient: 0.6,
  lights: { wobble: 0.3, soak: 40, shadow: 6, penumbra: 0.25, normal: 0.5, dither: 0.02 },
  bloom: { threshold: 0.85, intensity: 1.0, radius: 6, halo: 0 },
  toe: [0.006, 0.0062, 0.008, 5],
  litClamp: 0.75, emissiveGain: 0.5,
}, keyLight({ azimuth: AZ, elevation: FLASH ? 35 : 60, behind: FLASH, ...(FLASH ? { face: 0.12 } : {}) }))));

function lights() {
  const out = [];
  LAMPS.forEach(([x, y], i) => out.push({ name: `lamp${i}`, x, y: y + 2, color: LAMP_C, intensity: 1.6 * flick[i], radius: 150, kind: 'point', important: true }));
  for (const [x, y] of NEARWINS) out.push({ name: `nw${x}`, x, y, color: WIN_C, intensity: 0.35, radius: 40, kind: 'point', soft: true });
  for (const [x, y] of MIDINFO.wins.slice(0, 14)) out.push({ name: `mw${x}_${y}`, x, y, color: WIN_C, intensity: 0.3, radius: 36, kind: 'point', soft: true });
  for (const [x, y] of MIDINFO.vents) out.push({ name: `vent${x}`, x, y: y - 10, color: HAZE_C, intensity: 0.3, radius: 50, kind: 'point', soft: true });
  if (FLASH) out.push({ name: 'bolt', x: BOLT_X, y: -40, color: BOLT_C, intensity: 1.2, radius: 600, kind: 'point', important: true });
  return out;
}

/** @param {any} app */
const scene = (app) => ({
  camera: { x: 0, y: 0 },
  enter() {
    const baked = bakeScene({ layers: stack.layers, stages, view: [W, H], size: [W, H], seed: 9 });
    app.renderer.setEnvironment(ENV);
    app.renderer.preloadPalette('title');
    app.setLayers(baked);
  },
  /** @param {any} r */
  render(r) { for (const l of lights()) r.addLight(l); },
  inspect: () => ({ light: LIGHT, bolt: BOLT, palette: budget.count, lights: lights().length }),
  boxes: () => [],
});

const app = await createApp({ canvas: /** @type {HTMLCanvasElement} */ (document.getElementById('view')), width: W, height: H,
  seed: 9, rendererOptions: { depth: stack.depth }, scenes: { main: scene }, initial: 'main' });
const px = /** @type {any} */ (globalThis).__px;
if (px) px.lights = () => lights();
app.start();
