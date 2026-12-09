// @ts-check
// 《헤이즈》 UX1-2 최종 보스 N-00 결전 방 원경: 탑 꼭대기의 봉인실 (계획은 DECISIONS.md).
// 첫 실험체가 갇혀 있던 곳. 아크가 쓰러지며 봉인이 풀렸다: 깨져 열린 큰 봉인 고리, 끊어진 사슬, 천장 구멍에서 내려오는
// 차가운 빛, 벽을 따라 자란 창백한 결정. 색은 어둡고 차갑게(남색·청회색·옅은 청록). 빨강은 넣지 않는다(보스의 색).
// 싸움이 벌어지는 가운데 높이(그림 y 300~470)는 어둡고 대비가 낮게: 볼거리는 위쪽과 양옆.
// 960x540 = 게임 화면의 절반(도트 2px). 게임은 화면에 고정해 1920x1080으로 그린다(room.set_far). 좌표는 그림 px, y는 아래로.
import {
  createApp, setFrame, withUrlEnv, bakeScene, layerStack, buildPalette, paletteBudget, registerPalette, hexToLinear, rampFrom,
  mixRamps, paintSurface, shapeRect, shapeFn, shapePoly, formBevel, formPlane, formRound, formFacet,
  patternOf, patternSum, OCC_CAST, Z, bakeOcclusion, hash2, valueNoise, mergeEnv, keyLight,
} from './engine/pixelcore.js';

const W = 960, H = 540;
setFrame(W, H);
const rnd = (/** @type {number} */ a, /** @type {number} */ b, /** @type {number} */ s) => hash2(a, b, s);

// ---------------------------------------------------------------- 색 (어두움 -> 밝음). 남색·청회색, 결정만 옅은 청록
const CHAMBER = rampFrom([0x030409, 0x070a13, 0x0c111e, 0x131a2b, 0x1c2539, 0x283349], 8);   // 뒷벽 돌 (가장 어둡다)
const STONE = rampFrom([0x05070d, 0x0d121d, 0x17202f, 0x232e41, 0x334057, 0x48566e], 8);     // 기둥·아치 (조금 밝다)
const STEEL = rampFrom([0x05070b, 0x0e131b, 0x1a222e, 0x2a3443, 0x3f4a5b, 0x5b6779, 0x7c899b], 9);   // 봉인 고리·죔쇠·사슬
const CRYS = rampFrom([0x0e1822, 0x1a2c3a, 0x2a4454, 0x456674, 0x7196a0, 0xa9c9cd, 0xe0eeee], 9);    // 창백한 결정
const SKYC = rampFrom([0x2a3a58, 0x4a6080, 0x7690b0, 0xa8c0d8, 0xd8e6f2], 6);                 // 천장 구멍 너머 (흐린 하늘)
const SHAFT = [0x1b2438, 0x253149, 0x31405c, 0x3e4f6e];                                   // 빛기둥이 닿은 벽 (계단식 네 단)
const SEAL = rampFrom([0x10333a, 0x1f5a60, 0x3c8e8f, 0x86cfc8], 5);                            // 고리 안쪽에 남은 봉인 빛 (옅은 청록)

const LIGHT_C = hexToLinear(0xb8cdf0), CRYS_C = hexToLinear(0x8fd8d2), SEAL_C = hexToLinear(0x6fc6bf);

const stack = layerStack({ planes: 2, sky: true, haze: { color: 0x0a0f1a, from: 0.35, to: 0.7 } });
const [L_MID, L_BACK] = stack.planes;              // bg1 기둥·아치 / bg2 뒷벽. 고리·사슬·결정은 놀이 판(surface): 빛이 닿게
const zS = Z.SURFACE;

// 가운데 싸움 띠: 이 높이는 어둡게 (그림 y). 위로 갈수록 볼거리
const BAND = [300, 470];
const OCU = [480, -6, 116, 34];                   // 천장 구멍 (가운데 x, y, 반지름 x, y): 위가 화면 밖으로 잘린다                    // 천장 구멍 (가운데 x, y, 반지름 x, y)
const RING = [480, 182, 156, 124];                // 봉인 고리 (가운데 x, y, 바깥 반지름, 안 반지름)

/** 천장 구멍에서 내려오는 빛기둥: 아래로 갈수록 좁아지고 어두워지는 쐐기 둘 (계단식, 반투명 없음). 0 / 1 / 2 */
function shaft(/** @type {number} */ x, /** @type {number} */ y) {
  const end = 300 + Math.round(18 * (valueNoise(x / 26, 0, 9) - 0.5));     // 끝이 고르지 않게 (먼지 속으로 사라진다)
  if (y < 0 || y > end) return 0;
  const t = y / end;
  const half = OCU[2] * (0.82 + t * 0.32);                                // 아래로 조금 퍼진다
  const d = Math.abs(x - OCU[0] - t * 14);
  if (d > half) return 0;
  const streak = valueNoise(x / 11, 0, 11) > 0.45;                        // 빛 줄무늬 (먼지 사이로 갈라진 빛)
  return d < half * 0.6 && streak && t < 0.7 ? 2 : 1;
}

// ---------------------------------------------------------------- 하늘: 천장 구멍 너머 흐린 하늘만 보인다 (나머지는 벽이 가린다)
function paintSky(/** @type {any} */ L) {
  L.brush({ z: 0.99, occ: 0 });
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const n = valueNoise(x / 60, y / 14, 3);
    L.put(x, y, SKYC[Math.max(0, Math.min(SKYC.length - 1, Math.round(4 + (n - 0.5) * 2.4 - y / 12)))]);
  }
}

// ---------------------------------------------------------------- 뒷벽 (bg2): 큰 돌 단. 가운데 아래는 가장 어둡다. 빛기둥이 닿는 곳만 한두 단 밝다
function paintBack(/** @type {any} */ L, /** @type {number} */ z) {
  const wall = shapeFn(0, 0, W, H, (x, y) => {
    const dx = (x - OCU[0]) / OCU[2], dy = (y - OCU[1]) / OCU[3];
    return dx * dx + dy * dy <= 1 ? 0 : 1;                                   // 천장 구멍은 뚫려 있다
  });
  paintSurface(L, wall, formPlane({ origin: [480, 270], pitch: 88 }),
    { ramp: CHAMBER, body: 1, pattern: patternSum(patternOf('courses', { cell: [34, 13], jitter: 0.35, seed: 21 }), patternOf('streaks', { along: 'v', amount: 0.35, seed: 22 })),
      wear: 0.3, vary: 0.25, occ: 0, detail: L_BACK.detail, seed: 23 }, { z });
  // 빛기둥이 닿은 돌: 칠한 위에 한두 단 밝은 색으로 덮는다 (빛기둥 자체는 반투명이 아니라 밝은 돌로 보인다)
  L.brush({ z: z - 0.001, occ: 0 });
  for (let y = 0; y < 340; y++) for (let x = 300; x < 700; x++) {
    const s = shaft(x, y);
    if (!s) continue;
    const dx = (x - OCU[0]) / OCU[2], dy = (y - OCU[1]) / OCU[3];
    if (dx * dx + dy * dy <= 1) continue;
    const t = y / 300 + (valueNoise(x / 5, y / 5, 13) - 0.5) * 0.18;        // 단 경계를 조금 흩는다
    const k = Math.max(0, Math.min(3, Math.round((s === 2 ? 3.2 : 2.2) - t * 2.6)));
    L.put(x, y, y % 13 === 0 ? CHAMBER[2] : SHAFT[k]);
  }
  // 고리 뒤 봉인 장치의 굵은 관: 천장까지 오르다 고리 높이에서 꺾여 들어간다 (위쪽 볼거리, 싸움 띠 위에서 끝난다)
  for (const [qx, qw, q1] of [[318, 12, 250], [340, 7, 220], [628, 10, 236], [652, 14, 262]]) {
    paintSurface(L, shapeRect(qx, 0, qw, q1), formRound({ of: 'cylinder', box: [qx, 0, qw, q1] }),
      { ramp: STONE, body: 2, pattern: patternOf('panels', { cell: [qw, 40], seed: qx }), occ: 0, detail: 1, seed: qx + 1, light: { gloss: 0.35 } }, { z: z - 0.0015 });
    paintSurface(L, shapeRect(qx - 2, q1 - 6, qw + 4, 8), formBevel(shapeRect(qx - 2, q1 - 6, qw + 4, 8), { width: 2, profile: 'round' }), { ramp: STEEL, body: 2, occ: 0, seed: qx + 2 }, { z: z - 0.0016 });
  }
  // 천장 구멍 둘레: 두꺼운 돌 테 (위에서 빛을 받는다)
  const rim = shapeFn(OCU[0] - OCU[2] - 12, 0, OCU[2] * 2 + 24, OCU[1] + OCU[3] + 12, (x, y) => {
    const dx = (x - OCU[0]) / (OCU[2] + 9), dy = (y - OCU[1]) / (OCU[3] + 7);
    const ix = (x - OCU[0]) / OCU[2], iy = (y - OCU[1]) / OCU[3];
    return dx * dx + dy * dy <= 1 && ix * ix + iy * iy > 1 ? 1 : 0;
  });
  paintSurface(L, rim, formBevel(rim, { width: 4, profile: 'round' }), { ramp: STONE, body: 3, pattern: patternOf('courses', { cell: [14, 8], seed: 24 }), occ: 0, detail: 1, seed: 25 }, { z: z - 0.002 });
}

// ---------------------------------------------------------------- 기둥·아치 (bg1): 방을 둘러싼 붙임 기둥 넷, 위를 잇는 아치
const PILLARS = [[70, 46], [226, 34], [734, 34], [892, 46]];       // [가운데 x, 폭]
function paintMid(/** @type {any} */ L, /** @type {number} */ z) {
  for (const [px, pw] of PILLARS) {
    const x0 = px - pw / 2;
    paintSurface(L, shapeRect(x0, 0, pw, H), formRound({ of: 'cylinder', box: [x0, 0, pw, H] }),
      { ramp: STONE, body: 3, pattern: patternSum(patternOf('courses', { cell: [pw, 16], jitter: 0.1, seed: px }), patternOf('streaks', { along: 'v', amount: 0.4, seed: px + 1 })),
        wear: 0.35, vary: 0.2, occ: 0, detail: L_MID.detail, seed: px + 2 }, { z });
    for (const cy of [60, 230]) {                                    // 쇠띠 두 줄
      paintSurface(L, shapeRect(x0 - 2, cy, pw + 4, 6), formRound({ of: 'cylinder', box: [x0 - 2, cy, pw + 4, 6] }), { ramp: STEEL, body: 2, occ: 0, detail: L_MID.detail, seed: px + cy }, { z: z - 0.002 });
    }
  }
  // 아치: 기둥 사이 위쪽, 두꺼운 돌 띠의 반원
  for (const [xa, xb] of [[70, 226], [734, 892]]) {
    const cx = (xa + xb) / 2, r = (xb - xa) / 2;
    const arch = shapeFn(xa, 40, xb - xa, r + 30, (x, y) => {
      const d = Math.hypot(x - cx, (y - (r + 60)) * 1.0);
      return y < r + 60 && d >= r - 14 && d <= r ? 1 : 0;
    });
    paintSurface(L, arch, formBevel(arch, { width: 3, profile: 'round' }), { ramp: STONE, body: 2, pattern: patternOf('courses', { cell: [12, 14], seed: cx }), occ: 0, detail: L_MID.detail, seed: cx + 1 }, { z: z - 0.003 });
  }
}

// ---------------------------------------------------------------- 놀이 판: 봉인 고리·죔쇠·사슬·결정
/** 고리 조각 하나: 각 a0~a1(도), 반지름 r0~r1, 가운데 (cx, cy)를 dx, dy만큼 옮기고 rot도 기울인다 (떨어져 나간 조각) */
function ringPiece(/** @type {any} */ L, /** @type {number} */ a0, /** @type {number} */ a1, /** @type {number} */ r0, /** @type {number} */ r1,
  /** @type {number} */ dx, /** @type {number} */ dy, /** @type {number} */ rot, /** @type {number} */ seed, /** @type {number} */ z) {
  const [cx, cy] = RING;
  const pts = [];
  const n = Math.max(3, Math.round((a1 - a0) / 4));
  const rp = (/** @type {number} */ a, /** @type {number} */ r) => {
    const t = (a + rot) * Math.PI / 180;
    const ax = Math.cos(t) * r, ay = Math.sin(t) * r;
    const mx = Math.cos((a0 + a1) / 2 * Math.PI / 180) * (r0 + r1) / 2, my = Math.sin((a0 + a1) / 2 * Math.PI / 180) * (r0 + r1) / 2;
    return [Math.round(cx + ax + dx + (rot ? -Math.cos(((a0 + a1) / 2 + rot) * Math.PI / 180) * (r0 + r1) / 2 + mx : 0)),
      Math.round(cy + ay + dy + (rot ? -Math.sin(((a0 + a1) / 2 + rot) * Math.PI / 180) * (r0 + r1) / 2 + my : 0))];
  };
  for (let i = 0; i <= n; i++) pts.push(...rp(a0 + (a1 - a0) * i / n, r1));
  for (let i = n; i >= 0; i--) pts.push(...rp(a0 + (a1 - a0) * i / n, r0));
  const sh = shapePoly(pts);
  paintSurface(L, sh, formBevel(sh, { width: 4, profile: 'round' }),
    { ramp: STEEL, body: 3, pattern: patternSum(patternOf('panels', { cell: [18, 30], seed }), patternOf('streaks', { along: 'v', amount: 0.3, seed: seed + 1 })),
      wear: 0.45, vary: 0.25, occ: OCC_CAST, seed: seed + 2, light: { gloss: 0.45 } }, { z });
  return pts;
}

function paintNear(/** @type {any} */ L) {
  const [cx, cy, R, r] = RING;
  // 고리: 22.5도 조각 열여섯 중 오른쪽 아래 셋은 깨져 없다(열린 자리). 그 옆 둘은 금이 가 어긋났다.
  // 각도: 0 = 오른쪽, 90 = 아래 (y가 아래로)
  const pieces = [];
  for (let i = 0; i < 16; i++) {
    const a0 = i * 22.5 + 1, a1 = (i + 1) * 22.5 - 1;
    if (i === 1 || i === 2 || i === 3) continue;                          // 깨져 열린 자리 (오른쪽 아래)
    const loose = i === 0 ? [6, 5, 4] : i === 4 ? [-4, 9, -6] : [0, 0, 0];
    pieces.push([a0, a1, ...loose, i]);
  }
  for (const [a0, a1, dx, dy, rot, i] of pieces) ringPiece(L, a0, a1, r, R, dx, dy, rot, 300 + i * 7, zS - 0.002);
  // 안쪽 테: 고리 안 가장자리의 가는 홈에 남은 봉인 빛 (끊어진 점선, 옅은 청록)
  L.brush({ z: zS - 0.006, occ: 0, emis: 90 });
  for (let a = 0; a < 360; a += 0.6) {
    if (a > 18 && a < 95) continue;                                        // 깨진 자리에는 빛이 없다
    if (valueNoise(a / 9, 0, 41) < 0.45) continue;
    const t = a * Math.PI / 180;
    L.put(Math.round(cx + Math.cos(t) * (r + 3)), Math.round(cy + Math.sin(t) * (r + 3)), SEAL[valueNoise(a / 4, 1, 42) > 0.6 ? 3 : 2]);
  }
  // 고리를 잡던 죔쇠 넷 (위·왼·오른·왼쪽 아래): 고리 바깥에 물린 쇠 덩이와 벽으로 뻗은 굵은 막대
  L.brush({ z: zS - 0.004, occ: 0, emis: 0 });
  const clamps = [[270, 0, -1], [180, -1, 0], [0, 1, 0], [135, -1, 1]];
  for (const [deg, ox, oy] of clamps) {
    const t = deg * Math.PI / 180, bx = Math.round(cx + Math.cos(t) * (R + 4)), by = Math.round(cy + Math.sin(t) * (R + 4));
    const cb = shapeRect(bx - 10, by - 8, 20, 16);
    paintSurface(L, cb, formBevel(cb, { width: 3, profile: 'bevel' }), { ramp: STEEL, body: 2, pattern: patternOf('panels', { cell: [10, 8], bevel: 1, seed: deg }), occ: OCC_CAST, seed: deg + 1, light: { gloss: 0.3 } }, { z: zS - 0.005 });
    const len = deg === 0 ? 40 : deg === 135 ? 0 : deg === 270 ? 14 : 120;                    // 오른쪽 막대는 부러져 짧다, 왼쪽 아래는 막대가 없다 (떨어져 나갔다)
    if (len) {
      const rx0 = ox ? (ox > 0 ? bx + 10 : bx - 10 - len) : bx - 4, ry0 = oy ? (oy > 0 ? by + 8 : by - 8 - len) : by - 4;
      const rw = ox ? len : 8, rh = oy ? len : 8;
      paintSurface(L, shapeRect(rx0, Math.max(0, ry0), rw, rh), formRound({ of: ox ? 'cylinderX' : 'cylinder', box: [rx0, Math.max(0, ry0), rw, rh] }),
        { ramp: STEEL, body: 2, pattern: patternOf('streaks', { along: ox ? 'u' : 'v', amount: 0.3, seed: deg + 2 }), occ: OCC_CAST, seed: deg + 3, light: { gloss: 0.4 } }, { z: zS - 0.003 });
    }
  }
  // 사슬: 고리 둘레에서 늘어진 끊어진 사슬 넷 + 천장에서 내려오다 끊긴 사슬 셋. 고리 하나 = 가로 막대/세로 고리를 번갈아
  const chain = (/** @type {number} */ x0, /** @type {number} */ y0, /** @type {number} */ len, /** @type {number} */ sway, /** @type {number} */ seed, /** @type {number} */ z) => {
    L.brush({ z, occ: 0, emis: 0 });
    let x = x0;
    for (let k = 0; k < len; k += 5) {   // 고리 둘이 10px
      const y = y0 + k;
      x = x0 + Math.round(sway * Math.sin(k / 40 + seed));
      if (k % 10 === 0) { L.rect(x - 3, y, 7, 6, STEEL[3]); L.rect(x - 1, y + 2, 3, 2, STEEL[0]); L.put(x - 3, y, STEEL[5]); L.put(x - 2, y, STEEL[5]); }
      else { L.rect(x - 1, y, 3, 5, STEEL[4]); L.put(x - 1, y, STEEL[6]); L.put(x + 1, y + 4, STEEL[2]); }
    }
    // 끊긴 끝: 벌어진 고리 하나
    const ye = y0 + len;
    L.put(x - 2, ye, STEEL[3]); L.put(x + 2, ye + 1, STEEL[3]); L.put(x + 3, ye + 2, STEEL[2]);
  };
  chain(cx - 106, cy + 92, 70, 3, 1, zS - 0.007);
  chain(cx + 60, cy + 116, 46, 2, 2, zS - 0.007);
  chain(cx - 150, cy + 10, 96, 4, 3, zS - 0.007);
  chain(cx + 150, cy + 66, 30, 2, 4, zS - 0.007);
  chain(330, 0, 64, 2, 5, zS - 0.007);
  chain(628, 0, 104, 3, 6, zS - 0.007);
  chain(560, 0, 40, 1, 7, zS - 0.007);
  // 창백한 결정: 양옆 벽을 따라 자란 덩이. 덩이마다 길이·기울기가 다른 결정 여럿, 위로 갈수록 크다 (볼거리는 위와 옆)
  const crystals = /** @type {number[][]} */ ([]);
  const cluster = (/** @type {number} */ bx, /** @type {number} */ by, /** @type {number} */ n, /** @type {number} */ size, /** @type {number} */ side, /** @type {number} */ seed, dim = false) => {
    // 밑동: 벽에 들러붙은 거친 바위 덩이 (결정이 여기서 자란다)
    const bw = Math.round(size * 0.7), bh = Math.round(size * 0.35);
    const base = shapeFn(bx - bw / 2, by - bh / 2, bw, bh, (x, y) => {
      const dx = (x - bx) / (bw / 2), dy = (y - by) / (bh / 2);
      return dx * dx + dy * dy <= 0.8 + 0.4 * valueNoise(x / 6, y / 6, seed) ? 1 : 0;
    });
    paintSurface(L, base, formFacet(formRound({ of: 'sphere', box: [bx - bw / 2, by - bh / 2, bw, bh] }), { cell: [8, 8], seed }),
      { ramp: STONE, body: 2, occ: OCC_CAST, seed, light: { gloss: 0.1 } }, { z: zS - 0.0075 });
    const shards = [];
    for (let k = 0; k < n; k++) {
      const len = size * (0.4 + Math.pow(rnd(seed, k, 51), 0.7) * 0.8), wid = Math.max(5, len * (0.2 + rnd(seed, k, 52) * 0.12));
      // 벽에서 밖(side 쪽)과 위로: -90 = 위. side 1이면 오른쪽 위, -1이면 왼쪽 위로 기운다
      const ang = (-90 + side * (10 + rnd(seed, k, 53) * 70)) * Math.PI / 180;
      const ox = bx + Math.round((rnd(seed, k, 55) - 0.5) * bw * 0.7), oy = by + Math.round((rnd(seed, k, 56) - 0.6) * bh * 0.6);
      shards.push({ ox, oy, len, wid, ang, k });
    }
    shards.sort((a, b) => b.len - a.len);                                    // 큰 것 뒤, 작은 것 앞
    for (const { ox, oy, len, wid, ang, k } of shards) {
      const ux = Math.cos(ang), uy = Math.sin(ang), nx = -uy, ny = ux;
      const tip = [ox + ux * len, oy + uy * len], mid = [ox + ux * len * 0.74, oy + uy * len * 0.74];
      const pts = [ox + nx * wid * 0.42, oy + ny * wid * 0.42, mid[0] + nx * wid / 2, mid[1] + ny * wid / 2, tip[0], tip[1],
        mid[0] - nx * wid / 2, mid[1] - ny * wid / 2, ox - nx * wid * 0.42, oy - ny * wid * 0.42].map(Math.round);
      const sh = shapePoly(pts);
      paintSurface(L, sh, formFacet(formBevel(sh, { width: 2, profile: 'chamfer' }), { cell: [Math.max(5, wid * 0.9), Math.max(6, len * 0.5)], seed: seed + k, tilt: 1.3 }),
        { ramp: CRYS, body: dim ? 1 + (k % 2) : 3 + (k % 2), occ: OCC_CAST, seed: seed + k, emis: dim ? 0 : 14, light: { gloss: dim ? 0.4 : 0.8, transl: 0.4 } }, { z: zS - 0.008 - k * 0.0005 });
      L.brush({ z: zS - 0.0095 - k * 0.0005, occ: 0, emis: dim ? 0 : 60 });           // 속심: 결정 가운데 한 줄 (옅게 빛난다)
      if (!dim) for (let t = 0.25; t < 0.8; t += 0.02) L.put(Math.round(ox + ux * len * t), Math.round(oy + uy * len * t), CRYS[t > 0.6 ? 6 : 5]);
    }
    if (!dim) crystals.push([bx + side * size * 0.3, by - size * 0.4, size]);
  };
  cluster(14, 168, 7, 92, 1, 601);              // 왼쪽 벽 위 (가장 크다)
  cluster(92, 66, 5, 54, 1, 602);               // 왼쪽 기둥 머리
  cluster(244, 120, 4, 40, 1, 603);             // 안쪽 기둥 위
  cluster(10, 392, 4, 40, 1, 604, true);        // 왼쪽 아래 (싸움 띠 옆: 작고 어둡게, 빛 없음)
  cluster(946, 150, 7, 98, -1, 611);            // 오른쪽 벽 위
  cluster(868, 54, 4, 50, -1, 612);
  cluster(716, 142, 4, 38, -1, 613);
  cluster(950, 410, 4, 42, -1, 614, true);
  cluster(cx - 128, cy - 100, 3, 30, -1, 621);  // 고리 위 (봉인 틈에서 자랐다)
  cluster(cx + 138, cy - 78, 3, 26, 1, 622);
  bakeOcclusion(L, { reach: 4, contact: 0.7, crevice: 0.5 });
  return crystals;
}

// ---------------------------------------------------------------- 가운데 싸움 띠를 어둡게: 바닥 쪽 짙은 그늘 (가장 앞, 빛 없음)
function paintShade(/** @type {any} */ L) {
  // 반투명이 없으므로 아래쪽만 계단식 짙은 남색 띠로 덮는다 (타일이 놓일 바닥 근처: 여기는 게임 타일에 거의 가린다)
  L.brush({ z: zS - 0.05, occ: 0 });
  for (let y = 476; y < H; y++) for (let x = 0; x < W; x++) {
    const k = (y - 476) / (H - 476) + (valueNoise(x / 40, y / 10, 61) - 0.5) * 0.3;
    if (k > 0.25) L.put(x, y, CHAMBER[k > 0.6 ? 0 : 1]);
  }
}

// ---------------------------------------------------------------- 굽기
let CRYSTALS = /** @type {number[][]} */ ([]);
const stages = [
  { name: 'sky', paint(/** @type {any} */ ctx) { paintSky(ctx.layers.sky); } },
  { name: 'back', paint(/** @type {any} */ ctx) { paintBack(ctx.layers[L_BACK.slot], L_BACK.z); } },
  { name: 'mid', paint(/** @type {any} */ ctx) { paintMid(ctx.layers[L_MID.slot], L_MID.z); } },
  { name: 'near', paint(/** @type {any} */ ctx) { CRYSTALS = paintNear(ctx.layers.surface); paintShade(ctx.layers.surface); } },
];

const KEY = { color: LIGHT_C, intensity: 0.55 };
const near = [0.1, 0.11, 0.15];
const slice = (/** @type {number[]} */ r, /** @type {number} */ b, n = 2) => r.slice(Math.max(0, b - n), b + n + 1);
const lightCore = LIGHT_C.map((c) => c * 2.2 * 2), crysCore = CRYS_C.map((c) => c * 0.6 * 3);
const o = { steps: 5, from: 0, to: 1, litClamp: 0.8, fill: near };
const PAL = {
  ramps: [CHAMBER, STONE, STEEL, CRYS, SKYC, SEAL,
    ...mixRamps([slice(STEEL, 4), slice(STONE, 3), slice(CHAMBER, 3), slice(CRYS, 4)], [lightCore], o),
    ...mixRamps([slice(STEEL, 3), slice(STONE, 3), slice(CHAMBER, 2)], [crysCore], { ...o, steps: 4 }),
  ],
};
const budget = paletteBudget(PAL);
registerPalette('arena', buildPalette(PAL));

const ENV = withUrlEnv(stack.apply(mergeEnv({
  palette: 'arena',
  sky: { top: hexToLinear(0xa8c0d8), bottom: hexToLinear(0x4a6080) },
  ambient: { near, far: [0.12, 0.14, 0.19] },
  sun: { color: KEY.color, intensity: KEY.intensity },
  gi: { sky: [0.03, 0.04, 0.06], emissiveGain: 2.0 },
  dark: 0.35, darkFar: 0.25, darkAmbient: 0.6,
  lights: { wobble: 0, soak: 40, shadow: 8, penumbra: 0.3, normal: 0.6, dither: 0.02 },
  bloom: { threshold: 0.85, intensity: 0.8, radius: 6, halo: 0 },
  toe: [0.006, 0.0062, 0.008, 5],
  litClamp: 0.8, emissiveGain: 0.6,
}, keyLight({ azimuth: 90, elevation: 78 }))));

function lights() {
  const out = [{ name: 'oculus', x: OCU[0], y: OCU[1] + 10, color: LIGHT_C, intensity: 3.0, radius: 380, kind: 'point', important: true },
    { name: 'oculus2', x: OCU[0] + 10, y: 150, color: LIGHT_C, intensity: 0.9, radius: 230, kind: 'point', important: true }];
  for (const [x, y, s] of CRYSTALS) out.push({ name: `c${x}_${y}`, x, y, color: CRYS_C, intensity: 0.25 + s / 300, radius: 30 + s, kind: 'point', soft: true });
  out.push({ name: 'seal', x: RING[0], y: RING[1], color: SEAL_C, intensity: 0.35, radius: 150, kind: 'point', soft: true });
  return out;
}

/** @param {any} app */
const scene = (app) => ({
  camera: { x: 0, y: 0 },
  enter() {
    const baked = bakeScene({ layers: stack.layers, stages, view: [W, H], size: [W, H], seed: 5 });
    app.renderer.setEnvironment(ENV);
    app.renderer.preloadPalette('arena');
    app.setLayers(baked);
  },
  /** @param {any} r */
  render(r) { for (const l of lights()) r.addLight(l); },
  inspect: () => ({ palette: budget.count, lights: lights().length }),
  boxes: () => [],
});

const app = await createApp({ canvas: /** @type {HTMLCanvasElement} */ (document.getElementById('view')), width: W, height: H,
  seed: 5, rendererOptions: { depth: stack.depth }, scenes: { main: scene }, initial: 'main' });
const px = /** @type {any} */ (globalThis).__px;
if (px) px.lights = () => lights();
app.start();
