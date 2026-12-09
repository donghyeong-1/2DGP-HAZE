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
const FARH = rampFrom([0x060910, 0x0d1320, 0x16203a, 0x223050], 6);                       // 먼 판자촌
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

const stack = layerStack({ planes: 2, sky: true, haze: { color: FLASH ? 0x56648c : 0x26365a, from: 0.3, to: 0.6 } });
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
    let k = 1.4 + t * 3.0 + (n - 0.5) * 1.8;
    k += Math.max(0, 1 - Math.abs(y - 228) / 46) * 1.3;               // 성벽 뒤 수평선 띠 (먼 도시 불빛이 낮은 구름에 비친다)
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

// ---------------------------------------------------------------- 판잣집 레시피: 벽 판자 + 젖은 골함석 지붕 + 창 (집마다 다르다)
/**
 * @param {any} L @param {number} x 왼쪽 @param {number} y 벽 위 @param {number} w @param {number} h 벽 높이 @param {number} seed
 * @param {{ ramp?: number[], roofRamp?: number[], z: number, detail: number, lit?: number, occ?: number, roofMax?: number, unlit?: boolean }} o
 */
function shack(L, x, y, w, h, seed, o) {
  const ramp = o.ramp ?? PLANK, rr = o.roofRamp ?? ROOF;
  const rust = rnd(seed, 1, 7) < 0.35;
  const body = shapeEdge(shapeRect(x, y, w, h), { kind: 'wobble', amp: 1, cell: 5, seed, sides: 'bottom' });
  paintSurface(L, body, formRidged(formBevel(body, { width: 1, profile: 'chamfer' }), { along: 'u', period: 6, profile: 'saw', jitter: 0.6, seed }),
    { ramp: rust && !o.unlit ? RUST : ramp, body: 3, pattern: patternSum(patternOf('boards', { along: 'v', cell: 3 + (seed % 2), jitter: 0.5, seed }), patternOf('streaks', { along: 'v', amount: 0.3, seed: seed + 1 })),
      wear: 0.3, vary: 0.4, occ: o.occ ?? 0, detail: o.detail, seed: seed + 2, light: o.unlit ? { unlit: true } : {} }, { z: o.z });
  // 지붕: 골함석. 집마다 외쪽 지붕(한쪽으로 기움) 또는 박공(가운데가 높다), 내민 길이·두께가 다르다.
  // 위에서 내려다보는 카메라라 지붕 윗면이 보인다: 윗면(위를 봄, 젖어 번들거림)과 처마 끝 한 줄을 따로 칠한다
  const gable = rnd(seed, 6, 7) < 0.4;
  const lean = rnd(seed, 2, 7) < 0.5 ? -1 : 1, over = 2 + Math.round(rnd(seed, 3, 7) * 4), rise = 4 + Math.round(rnd(seed, 4, 7) * 6);
  const thick = Math.min(o.roofMax ?? 9, Math.max(4, Math.round(w * (0.1 + rnd(seed, 8, 7) * 0.08))));
  const rgloss = o.unlit ? { unlit: true } : { gloss: 0.6, receive: 0.9 };
  const corr = { along: /** @type {'u'} */ ('u'), period: 4, profile: /** @type {'round'} */ ('round'), seed: seed + 3 };
  if (gable) {
    const mx = x + Math.round(w / 2);
    for (const [side, yaw] of [[-1, 18], [1, -18]]) {
      const pts = side < 0 ? [x - over, y + 1, mx, y - rise, mx, y - rise - thick, x - over, y + 1 - thick]
        : [mx, y - rise, x + w + over, y + 1, x + w + over, y + 1 - thick, mx, y - rise - thick];
      paintSurface(L, shapePoly(pts), formRidged(formPlane({ origin: [mx, y - rise], pitch: 50, yaw }), corr),
        { ramp: rr, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: seed + 4 + side }), wear: 0.25, occ: o.occ ?? 0, detail: o.detail, seed: seed + 5, light: rgloss }, { z: o.z - 0.004 });
    }
  } else {
    const ya = y - (lean > 0 ? rise : 0), yb = y - (lean > 0 ? 0 : rise);
    const roof = shapePoly([x - over, ya + 1, x + w + over, yb + 1, x + w + over, yb + 1 - thick, x - over, ya + 1 - thick]);
    paintSurface(L, roof, formRidged(formPlane({ origin: [x, y - rise], pitch: 55, yaw: lean * 14 }), corr),
      { ramp: rr, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: seed + 4 }), wear: 0.25, occ: o.occ ?? 0, detail: o.detail, seed: seed + 5, light: rgloss }, { z: o.z - 0.004 });
    L.brush({ z: o.z - 0.005, occ: o.occ ?? 0 });                       // 처마 끝 (아래를 본다, 어둡다)
    for (let k = -over; k <= w + over; k++) L.put(x + k, Math.round(ya + 1 + (yb - ya) * (k + over) / (w + 2 * over)) + 1, rr[1]);
  }
  if (rnd(seed, 9, 7) < 0.3) {                                          // 굴뚝 (가끔)
    const cx = x + 4 + Math.round(rnd(seed, 11, 7) * Math.max(1, w - 10));
    paintSurface(L, shapeRect(cx, y - rise - thick - 8, 4, 10), formRound({ of: 'cylinder', box: [cx, y - rise - thick - 8, 4, 10] }), { ramp: RUST, body: 3, occ: 0, detail: o.detail, seed: seed + 12 }, { z: o.z - 0.006 });
  }
  // 창: 집마다 0~2개, 몇 개만 불이 켜져 있다
  const nwin = Math.min(2, Math.floor(w / 14));
  const wins = [];
  for (let i = 0; i < nwin; i++) {
    if (rnd(seed, 10 + i, 7) < 0.25) continue;
    const wx = x + 4 + Math.round((w - 12) * (nwin === 1 ? 0.5 : i / (nwin - 1))) - 2, wy = y + 4 + Math.round(rnd(seed, 20 + i, 7) * Math.max(0, h - 14));
    const lit = rnd(seed, 30 + i, 7) < (o.lit ?? 0.4);
    L.brush({ z: o.z - 0.006, occ: 0, emis: lit ? 105 : 0 });
    L.rect(wx, wy, 5, 6, lit ? WIN[2] : ramp[0]);
    if (lit) { L.rect(wx, wy + 4, 5, 2, WIN[1]); wins.push([wx + 2, wy + 3]); }
    L.brush({ z: o.z - 0.008, occ: 0, emis: 0 });
    L.vline(wx + 2, wy, wy + 5, ramp[1]);
  }
  return wins;
}

// ---------------------------------------------------------------- 먼 판자촌 (bg1): 낮은 지붕선이 겹겹이
function paintFar(/** @type {any} */ L, /** @type {number} */ z) {
  // 비탈을 따라 겹겹이 놓인 작은 집 줄 (뒤 줄이 높다). 줄마다 집 폭은 1:4로 다르고 바닥선이 들쭉날쭉하다
  const wins = [];
  // 집 줄 뒤의 비탈 덩어리: 줄 사이로 하늘이 비치지 않게 (번쩍일 때 집 사이가 하얗게 뚫려 보였다)
  const hill = shapeFn(80, 250, 800, 200, (x, y) => (y >= 268 + Math.round(10 * valueNoise(x / 40, 0, 34)) ? 1 : 0));
  paintSurface(L, hill, formPlane({ origin: [480, 268], pitch: 30 }), { ramp: FARH, body: 1, pattern: patternOf('grain', { seed: 35 }), occ: 0, detail: L_FAR.detail, seed: 36 }, { z: z + 0.01 });
  const rows = [[262, 0], [292, 1], [324, 2], [358, 3], [392, 4]];
  for (const [base, r] of rows) {
    let x = 40 + Math.round(rnd(r, 0, 33) * 30);
    while (x < 920) {
      const w = 10 + Math.round(Math.pow(rnd(x, r, 31), 1.6) * 40);
      const y = base + Math.round(rnd(x, r + 3, 31) * 14) - Math.round(8 * Math.max(0, 1 - Math.abs(x - 480) / 420));
      const h = 26 + Math.round(rnd(x, r + 7, 31) * 22);
      wins.push(...shack(L, x, y, w, h, x * 7 + r * 131 + 3, { ramp: FARH, roofRamp: FARH, z: z - r * 0.004, detail: L_FAR.detail, lit: 0.12, roofMax: 4 }));
      if (rnd(x, r + 4, 31) < 0.2) { L.brush({ z: z - r * 0.004 - 0.002, occ: 0 }); L.rect(x + w - 6, y - 12, 3, 10, FARH[1]); }
      x += w + 1 + Math.round(rnd(x, r + 5, 31) * 8);
    }
  }
  return wins;
}

// ---------------------------------------------------------------- 가까운 쪽 판자촌 (놀이 판): 양옆으로 쌓이고 가운데는 낮다
function paintMid(/** @type {any} */ L, /** @type {number} */ z) {
  const wins = [];
  // 비탈 위로 쌓인 판잣집: 층마다 안쪽으로 물러나고, 집 사이에 골목 틈이 있다. 아래층이 앞(가깝다)
  const stacks = [
    { x0: -10, x1: 226, base: 452, floors: 5, seed: 100, left: true },
    { x0: 730, x1: 972, base: 452, floors: 5, seed: 200, left: false },
  ];
  for (const s of stacks) {
    let yb = s.base;
    for (let f = 0; f < s.floors; f++) {
      const inset = f * 22 + Math.round(rnd(s.seed, f, 40) * 10);
      let x = s.left ? s.x0 - Math.round(rnd(s.seed, f, 45) * 8) : s.x0 + inset;
      const xe = s.left ? s.x1 - inset : s.x1;
      const h = 30 + Math.round(rnd(s.seed, f, 41) * 12);
      while (x < xe - 14) {
        const w = Math.min(xe - x, 22 + Math.round(rnd(x, f + s.seed, 43) * 30));
        const dy = Math.round(rnd(x, f, 44) * 10);
        const hh = h - dy + Math.round(rnd(x, f, 46) * 6);
        wins.push(...shack(L, x, yb - hh, w, hh + 6, x * 13 + f * 101 + s.seed, { z: z + (s.floors - f) * -0.003, detail: 1, lit: 0.42, occ: 0 }));
        x += w + 2 + (rnd(x, f, 47) < 0.3 ? 4 + Math.round(rnd(x, f, 48) * 6) : 0);
      }
      yb -= h - 4;
    }
  }
  // 바닥: 판잣집 아래 진흙 골목 (메뉴 아래쪽 어두운 땅, 젖어 있다)
  const ground = shapeFn(0, 400, W, 140, (x, y) => (y >= 420 + Math.round(8 * valueNoise(x / 50, 0, 49)) ? 1 : 0));
  paintSurface(L, ground, formRidged(formPlane({ origin: [0, 420], pitch: 70 }), { along: 'v', period: 7, profile: 'round', jitter: 0.8, seed: 52 }),
    { ramp: NEAR, body: 2, pattern: patternSum(patternOf('streaks', { along: 'u', amount: 0.4, seed: 50 }), patternOf('marks', { amount: 0.3, seed: 53 })), occ: 255, detail: 1, seed: 51,
      light: { receive: 0.35, gloss: 0 } }, { z: z + 0.012 });
  // 아래 가장자리의 가까운 잔해·울타리 (2~3 톤 실루엣, 끊어진 가장자리)
  const junk = shapeFn(0, 480, W, 60, (x, y) => {
    const fence = 0;
    const heap = y > 526 - Math.round(12 * valueNoise(x / 26, 0, 96) * (0.4 + 0.6 * Math.abs(x - 480) / 480)) ? 1 : 0;
    const rail = (y === 506 || y === 507) && Math.floor(x / 23) % 4 !== 2 ? 1 : 0;
    return fence || heap || rail;
  });
  paintSurface(L, junk, formBevel(junk, { width: 1, profile: 'round' }), { ramp: NEAR, body: 1, occ: 0, detail: 1, seed: 97, light: { receive: 0.25 } }, { z: z - 0.05 });
  // 가운데 낮은 지붕들 (메뉴 자리: 어둡고 조용하게, 창 불빛 적게)
  let x = 200;
  while (x < 760) {
    const w = 22 + Math.round(rnd(x, 1, 47) * 46), y = 326 + Math.round(rnd(x, 2, 47) * 24);   // 메뉴 뒤를 덮는 높이 (번쩍일 때 먼 판자촌의 밝은 안개가 메뉴 글자 뒤로 비치지 않게)
    // 번쩍일 때 메뉴 뒤는 mist 대비 판처럼 어두운 실루엣 (빛을 받으면 옆에서 친 번개에 모서리가 하얗게 서고,
    // 글자 뒤 어둠을 깔면 밝은 건물 위 둥근 회색 얼룩이 된다)
    wins.push(...shack(L, x, y, w, 436 - y, x * 17 + 5, FLASH ? { z: z + 0.004, detail: 1, lit: 0.18, ramp: NEAR, roofRamp: NEAR, unlit: true }
      : { z: z + 0.004, detail: 1, lit: 0.18 }));
    x += w + 2 + Math.round(rnd(x, 3, 47) * 10);
  }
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
const KEY = FLASH ? { color: BOLT_C, intensity: 2.2 } : GLOW ? { color: NIGHT_C, intensity: 1.0 } : { color: NIGHT_C, intensity: 0.6 };
const AZ = FLASH ? 90 + Math.max(-50, Math.min(50, (480 - BOLT_X) / 6)) : 100;
const near = FLASH ? [0.07, 0.08, 0.11] : GLOW ? [0.3, 0.33, 0.42] : [0.22, 0.24, 0.32];
const flick = FLICK < 0 ? [1, 1] : [[1, 0.92], [0.86, 1], [1, 0.78], [0.7, 0.95], [0.95, 1], [1, 0.88], [0.9, 0.7], [0.8, 1]][FLICK % 8];

// 팔레트: 재질 램프 + 등·창·헤이즈·키 아래의 색
const slice = (/** @type {number[]} */ r, /** @type {number} */ b, n = 2) => r.slice(Math.max(0, b - n), b + n + 1);
const lampCore = LAMP_C.map((c) => c * 1.6 * 3), winCore = WIN_C.map((c) => c * 0.4 * 3), hazeCore = HAZE_C.map((c) => c * 0.8 * 3);
const keyMax = KEY.color.map((c) => c * KEY.intensity * 1.75);
const o = { steps: 6, from: 0, to: 1, litClamp: 0.75, fill: near };
const PAL = {
  ramps: [STEEL, ROOF, PLANK, RUST, WALL, TOWERR, FARH, NEAR, LAMP, WIN, HAZE, FLASH ? SKY_F : SKY_N,
    ...mixRamps([slice(STEEL, 4), slice(ROOF, 4), slice(PLANK, 3), slice(RUST, 3)], [lampCore], o),
    ...mixRamps([slice(ROOF, 4), slice(PLANK, 3)], [winCore, hazeCore], { ...o, steps: 4 }),
    ...mixRamps([slice(STEEL, 4), slice(ROOF, 4), slice(PLANK, 3), slice(WALL, 3), slice(NEAR, 2)], [keyMax], { ...o, steps: FLASH ? 7 : 4 }),
  ],
};
const budget = paletteBudget(PAL);
registerPalette('title', buildPalette(PAL));

const ENV = withUrlEnv(stack.apply(mergeEnv({
  palette: 'title',
  sky: { top: hexToLinear(FLASH ? 0x9aa8d2 : 0x070b16), bottom: hexToLinear(FLASH ? 0xc6d2f4 : 0x1f2c48) },
  ambient: { near, far: FLASH ? [0.16, 0.18, 0.24] : GLOW ? [0.3, 0.33, 0.44] : [0.24, 0.27, 0.36] },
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
