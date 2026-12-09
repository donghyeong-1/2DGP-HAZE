// @ts-check
// 《헤이즈》 테마 haze(구역 3 감시자의 탑) 방 장면: 방 템플릿 격자(rooms/<템플릿>.json, tools/bake_room.py가 쓴다)에서 방 하나를 굽는다.
// ?room=<템플릿>&part=<부분>. 씨앗은 방 이름에서(ROOM.seed). 틀은 구역 1 장면(room_cell/main.js)과 같고 그림의 말투가 다르다 (M3b 12/10).
//   all 합친 것(보기용) · room 방 그림(알파는 depth) · plankmask 얇은 발판만 · plug 문 칸을 벽으로 막은 방 · far 원경 · mid 중경(비교용 _pc)
// 계획은 DECISIONS.md. 격자 한 칸 = 그림 30px (게임 60px = 도트 2px). 충돌은 격자 그대로: 벽 칸은 꽉, 얇은 발판의 윗면은 칸의 윗줄.
// 단단한 것은 모두 큰 다듬은 석재 + 강철 골조, 밟고 내려설 수 있는 얇은 발판은 모두 강철 격자 (재질로 벽과 발판을 가른다).
import {
  createApp, setFrame, withUrlEnv, bakeScene, layerStack, buildPalette, paletteBudget, registerPalette, hexToLinear, rampFrom,
  mixRamps, paintSurface, shapeRect, shapeFn, shapeEdge, shapeOp, formFlat, formBevel, formPlane, formRound, formRidged, formRelief,
  patternOf, patternSum, Z, bakeOcclusion, hash2, valueNoise, mergeEnv, keyLight,
} from './engine/pixelcore.js';

const Q = new URLSearchParams(globalThis.location?.search ?? '');
const PART = Q.get('part') || 'all';
const ROOM = await (await fetch(`./rooms/${Q.get('room') || 'pillars_08'}.json`)).json();
const RS = ROOM.seed % 9973;                     // 방 씨앗 (템플릿 이름의 crc32)
const PLUG = PART === 'plug';
const C = ROOM.cell;
const [RW, RH] = ROOM.size;
const BG = PART === 'far' || PART === 'mid';
const W = PART === 'far' ? 960 : PART === 'mid' ? 1440 : RW;
const H = BG ? 540 : RH;
setFrame(W, H);
const ROWS = /** @type {string[]} */ (ROOM.rows);
const NR = ROWS.length, NC = ROWS[0].length;
const DOORS = 'LRUD';
const at = (/** @type {number} */ c, /** @type {number} */ r) => {
  if (c < 0 || c >= NC || r < 0 || r >= NR) return '#';
  const ch = ROWS[r][c];
  return PLUG && DOORS.includes(ch) ? '#' : ch;
};
const isSolid = (/** @type {number} */ c, /** @type {number} */ r) => at(c, r) === '#';

// ---------------------------------------------------------------- 색 (어두움 -> 밝음). 지금 화면(tile_set_haze, far_haze)의 청록을 잇고 캐릭터·이펙트보다 채도를 낮춘다
const SLATE = rampFrom([0x081316, 0x12242a, 0x1d363d, 0x2b4b52, 0x3d636a, 0x557d82, 0x739a9c, 0x96b8b6], 10);  // 다듬은 석재: 청록 섞인 회색 (cell STONE보다 초록 쪽)
const PLATE = rampFrom([0x070b0f, 0x131d25, 0x22303a, 0x354550, 0x4c5e68, 0x6a7d86, 0x92a5aa, 0xc2d0d2], 10);  // 강철 골조·격자 (푸른 쇠)
const BRONZE = rampFrom([0x100d08, 0x272012, 0x41361e, 0x5f5130, 0x7e6e47, 0x9e8f66], 7);                    // 감시자 문장·문 표지 (바랜 청동, 드물게)
const CRYS = rampFrom([0x07201f, 0x0d3a39, 0x145a56, 0x1f8277, 0x3fb29f, 0x86dfcc, 0xd2fbf0], 8);             // 헤이즈 결정 (빛을 낸다)
const GLASS = rampFrom([0x030a0c, 0x08181b, 0x10292c, 0x1a3c3e], 4);                                        // 꺼진 화면 유리
const SCREEN = rampFrom([0x0c3a37, 0x23806f, 0x74dcc2], 4);                                                 // 켜진 화면 (빛)
const CABLE = rampFrom([0x040506, 0x0c0f12, 0x171c21, 0x262d33], 5);                                       // 굵은 전선 (고무)
const LENS = rampFrom([0x4d7a8c, 0xa9dcec, 0xf0fbff], 4);                                                   // 탐조등 유리 (빛)
const OUTLINE = rampFrom([0x020607, 0x061013], 2);                                                         // 실루엣 테두리 (캐릭터 윤곽선 계열)
const SKY = rampFrom([0x020a0c, 0x061619, 0x0c2428, 0x143338, 0x1e454a, 0x2b585c], 8);                   // (비교용 _pc 배경) 청록 안개 하늘
const FAR = rampFrom([0x020709, 0x051014, 0x0a1a1e, 0x10262b, 0x183339], 7);
const MID = rampFrom([0x03080a, 0x071012, 0x0d1a1d, 0x142428, 0x1c3034, 0x253c40], 8);
const WIN = rampFrom([0x0f4a44, 0x2a8f7f, 0x6fd8c2], 3);

// 빛 (선형 rgb): 결정은 청록, 탐조등은 옅은 청백, 문은 찬빛. 붉은색은 쓰지 않는다 (레이저·적 예고의 색)
const CRYS_C = hexToLinear(0x5fe8d4), SEARCH_C = hexToLinear(0xc8f0ff), DOOR_C = hexToLinear(0x8fd8e8), KEY_C = hexToLinear(0x9cc8d8);

const stack = layerStack({ planes: 2, sky: true, haze: { color: 0x0e3036, from: 0.2, to: 0.38 } });
const L_MID = stack.planes[0], L_FAR = stack.planes[1];
/** @type {any[]} 방 특징이 그리면서 더하는 빛 (결정 틈, 켜진 화면) */
const EXTRA_LIGHTS = [];

// ---------------------------------------------------------------- 격자에서 덩어리 찾기 (cell과 같다)
function components() {
  const seen = new Set(), out = [];
  for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (!isSolid(c, r) || seen.has(r * NC + c)) continue;
    const cells = [], q = [[c, r]]; seen.add(r * NC + c);
    while (q.length) {
      const [x, y] = /** @type {number[]} */ (q.pop()); cells.push([x, y]);
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const nx = x + dx, ny = y + dy;
        if (nx < 0 || ny < 0 || nx >= NC || ny >= NR || !isSolid(nx, ny) || seen.has(ny * NC + nx)) continue;
        seen.add(ny * NC + nx); q.push([nx, ny]);
      }
    }
    const xs = cells.map((p) => p[0]), ys = cells.map((p) => p[1]);
    const c0 = Math.min(...xs), c1 = Math.max(...xs), r0 = Math.min(...ys), r1 = Math.max(...ys);
    out.push({ cells, c0, c1, r0, r1, edge: c0 === 0 || r0 === 0 || c1 === NC - 1 || r1 === NR - 1 });
  }
  return out;
}
function planks() {
  const out = [];
  for (let r = 0; r < NR; r++) {
    let c = 0;
    while (c < NC) {
      if (at(c, r) !== '=') { c++; continue; }
      let e = c; while (at(e + 1, r) === '=') e++;
      out.push({ r, c0: c, c1: e }); c = e + 1;
    }
  }
  return out;
}
const COMPS = components(), PLANKS = planks();
const cellMask = (/** @type {(c: number, r: number) => boolean} */ fn) => shapeFn(0, 0, RW, RH, (x, y) => (fn(Math.floor(x / C), Math.floor(y / C)) ? 1 : 0));
const solidAbove = (/** @type {number} */ c, /** @type {number} */ r) => { let k = r - 1; while (k >= 0 && !isSolid(c, k) && at(c, k) !== '=') k--; return k; };
const doorCells = (/** @type {string} */ d) => { const out = []; for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) if (ROWS[r][c] === d) out.push([c, r]); return out; };
const scaffoldFoot = (/** @type {any} */ p) => { for (let k = p.r + 1; k < Math.min(NR, p.r + 4); k++) if (isSolid(p.c0 + 1, k)) return k; return -1; };
const nearDoor = (/** @type {number} */ c, /** @type {number} */ r, /** @type {number} */ d = 2) => doorCells('L').concat(doorCells('R'), doorCells('U'), doorCells('D')).some(([dc, dr]) => Math.abs(dr - r) <= d && Math.abs(dc - c) <= d);
const nearLamp = (/** @type {number} */ x, /** @type {number} */ d) => ROOM.lamps.some((/** @type {any} */ l) => Math.abs(l.x - x) < d);

// ---------------------------------------------------------------- 큰 다듬은 석재
const zS = Z.SURFACE;
/** 석재 배치: 단(높이 hMin~hMax)마다 돌 폭(wMin~wMax)이 다르고 이음이 어긋난다. (x, y) -> 단 i, 돌 j, 돌 안의 dx·dy, 돌의 w·h */
function ashlarLayout(/** @type {number} */ seed, /** @type {number} */ hMin, /** @type {number} */ hMax, /** @type {number} */ wMin, /** @type {number} */ wMax) {
  const courseOf = new Int16Array(RH), top = [], hs = [], maps = [], widths = [];
  let y = -Math.floor(hash2(seed, 1, 501) * hMax), i = 0;
  while (y < RH) {
    const h = hMin + Math.floor(hash2(i, seed, 502) * (hMax - hMin + 1));
    for (let yy = Math.max(0, y); yy < Math.min(RH, y + h); yy++) courseOf[yy] = i;
    top.push(y); hs.push(h);
    const m = new Int32Array(RW), ws = [];
    let x = -Math.floor(hash2(i, seed, 503) * wMax), j = 0;
    while (x < RW) {
      const w = wMin + Math.floor(hash2(i * 131 + j, seed, 504) * (wMax - wMin + 1));
      for (let xx = Math.max(0, x); xx < Math.min(RW, x + w); xx++) m[xx] = (j << 8) | Math.min(255, xx - x);
      ws.push(w); x += w; j++;
    }
    maps.push(m); widths.push(ws); y += h; i++;
  }
  return (/** @type {number} */ px, /** @type {number} */ py) => {
    const ci = courseOf[py], v = maps[ci][px], j = v >> 8;
    return { i: ci, j, dx: v & 255, dy: py - top[ci], h: hs[ci], w: widths[ci][j] };
  };
}

/** 석재 한 판: 돌마다 1px 줄눈, 깎은 모서리(윗·왼 밝게, 아래·오른 어둡게), 넷 중 하나는 안으로 판 사각 판(inset: 위·왼 안쪽 그늘, 아래·오른 안쪽 빛),
 *  돌마다 한 단씩 다른 바탕, 드물게 깨진 귀퉁이. 번진 얼룩은 없다 (경계가 분명한 덩어리) */
function ashlar(/** @type {any} */ L, /** @type {(x: number, y: number) => boolean} */ inside, /** @type {number} */ seed, /** @type {number} */ z, /** @type {any} */ o = {}) {
  const ramp = o.ramp ?? SLATE, base = o.body ?? 6, [bx, by, bw, bh] = o.box ?? [0, 0, RW, RH];
  const lay = ashlarLayout(seed + RS, o.hMin ?? 13, o.hMax ?? 18, o.wMin ?? 26, o.wMax ?? 54);
  const insetP = o.inset ?? 0.25;
  const cls = (/** @type {number} */ x, /** @type {number} */ y) => {
    const st = lay(x, y);
    if (st.dy === 0 || st.dx === 0) return 1;                                        // 줄눈
    const k = hash2(st.i * 977 + st.j, seed, 506);
    if (k < 0.12 && st.dy <= 2 && st.dx <= 3 - st.dy) return 1;                        // 깨진 윗왼 귀퉁이
    if (st.dy === 1) return 2;                                                        // 윗모서리
    if (st.dy === st.h - 1) return 3;                                                 // 아랫모서리
    if (st.dx === 1) return 4;                                                        // 왼모서리
    if (st.dx === st.w - 1) return 5;                                                 // 오른모서리
    if (k > 1 - insetP && st.w >= 22 && st.h >= 12) {                                 // 판 돌: 안으로 판 사각
      const ix0 = 4, iy0 = 4, ix1 = st.w - 5, iy1 = st.h - 5;
      if (st.dx >= ix0 && st.dx <= ix1 && st.dy >= iy0 && st.dy <= iy1) {
        if (st.dy === iy0 || st.dx === ix0) return 8;
        if (st.dy === iy1 || st.dx === ix1) return 9;
        return 6;
      }
    }
    const sid = st.i * 977 + st.j, q = hash2(sid, seed, 507);
    if (q < 0.16 && st.h >= 10) {                                                    // 실금: 윗모서리에서 비스듬히 내려오는 1px 금 (꺾이며, 돌 높이의 3/4까지)
      const cx0 = 3 + Math.floor(hash2(sid, seed, 508) * Math.max(1, st.w - 8)), sl = (hash2(sid, seed, 509) - 0.5) * 1.4;
      if (st.dy < st.h * 0.75 && st.dx === cx0 + Math.floor(st.dy * sl) + (hash2(sid, st.dy >> 2, 510) < 0.5 ? 0 : 1)) return 3;
    }
    if (q > 0.72 && st.dy > 2 && st.dy < st.h - 2 && st.dx > 2 && st.dx < st.w - 2 && hash2(Math.floor(x / 2), Math.floor(y / 2), seed + 511) < 0.045) return 3;   // 곰보 (2px)
    const h = hash2(sid, seed, 505);
    return h < 0.28 ? 6 : h > 0.82 ? 7 : 0;
  };
  const sh = shapeFn(bx, by, bw, bh, (x, y) => (inside(x, y) ? 1 : 0));
  const form = formBevel(sh, { width: 2, profile: 'round' });
  const bodies = [[0, 0], [1, -5], [2, 3], [3, -3], [4, 1], [5, -2], [6, -1], [7, 1], [8, -3], [9, 2]];
  for (const [c, d] of bodies) {
    const part = shapeFn(bx, by, bw, bh, (x, y) => (inside(x, y) && cls(x, y) === c ? 1 : 0));
    paintSurface(L, part, form, { ramp, body: Math.max(0, Math.min(ramp.length - 1, base + d)), occ: 255, seed: seed + c }, { z });
  }
}

/** 구획: 방 가장자리 덩어리를 강철 리브로 나눈 x 구간들 [[x0, x1, 리브 x 또는 -1]] (7~13칸마다, 씨앗으로) */
function bays() {
  const ribs = [];
  let c = 4 + Math.floor(hash2(RS, 1, 601) * 5);
  while (c < NC - 3) { ribs.push(c * C + 11 + Math.floor(hash2(c, RS, 602) * 8)); c += 7 + Math.floor(hash2(c, RS, 603) * 7); }
  const out = []; let x0 = 0;
  for (const rx of ribs) { out.push([x0, rx]); x0 = rx + 8; }
  out.push([x0, RW]);
  return { ribs, spans: out };
}
const BAYS = bays();
/** 구획마다 다른 돌 크기 (같은 돌이 큰 면에 되풀이되지 않게) */
const BAY_SIZES = [
  { hMin: 13, hMax: 17, wMin: 26, wMax: 46, inset: 0.22 },
  { hMin: 16, hMax: 20, wMin: 38, wMax: 60, inset: 0.35 },
  { hMin: 9, hMax: 12, wMin: 18, wMax: 32, inset: 0.0 },
  { hMin: 14, hMax: 15, wMin: 44, wMax: 58, inset: 0.5 },
];

/** 강철 I형 리브 (세로 8px): 양쪽 날개 2px(왼쪽 밝게, 오른쪽 어둡게), 가운데 몸통, 날개에 리벳 (간격은 씨앗으로 흔들린다) */
function ribV(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ y0, /** @type {number} */ y1, /** @type {number} */ seed) {
  const sh = shapeRect(x, y0, 8, y1 - y0);
  paintSurface(L, sh, formRound({ of: 'cylinder', box: [x, y0, 8, y1 - y0] }), { ramp: PLATE, body: 4, pattern: patternOf('streaks', { along: 'v', amount: 0.25, seed }), wear: 0.3, occ: 255, seed }, { z: zS - 0.009 });
  L.brush({ z: zS - 0.011, occ: 255 });
  L.vline(x, y0, y1 - 1, PLATE[6]); L.vline(x + 1, y0, y1 - 1, PLATE[5]);
  L.vline(x + 2, y0, y1 - 1, PLATE[1]); L.vline(x + 5, y0, y1 - 1, PLATE[2]);
  L.vline(x + 6, y0, y1 - 1, PLATE[3]); L.vline(x + 7, y0, y1 - 1, PLATE[1]);
  for (let y = y0 + 5 + Math.floor(hash2(seed, 1, 604) * 6); y < y1 - 3; y += 9 + Math.floor(hash2(y, seed, 605) * 5)) {
    L.put(x + 1, y, PLATE[8]); L.put(x + 1, y + 1, PLATE[3]); L.put(x + 6, y, PLATE[6]); L.put(x + 6, y + 1, PLATE[1]);
  }
}
/** 가로 강철 띠 (옆벽, 6px) */
function bandH(/** @type {any} */ L, /** @type {number} */ x0, /** @type {number} */ x1, /** @type {number} */ y, /** @type {number} */ seed) {
  const sh = shapeRect(x0, y, x1 - x0, 6);
  paintSurface(L, sh, formBevel(sh, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 4, wear: 0.35, occ: 255, seed }, { z: zS - 0.009 });
  L.brush({ z: zS - 0.011, occ: 255 });
  L.hline(x0, x1 - 1, y, PLATE[7]); L.hline(x0, x1 - 1, y + 5, PLATE[1]);
  for (let x = x0 + 4 + Math.floor(hash2(seed, 2, 606) * 5); x < x1 - 2; x += 10 + Math.floor(hash2(x, seed, 607) * 6)) { L.put(x, y + 2, PLATE[8]); L.put(x, y + 3, PLATE[2]); }
}

/** 실루엣 테두리: 단단한 칸이 빈 칸·발판 칸과 닿는 옆·아랫면에 짙은 1px */
function outlines(/** @type {any} */ L) {
  L.brush({ z: zS - 0.03, occ: 255, emis: 0 });
  const open = (/** @type {number} */ c, /** @type {number} */ r) => c >= 0 && r >= 0 && c < NC && r < NR && !isSolid(c, r);
  for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (!isSolid(c, r)) continue;
    const x0 = c * C, y0 = r * C, topOpen = open(c, r - 1);
    if (open(c - 1, r)) L.vline(x0, y0 + (topOpen ? 2 : 0), y0 + C - 1, OUTLINE[1]);
    if (open(c + 1, r)) L.vline(x0 + C - 1, y0 + (topOpen ? 2 : 0), y0 + C - 1, OUTLINE[1]);
    if (open(c, r + 1)) L.hline(x0, x0 + C - 1, y0 + C - 1, OUTLINE[1]);
  }
}

// ---------------------------------------------------------------- 방(놀이 판) 그리기
/** @param {any} L PixelBuf @param {boolean} planksOnly */
function paintRoom(L, planksOnly) {
  if (planksOnly) { for (const p of PLANKS) plankRun(L, p); return; }
  const shell = COMPS.filter((k) => k.edge);
  const inShell = new Set(shell.flatMap((k) => k.cells.map(([c, r]) => r * NC + c)));
  const floorTop = Math.min(...shell.filter((k) => k.r1 === NR - 1).map((k) => k.r0)) * C;
  // (1) 건물: 가장자리 덩어리를 구획(리브 사이)마다 다른 돌 크기로
  const sideCol = (/** @type {number} */ c) => c <= 1 || c >= NC - 2;
  const bandRows = [];                                                    // 옆벽 가로 띠: 5~8칸마다
  for (let r = 3 + Math.floor(hash2(RS, 3, 608) * 3); r < NR - 2; r += 5 + Math.floor(hash2(r, RS, 609) * 4)) bandRows.push(r);
  BAYS.spans.forEach(([x0, x1], bi) => {
    const size = BAY_SIZES[Math.floor(hash2(bi, RS, 610) * BAY_SIZES.length)];
    ashlar(L, (x, y) => x >= x0 && x < x1 && inShell.has(Math.floor(y / C) * NC + Math.floor(x / C)), 3 + bi * 11, zS,
      { box: [x0, 0, x1 - x0, RH], body: 6 + (hash2(bi, RS, 611) < 0.3 ? -1 : 0), ...size });
  });
  // 리브: 바닥·천장 덩어리를 세로로 가로지른다 (그 열에서 이어진 벽 칸만큼)
  BAYS.ribs.forEach((rx, i) => {
    const c = Math.floor((rx + 4) / C);
    let r = 0;
    while (r < NR) {
      if (!inShell.has(r * NC + c) || !inShell.has(r * NC + Math.floor(rx / C)) || !inShell.has(r * NC + Math.floor((rx + 7) / C))) { r++; continue; }
      let e = r; while (e + 1 < NR && inShell.has((e + 1) * NC + c) && inShell.has((e + 1) * NC + Math.floor(rx / C)) && inShell.has((e + 1) * NC + Math.floor((rx + 7) / C))) e++;
      const top = r * C + (isSolid(c, r - 1) || r === 0 ? 0 : 5), bot = (e + 1) * C;
      ribV(L, rx, top, bot, 700 + i * 7 + r);
      r = e + 1;
    }
  });
  // 옆벽 가로 띠
  for (const r of bandRows) for (const side of [0, 1]) {
    const cs = side === 0 ? [0, 1] : [NC - 2, NC - 1];
    const solidCols = cs.filter((c) => inShell.has(r * NC + c) && !DOORS.includes(ROWS[r][c]));
    if (!solidCols.length || nearDoor(cs[0], r, 1)) continue;
    const xa = Math.min(...solidCols) * C, xb = (Math.max(...solidCols) + 1) * C;
    bandH(L, xa, xb, r * C + 12, 800 + r + side);
  }
  // (2) 천장 아랫면: 강철 들보 + 브래킷 + 들보 사이에 늘어진 전선
  ceilingGirders(L);
  // (3) 문 둘레: 강철 상인방(들보), 문틀 기둥, 문 위 작은 표시등
  if (!PLUG) for (const d of ['L', 'R']) {
    const cells = doorCells(d);
    if (!cells.length) continue;
    const c = cells[0][0], r0 = Math.min(...cells.map((p) => p[1])), r1 = Math.max(...cells.map((p) => p[1]));
    const inner = d === 'L' ? C : c * C;
    const lx = d === 'L' ? 0 : c * C - 10, lw = C + 10;
    const lintel = shapeRect(lx, r0 * C - 9, lw, 9);
    paintSurface(L, lintel, formBevel(lintel, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 4, wear: 0.3, occ: 255, seed: 32 }, { z: zS - 0.012 });
    L.brush({ z: zS - 0.016, occ: 255 });
    L.hline(lx, lx + lw - 1, r0 * C - 9, PLATE[7]); L.hline(lx, lx + lw - 1, r0 * C - 7, PLATE[2]); L.hline(lx, lx + lw - 1, r0 * C - 3, PLATE[2]); L.hline(lx, lx + lw - 1, r0 * C - 1, PLATE[1]);
    for (let x = lx + 3; x < lx + lw - 2; x += 7) L.put(x, r0 * C - 5, PLATE[7]);
    const jx = d === 'L' ? inner - 5 : inner;
    const jamb = shapeRect(jx, r0 * C, 5, (r1 - r0 + 1) * C);
    paintSurface(L, jamb, formRound({ of: 'cylinder', box: [jx, r0 * C, 5, (r1 - r0 + 1) * C] }), { ramp: PLATE, body: 3, wear: 0.4, occ: 255, seed: 33 }, { z: zS - 0.012 });
    L.brush({ z: zS - 0.016, occ: 255 });
    for (let y = r0 * C + 8; y < (r1 + 1) * C - 6; y += 17) L.rect(jx, y, 5, 2, PLATE[6]);
    const ix = d === 'L' ? lx + lw - 9 : lx + 5;                                         // 문 위 표시등: 청동 테 + 청록 빛 2px
    L.rect(ix - 1, r0 * C - 15, 5, 5, BRONZE[3]); L.put(ix - 1, r0 * C - 15, BRONZE[5]);
    L.brush({ z: zS - 0.02, occ: 255, emis: 110 });
    L.rect(ix, r0 * C - 14, 3, 3, SCREEN[2]);
    L.brush({ emis: 0 });
  }
  // (4) 왼벽 안쪽 세로 도관 + 이음 상자 (천장 들보에서 문 상인방 위까지)
  {
    const lc = doorCells('L'), top = C + 8, bot = lc.length ? Math.min(...lc.map((p) => p[1])) * C - 16 : floorTop - 2;
    const px = C + 2, pw = 4;
    if (bot - top > 30 && !isSolid(1, Math.floor((top + 10) / C))) {
      paintSurface(L, shapeRect(px, top, pw, bot - top), formRound({ of: 'cylinder', box: [px, top, pw, bot - top] }),
        { ramp: PLATE, body: 3, pattern: patternOf('streaks', { along: 'v', amount: 0.3, seed: 81 }), wear: 0.4, occ: 0, seed: 82 }, { z: Z.PROP });
      const by = top + 24 + Math.floor(hash2(RS, 4, 83) * Math.max(1, bot - top - 50));
      const box = shapeRect(px - 3, by, 10, 13);
      paintSurface(L, box, formBevel(box, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 4, occ: 0, seed: 84 }, { z: Z.PROP - 0.004 });
      L.brush({ z: Z.PROP - 0.008, occ: 0 });
      L.hline(px - 3, px + 6, by, PLATE[7]); L.put(px - 2, by + 2, PLATE[8]); L.put(px + 5, by + 2, PLATE[8]); L.put(px - 2, by + 10, PLATE[6]); L.put(px + 5, by + 10, PLATE[6]);
      L.brush({ z: Z.PROP - 0.01, occ: 0, emis: 90 }); L.rect(px + 1, by + 5, 2, 2, SCREEN[1]); L.brush({ emis: 0 });
    }
  }
  // (5) 떠 있는 덩어리: 석재 받침 + 강철 앵글
  for (const k of COMPS.filter((k) => !k.edge)) hangingBlock(L, k);
  // (6) 통로를 매단 쇠막대
  for (const p of PLANKS) if (!(scaffoldFoot(p) > 0 && (p.c1 - p.c0 + 1) <= 6)) hangers(L, p);
  for (const p of PLANKS) plankRun(L, p);
  // (7) 밟는 윗면
  walkTops(L);
  spikePits(L);
  // (8) 방마다 다른 것
  for (const f of roomFeatures()) f(L, floorTop);
  underBuds(L);
  // (9) 등: 게임의 소품 자리 그대로 (결정 기둥, 탐조등, 깨진 결정은 빛만)
  for (const lm of ROOM.lamps) lampAt(L, lm);
  outlines(L);
  bakeOcclusion(L, { reach: 4, contact: 0.8, crevice: 0.6 });
}

/** 천장 아랫면이 같은 높이로 이어지는 구간마다 강철 들보(7px: 위 날개, 몸통, 아래 날개), 브래킷, 들보 사이에 늘어진 전선 */
function ceilingGirders(/** @type {any} */ L) {
  const under = (/** @type {number} */ c) => { let r = 0; while (r < NR && isSolid(c, r)) r++; return r; };   // 위에서부터 이어진 벽 칸 수
  let c = 1;
  while (c < NC - 1) {
    const r = under(c);
    if (r < 1 || r > 4 || DOORS.includes(at(c, r))) { c++; continue; }
    let e = c; while (e + 1 < NC - 1 && under(e + 1) === r && !DOORS.includes(at(e + 1, r))) e++;
    if (e - c >= 2) girder(L, c * C, (e + 1) * C, r * C, c * 31 + r);
    c = e + 1;
  }
}
function girder(/** @type {any} */ L, /** @type {number} */ x0, /** @type {number} */ x1, /** @type {number} */ y, /** @type {number} */ seed) {
  const gh = 7;
  const sh = shapeRect(x0, y, x1 - x0, gh);
  paintSurface(L, sh, formRound({ of: 'cylinderX', box: [x0, y, x1 - x0, gh] }), { ramp: PLATE, body: 3, pattern: patternOf('streaks', { along: 'u', amount: 0.2, seed }), wear: 0.35, occ: 0, seed }, { z: Z.PROP + 0.002 });
  L.brush({ z: Z.PROP - 0.002, occ: 0 });
  L.hline(x0, x1 - 1, y + 1, PLATE[5]); L.hline(x0, x1 - 1, y + 2, PLATE[2]);              // 위 날개 아래 그늘
  L.hline(x0, x1 - 1, y + 5, PLATE[6]); L.hline(x0, x1 - 1, y + 6, PLATE[2]);              // 아래 날개 (빛 받는 앞 모서리)
  const brackets = [x0 + 3];
  for (let x = x0 + 40 + Math.floor(hash2(seed, 1, 621) * 30); x < x1 - 20; x += 55 + Math.floor(hash2(x, seed, 622) * 60)) brackets.push(x);
  brackets.push(x1 - 6);
  for (const bx of brackets) {                                                               // 브래킷: 세로 보강판 + 리벳 둘
    L.rect(bx, y + 2, 3, 3, PLATE[4]); L.put(bx, y + 2, PLATE[7]); L.put(bx + 1, y + 3, PLATE[8]);
  }
  for (let i = 0; i + 1 < brackets.length; i++) {                                             // 전선: 브래킷 사이에 굵게 늘어진 것 (늘 같지 않게, 절반쯤만)
    const a = brackets[i] + 2, b = brackets[i + 1];
    if (b - a < 24 || hash2(i, seed, 623) < 0.45) continue;
    const sag = 4 + Math.floor(hash2(i, seed, 624) * 8);
    L.brush({ z: Z.PROP - 0.006, occ: 0 });
    for (let x = a; x <= b; x++) {
      const t = (x - a) / (b - a), yy = y + gh + Math.round(sag * 4 * t * (1 - t));
      L.put(x, yy, CABLE[3]); L.put(x, yy + 1, CABLE[1]);
    }
    if (hash2(i, seed, 625) < 0.5) {                                                         // 둘째 전선 (덜 늘어진)
      for (let x = a + 3; x <= b - 3; x++) { const t = (x - a - 3) / (b - a - 6), yy = y + gh + Math.round(sag * 0.55 * 4 * t * (1 - t)); L.put(x, yy, CABLE[2]); }
    }
  }
}

/** 위가 빈 벽 칸의 윗줄: 밟는 갓돌 4px (긴 판석, 앞 모서리는 밝다) + 밑 그늘 1px */
function walkTops(/** @type {any} */ L) {
  const isTop = (/** @type {number} */ c, /** @type {number} */ r) => r > 0 && isSolid(c, r) && !isSolid(c, r - 1) && !'LRUD'.includes(at(c, r - 1));
  const cap = shapeFn(0, 0, RW, RH, (x, y) => (isTop(Math.floor(x / C), Math.floor(y / C)) && y % C < 4 ? 1 : 0));
  paintSurface(L, cap, formPlane({ origin: [0, 0], pitch: 62 }),
    { ramp: SLATE, body: 7, pattern: patternOf('boards', { along: 'u', cell: 14, jitter: 0.5, seed: 5 + RS }), wear: 0.25, vary: 0.2, occ: 255, seed: 13 + RS }, { z: zS - 0.014 });
  L.brush({ z: zS - 0.014, occ: 255 });
  for (let r = 1; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (!isTop(c, r)) continue;
    const y = r * C;
    for (let x = c * C; x < c * C + C; x++) {
      L.put(x, y, SLATE[8]);                                                                  // 밟는 앞 모서리 한 줄 (늘 밝게)
      L.put(x, y + 4, SLATE[2]);
      if (hash2(x, y, 41 + RS) < 0.05) L.put(x, y, SLATE[9]);
    }
    for (let x = c * C + Math.floor(hash2(c, r, 42 + RS) * 14); x < c * C + C; x += 14 + Math.floor(hash2(x, r, 43 + RS) * 10)) { L.put(x, y + 1, SLATE[3]); L.put(x, y + 2, SLATE[3]); L.put(x, y + 3, SLATE[3]); }   // 판석 이음
    if (!isTop(c - 1, r)) { L.put(c * C, y, SLATE[6]); L.put(c * C, y + 1, SLATE[5]); }
    if (!isTop(c + 1, r)) { L.put(c * C + C - 1, y, SLATE[6]); L.put(c * C + C - 1, y + 1, SLATE[5]); }
  }
}

/** 가시 칸(^): 강철 홈 (안쪽은 어둡고 바닥에 배수 격자) */
function spikePits(/** @type {any} */ L) {
  for (let r = 0; r < NR; r++) for (let c = 0; c < NC; c++) {
    if (ROWS[r][c] !== '^') continue;
    const pit = shapeRect(c * C, r * C + 6, C, C - 6);
    paintSurface(L, pit, formBevel(pit, { width: 2, profile: 'chamfer' }), { ramp: PLATE, body: 2, pattern: patternOf('panels', { cell: [15, 8], seed: 44 + RS }), occ: 255, seed: 45 + RS + c }, { z: zS + 0.006 });
    L.brush({ z: zS + 0.004, occ: 255 });
    L.rect(c * C, r * C + C - 5, C, 5, PLATE[2]); L.hline(c * C, c * C + C - 1, r * C + C - 5, PLATE[4]);
    for (let x = c * C + 2; x < c * C + C - 1; x += 4) L.rect(x, r * C + C - 4, 2, 3, PLATE[0]);
  }
}

// ---------------------------------------------------------------- 방마다 다른 것
function roomFeatures() {
  const all = [crystalBreach, consoleBank, sealedHatch, cableDrop, emblem, collapse, watchWindow];
  const order = all.map((f, i) => [hash2(i, RS, 101), f]).sort((a, b) => /** @type {number} */ (a[0]) - /** @type {number} */ (b[0])).map((p) => p[1]);
  const pick = order.slice(0, 2 + (hash2(RS, 7, 102) < 0.55 ? 1 : 0));
  if (!pick.includes(crystalBreach) && hash2(RS, 8, 103) < 0.6) pick[pick.length - 1] = crystalBreach;   // 탑의 얼굴: 결정은 열에 여섯쯤
  if (!pick.includes(sealedHatch) && !pick.includes(watchWindow) && !pick.includes(emblem)) pick.push(hash2(RS, 9, 104) < 0.5 ? sealedHatch : watchWindow);   // 큰 면을 끊는 것 하나는 늘
  return pick;
}
function floorRuns(/** @type {number} */ floorTop) {
  const r = Math.floor(floorTop / C) - 1, out = [];
  let c = 1;
  while (c < NC - 1) {
    if (at(c, r) !== '.' || !isSolid(c, r + 1)) { c++; continue; }
    let e = c; while (e + 1 < NC - 1 && at(e + 1, r) === '.' && isSolid(e + 1, r + 1)) e++;
    out.push([c, e]); c = e + 1;
  }
  return out;
}
/** 결정 한 자루: 바닥(bx, by)에서 기울기 lean으로 길이 len, 폭 w. 왼쪽 면은 밝게, 오른쪽 면은 어둡게, 끝 몇 px만 강하게 빛난다 */
function shard(/** @type {any} */ L, /** @type {number} */ bx, /** @type {number} */ by, /** @type {number} */ len, /** @type {number} */ w, /** @type {number} */ lean,
  /** @type {number} */ dir, /** @type {number} */ seed, /** @type {number} */ glow = 1) {
  // dir: -1이면 위로 자란다(바닥에서), +1이면 아래로 (천장에서)
  const tipX = bx + lean * len, tipY = by + dir * len;
  const x0 = Math.floor(Math.min(bx - w, tipX) - 1), x1 = Math.ceil(Math.max(bx + w, tipX) + 1);
  const y0 = Math.floor(Math.min(by, tipY)), y1 = Math.ceil(Math.max(by, tipY));
  const halfAt = (/** @type {number} */ t) => (t < 0.72 ? w / 2 : (w / 2) * (1 - (t - 0.72) / 0.28));   // 몸통은 곧고 끝이 뾰족
  const side = (/** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ want) => {
    const t = (y - by) / (tipY - by);
    if (t < 0 || t > 1) return 0;
    const cx = bx + (tipX - bx) * t, hw = halfAt(t);
    if (Math.abs(x + 0.5 - cx) > hw) return 0;
    const left = x + 0.5 < cx - (t > 0.72 ? 0 : hw * 0.15);
    return (want === 0 ? left : !left) ? 1 : 0;
  };
  for (const [face, body, emisLo] of [[0, 4, 9], [1, 1, 3]]) {
    const sh = shapeFn(x0, y0, x1 - x0, y1 - y0 + 1, (x, y) => side(x, y, face));
    paintSurface(L, sh, formFlat({ origin: [x0, y0] }), { ramp: CRYS, body, occ: 0, emis: Math.round(emisLo * glow), seed: seed + face }, { z: Z.PROP - 0.01 });
  }
  L.brush({ z: Z.PROP - 0.016, occ: 0, emis: Math.round(95 * glow) });                        // 끝: 밝은 결 한 줄과 꼭지
  const n = Math.max(3, Math.round(len * 0.22));
  for (let k = 0; k < n; k++) {
    const t = 1 - k / len, cx = Math.round(bx + (tipX - bx) * t - 0.5), cy = Math.round(by + (tipY - by) * t);
    L.put(cx, cy, CRYS[k < 2 ? 7 : 6]);
  }
  L.brush({ z: Z.PROP - 0.016, occ: 0, emis: Math.round(22 * glow) });                          // 왼쪽 면의 모서리 결 (몸통 절반까지)
  for (let k = Math.round(len * 0.15); k < Math.round(len * 0.6); k++) {
    const t = k / len, cx = Math.round(bx + (tipX - bx) * t - halfAt(t) + 1), cy = Math.round(by + (tipY - by) * t);
    L.put(cx, cy, CRYS[5]);
  }
  L.brush({ emis: 0 });
}
/** 결정 틈: 벽과 바닥이 만나는 구석(또는 천장 구석)에서 뚫고 나온 큰 결정 무리. 둘레 석재에 금 + 청록 */
function crystalBreach(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const runs = floorRuns(floorTop).filter(([a, b]) => b - a >= 3);
  const fromCeil = hash2(RS, 9, 161) < 0.3;
  if (!runs.length && !fromCeil) return;
  if (fromCeil) {                                                                              // 천장에서 아래로
    const cs = [];
    for (let c = 3; c < NC - 4; c++) if (isSolid(c, 0) && !isSolid(c, 1) && !isSolid(c, 2) && !nearLamp(c * C, 60) && !nearDoor(c, 1, 2)) cs.push(c);
    if (!cs.length) return;
    const c = cs[Math.floor(hash2(RS, 1, 162) * cs.length)], bx = c * C + 15, by = C + 2;
    const n = 3 + Math.floor(hash2(RS, 2, 162) * 3);
    for (let i = 0; i < n; i++) {
      const off = (i - (n - 1) / 2) * (6 + Math.floor(hash2(i, RS, 163) * 3)), len = 16 + Math.floor(hash2(i, RS, 164) * 22) - Math.abs(off) * 0.5;
      shard(L, bx + off, by, len, 5 + Math.floor(hash2(i, RS, 165) * 4), (off / 30) + (hash2(i, RS, 166) - 0.5) * 0.25, 1, 170 + i, 0.8);
    }
    cracks(L, bx, C - 2, -1);
    EXTRA_LIGHTS.push({ name: 'breach', x: bx, y: by + 22, color: CRYS_C, intensity: 1.0, radius: 120, kind: 'point', soft: true, important: false });
    return;
  }
  const [a, b] = runs[Math.floor(hash2(RS, 1, 161) * runs.length)];
  const left = isSolid(a - 1, Math.floor(floorTop / C) - 1) ? true : isSolid(b + 1, Math.floor(floorTop / C) - 1) ? false : hash2(RS, 2, 161) < 0.5;
  const bx = left ? a * C + 10 : (b + 1) * C - 10;
  if (nearLamp(bx, 70)) return;
  const n = 5 + Math.floor(hash2(RS, 3, 161) * 3), sgn = left ? 1 : -1;
  for (let i = 0; i < n; i++) {
    const off = i * (5 + Math.floor(hash2(i, RS, 167) * 5)) * sgn;
    const len = Math.max(12, 56 - i * 7 + Math.floor(hash2(i, RS, 168) * 8));
    const lean = sgn * (0.1 + i * 0.12 + hash2(i, RS, 169) * 0.12);
    shard(L, bx + off, floorTop + 1, len, Math.max(5, 10 + Math.floor(hash2(i, RS, 171) * 6) - i), lean, -1, 180 + i);
  }
  for (let i = 0; i < 3; i++) {                                                                 // 앞쪽 작은 조각
    const sx = bx + sgn * (34 + Math.floor(hash2(i, RS, 172) * 30));
    shard(L, sx, floorTop + 1, 6 + Math.floor(hash2(i, RS, 173) * 6), 4, sgn * 0.3 * (hash2(i, RS, 174) - 0.3), -1, 190 + i, 0.6);
  }
  cracks(L, bx - sgn * 6, floorTop + 2, 1);
  EXTRA_LIGHTS.push({ name: 'breach', x: bx + sgn * 10, y: floorTop - 26, color: CRYS_C, intensity: 1.3, radius: 140, kind: 'point', soft: true, important: false });
}
/** 턱 밑 결정: 떠 있는 덩어리·턱의 아랫면에서 아래로 자란 작은 결정 무리 (방마다 0~2곳, 천장 들보 자리는 뺀다) */
function underBuds(/** @type {any} */ L) {
  const under = (/** @type {number} */ c) => { let r = 0; while (r < NR && isSolid(c, r)) r++; return r; };
  const spots = [];
  for (let r = 1; r < NR - 4; r++) for (let c = 2; c < NC - 2; c++) {
    if (!isSolid(c, r) || at(c, r + 1) !== '.' || at(c, r + 2) !== '.' || under(c) === r + 1 || nearDoor(c, r, 2) || nearLamp(c * C + 15, 50)) continue;
    spots.push([c, r]);
  }
  const n = spots.length ? 1 + Math.floor(hash2(RS * 3 + 1, 271, 9) * 2) : 0;
  const used = [];
  for (let k = 0; k < n; k++) {
    const [c, r] = spots[Math.floor(hash2(RS, k, 272) * spots.length)];
    if (used.some(([uc, ur]) => Math.abs(uc - c) < 4 && ur === r)) continue;
    used.push([c, r]);
    const bx = c * C + 6 + Math.floor(hash2(c, r, 273) * 18), by = (r + 1) * C - 1, m = 3 + Math.floor(hash2(c, r, 274) * 2);
    for (let i = 0; i < m; i++) {
      const off = (i - (m - 1) / 2) * 5 + Math.round((hash2(i, c, 275) - 0.5) * 3);
      shard(L, bx + off, by, 7 + Math.floor(hash2(i, r, 276) * 13) - Math.abs(off) * 0.6, 5 + Math.floor(hash2(i, c, 277) * 3), off / 26, 1, 280 + i + c, 0.6);
    }
    EXTRA_LIGHTS.push({ name: 'bud', x: bx, y: by + 12, color: CRYS_C, intensity: 0.5, radius: 70, kind: 'point', soft: true, important: false });
  }
}
/** 결정 둘레 석재의 금: 2px 굵기로 꺾이며 퍼지는 갈라짐 셋, 안쪽은 어둡고 몇 칸은 청록이 스민다 */
function cracks(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ dir) {
  for (let k = 0; k < 3; k++) {
    let cx = x + (k - 1) * 8, cy = y;
    const ang = (k - 1) * 0.7;
    for (let s = 0; s < 14 + k * 4; s++) {
      if (!isSolid(Math.floor(cx / C), Math.floor(cy / C))) break;
      L.brush({ z: zS - 0.02, occ: 255, emis: s < 5 ? 50 : 0 });
      L.put(Math.round(cx), Math.round(cy), s < 5 ? CRYS[3] : SLATE[1]);
      L.put(Math.round(cx) + 1, Math.round(cy), SLATE[0]);
      cx += Math.sin(ang) * 1.2 + (hash2(s, k, 175 + RS) - 0.5) * 1.4; cy += dir * 1.1;
    }
  }
  L.brush({ emis: 0 });
}
/** 감시 콘솔: 바닥에 선 캐비닛 + 그 위 벽에 단 모니터 둘~셋 (하나만 켜짐: 파형), 꺼진 화면엔 비친 빛 사선 */
function consoleBank(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const runs = floorRuns(floorTop).filter(([a, b]) => b - a >= 4);
  if (!runs.length) return;
  const [a, b] = runs[Math.floor(hash2(RS, 1, 181) * runs.length)];
  const cw = 52 + Math.floor(hash2(RS, 2, 181) * 20);
  const x0 = Math.round(a * C + 8 + hash2(RS, 3, 181) * Math.max(0, (b - a + 1) * C - cw - 16));
  if (nearLamp(x0 + cw / 2, 60)) return;
  const ch = 20, y0 = floorTop - ch;
  const cab = shapeRect(x0, y0, cw, ch);
  paintSurface(L, cab, formBevel(cab, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 4, pattern: patternOf('panels', { cell: [Math.round(cw / 3), 10], seed: 182 + RS }), wear: 0.3, occ: 255, seed: 183 + RS }, { z: Z.PROP + 0.004 });
  L.brush({ z: Z.PROP, occ: 255 });
  L.hline(x0 - 2, x0 + cw + 1, y0, PLATE[7]); L.hline(x0 - 2, x0 + cw + 1, y0 + 1, PLATE[5]); L.hline(x0 - 2, x0 + cw + 1, y0 + 2, PLATE[2]);   // 책상 판
  for (let i = 0; i < 4; i++) { const kx = x0 + 5 + Math.floor(hash2(i, RS, 184) * (cw - 10)); L.rect(kx, y0 + 5, 2, 2, i === 0 ? BRONZE[4] : PLATE[7]); }   // 손잡이·스위치
  L.brush({ z: Z.PROP - 0.002, occ: 255, emis: 100 }); L.rect(x0 + cw - 8, y0 + 6, 2, 2, SCREEN[2]); L.brush({ emis: 0 });
  const nm = 2 + (hash2(RS, 4, 181) < 0.5 ? 1 : 0), lit = Math.floor(hash2(RS, 5, 181) * nm);
  const mw = Math.floor((cw - 4) / nm) - 3;
  for (let m = 0; m < nm; m++) {
    const mx = x0 + 3 + m * (mw + 3), my = y0 - 18 - (m % 2) * 3, mh = 14;
    L.brush({ z: Z.PROP + 0.002, occ: 255 });
    L.rect(mx, my, mw, mh, PLATE[3]); L.hline(mx, mx + mw - 1, my, PLATE[6]); L.hline(mx, mx + mw - 1, my + mh - 1, PLATE[1]);
    L.rect(mx + Math.floor(mw / 2) - 1, my + mh, 3, y0 - my - mh, PLATE[2]);                 // 받침대
    if (m === lit) {
      L.brush({ z: Z.PROP - 0.004, occ: 255, emis: 95 });
      L.rect(mx + 2, my + 2, mw - 4, mh - 4, SCREEN[0]);
      let yy = my + 7;
      for (let x = mx + 3; x < mx + mw - 3; x++) { yy = Math.max(my + 3, Math.min(my + mh - 4, yy + Math.round((hash2(x, RS, 185) - 0.5) * 3))); L.put(x, yy, SCREEN[2]); }
      L.brush({ emis: 0 });
      EXTRA_LIGHTS.push({ name: 'screen', x: mx + mw / 2, y: my + mh / 2, color: CRYS_C, intensity: 0.35, radius: 70, kind: 'point', soft: true, important: false });
    } else {
      L.brush({ z: Z.PROP - 0.004, occ: 255 });
      L.rect(mx + 2, my + 2, mw - 4, mh - 4, GLASS[1]);
      for (let k = 0; k < 5; k++) L.put(mx + 4 + k, my + 2 + 5 - k, GLASS[3]);                 // 비친 빛 사선
      if (hash2(m, RS, 186) < 0.5) { L.put(mx + mw - 6, my + 5, GLASS[3]); L.put(mx + mw - 5, my + 6, GLASS[3]); L.put(mx + mw - 7, my + 7, GLASS[3]); }   // 깨진 금
    }
  }
}
/** 큰 석재 면의 자리: w x h 칸이 모두 벽이고 (천장 첫 줄·문 둘레·리브·가시 줄 제외) 그 덩어리 옆이나 위에 빈 칸이 있는 곳. 아래쪽(눈높이)을 먼저 */
function faceSpots(/** @type {number} */ w, /** @type {number} */ h) {
  const out = [];
  for (let r = 1; r + h <= NR; r++) for (let c = 1; c + w < NC; c++) {
    let ok = true;
    for (let dr = 0; dr < h && ok; dr++) for (let dc = 0; dc < w && ok; dc++) if (!isSolid(c + dc, r + dr)) ok = false;
    if (!ok || nearDoor(c, r, 2) || nearDoor(c + w - 1, r + h - 1, 2)) continue;
    if (BAYS.ribs.some((rx) => rx > c * C - 12 && rx < (c + w) * C + 4)) continue;
    if (ROWS[r - 1].slice(c, c + w).includes('^')) continue;
    let face = false;
    for (let dr = -1; dr <= h && !face; dr++) for (let dc = -1; dc <= w && !face; dc++) {
      if (dr >= 0 && dr < h && dc >= 0 && dc < w) continue;
      const ch = at(c + dc, r + dr); if (ch === '.' || ch === '=') face = true;
    }
    if (face) out.push([c, r]);
  }
  return out.sort((a, b) => b[1] - a[1] || a[0] - b[0]);
}
const USED = [];
/** 자리 하나 고르기 (다른 특징과 겹치지 않게) */
function pickSpot(/** @type {number[][]} */ spots, /** @type {number} */ salt, /** @type {number} */ w, /** @type {number} */ h) {
  const free = spots.filter(([c, r]) => !USED.some(([uc, ur, uw, uh]) => c < uc + uw + 1 && uc < c + w + 1 && r < ur + uh && ur < r + h));
  if (!free.length) return null;
  const s = free[Math.floor(hash2(RS, salt, 190) * free.length)];
  USED.push([s[0], s[1], w, h]);
  return s;
}
/** 봉인 해치: 큰 석재 면에 박힌 둥근 강철 문(볼트 둘레, 가운데 바퀴) / 긴 방폭판(대각 보강, 청동 명판) / 감시 창(쇠창살 너머 청록 빛) */
function sealedHatch(/** @type {any} */ L) {
  const kind = Math.floor(hash2(RS, 2, 191) * 3);
  if (kind === 2) { watchWindow(L); return; }
  const sp = pickSpot(faceSpots(kind === 0 ? 2 : 3, 2), 1, kind === 0 ? 2 : 3, 2);
  if (!sp) return;
  const [c, r] = sp;
  if (kind === 0) {
    const cx = c * C + C, cy = r * C + C + 3, rr = 18;
    const disc = shapeFn(cx - rr - 1, cy - rr - 1, 2 * rr + 3, 2 * rr + 3, (x, y) => (Math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= rr ? 1 : 0));
    paintSurface(L, disc, formBevel(disc, { width: 3, profile: 'round' }), { ramp: PLATE, body: 4, pattern: patternOf('streaks', { along: 'v', amount: 0.2, seed: 192 + RS }), wear: 0.35, occ: 255, seed: 193 + RS }, { z: zS - 0.018 });
    L.brush({ z: zS - 0.022, occ: 255 });
    for (let a = 0; a < 64; a++) { const t = a / 64 * Math.PI * 2; L.put(Math.round(cx + Math.cos(t) * (rr + 1)), Math.round(cy + Math.sin(t) * (rr + 1)), a > 8 && a < 40 ? SLATE[1] : SLATE[3]); }
    for (let a = 0; a < 12; a++) { const t = a / 12 * Math.PI * 2, bx = Math.round(cx + Math.cos(t) * (rr - 3)), by = Math.round(cy + Math.sin(t) * (rr - 3)); L.rect(bx, by, 2, 2, PLATE[8]); L.put(bx + 1, by + 1, PLATE[2]); }
    for (let a = 0; a < 48; a++) { const t = a / 48 * Math.PI * 2; L.put(Math.round(cx + Math.cos(t) * 8), Math.round(cy + Math.sin(t) * 8), a < 24 ? PLATE[2] : PLATE[7]); }
    L.hline(cx - 7, cx + 7, cy, PLATE[6]); L.vline(cx, cy - 7, cy + 7, PLATE[6]); L.rect(cx - 1, cy - 1, 3, 3, BRONZE[4]);
    L.rect(cx + rr - 2, cy - 4, 5, 8, PLATE[3]); L.vline(cx + rr - 2, cy - 4, cy + 3, PLATE[7]);                       // 경첩
  } else {
    const x0 = c * C + 4, w = 3 * C - 8, y0 = r * C + 9, h = 2 * C - 16;
    const pl = shapeRect(x0, y0, w, h);
    paintSurface(L, pl, formBevel(pl, { width: 2, profile: 'bevel' }), { ramp: PLATE, body: 4, pattern: patternOf('streaks', { along: 'u', amount: 0.25, seed: 194 + RS }), wear: 0.4, occ: 255, seed: 195 + RS }, { z: zS - 0.018 });
    L.brush({ z: zS - 0.022, occ: 255 });
    L.hline(x0, x0 + w - 1, y0, PLATE[7]); L.hline(x0, x0 + w - 1, y0 + h - 1, PLATE[1]); L.vline(x0 - 1, y0, y0 + h - 1, SLATE[1]); L.hline(x0 - 1, x0 + w, y0 + h, SLATE[1]);
    for (let i = 0; i <= w - 4; i++) { const yy = y0 + 2 + Math.round((h - 5) * i / (w - 4)); L.put(x0 + 2 + i, yy, PLATE[6]); L.put(x0 + 2 + i, yy + 1, PLATE[2]); }
    for (let x = x0 + 3; x < x0 + w - 2; x += 9) { L.put(x, y0 + 2, PLATE[8]); L.put(x, y0 + h - 3, PLATE[6]); }
    const mx = x0 + Math.floor(w / 2) - 8, my = y0 + Math.floor(h / 2) - 4;
    L.rect(mx, my, 16, 8, BRONZE[3]); L.hline(mx, mx + 15, my, BRONZE[5]); L.hline(mx, mx + 15, my + 7, BRONZE[1]);
    L.rect(mx + 3, my + 3, 10, 1, BRONZE[1]); L.rect(mx + 3, my + 5, 6, 1, BRONZE[1]);
  }
}
/** 감시 창: 석재 면에 낸 세로 창 (석재 창틀 + 쇠창살 셋, 안쪽은 어둡고 아래에서 청록 빛) */
function watchWindow(/** @type {any} */ L) {
  const sp = pickSpot(faceSpots(1, 2), 3, 1, 2);
  if (!sp) return;
  const [c, r] = sp;
  const x0 = c * C + 6, y0 = r * C + 8, w = C - 12, h = 2 * C - 18;
  L.brush({ z: zS - 0.018, occ: 255 });
  L.rect(x0 - 3, y0 - 4, w + 6, h + 8, SLATE[5]); L.hline(x0 - 3, x0 + w + 2, y0 - 4, SLATE[8]); L.rect(x0 - 4, y0 + h + 2, w + 8, 3, SLATE[7]); L.hline(x0 - 4, x0 + w + 3, y0 + h + 4, SLATE[2]);
  L.rect(x0, y0, w, h, OUTLINE[1]);
  for (let y = y0 + Math.floor(h * 0.45); y < y0 + h; y++) {                                       // 안쪽 아래에서 올라오는 청록 (계단으로)
    const k = Math.floor((y - y0 - h * 0.45) / (h * 0.55) * 3);
    L.brush({ z: zS - 0.02, occ: 255, emis: 30 + k * 30 });
    L.hline(x0, x0 + w - 1, y, CRYS[1 + k]);
  }
  L.brush({ z: zS - 0.024, occ: 255, emis: 0 });
  for (let k = 1; k <= 3; k++) { const bx = x0 + Math.round(k * w / 4) - 1; L.rect(bx, y0, 2, h, PLATE[5]); L.vline(bx, y0, y0 + h - 1, PLATE[7]); }
  L.rect(x0, y0 + Math.floor(h / 3), w, 2, PLATE[4]); L.hline(x0, x0 + w - 1, y0 + Math.floor(h / 3), PLATE[7]);
  L.vline(x0 - 1, y0, y0 + h - 1, SLATE[2]); L.hline(x0, x0 + w - 1, y0 - 1, SLATE[2]);
  EXTRA_LIGHTS.push({ name: 'window', x: x0 + w / 2, y: y0 + h - 6, color: CRYS_C, intensity: 0.45, radius: 70, kind: 'point', soft: true, important: false });
}
/** 늘어진 전선 다발: 천장 들보에서 옆벽 안쪽을 따라 바닥 도관 상자까지 굵은 전선 둘~셋 (조금씩 흔들리며), 죔쇠 */
function cableDrop(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const right = hash2(RS, 1, 201) < 0.6;
  const side = right ? 'R' : 'L', dc = doorCells(side);
  const col = right ? NC - 2 : 1;
  if (isSolid(col, 2)) return;
  const bot = dc.length ? Math.min(...dc.map((p) => p[1])) * C - 14 : floorTop - 10;
  const top = C + 7, n = 2 + (hash2(RS, 2, 201) < 0.5 ? 1 : 0);
  for (let i = 0; i < n; i++) {
    const bx = right ? RW - C - 6 - i * 5 - (side === 'R' ? 0 : 0) : C + 10 + i * 5;
    L.brush({ z: Z.PROP + 0.003 * i, occ: 0 });
    for (let y = top; y < bot; y++) {
      const off = Math.round(1.6 * Math.sin((y + i * 17) / (22 + i * 5) + RS) * Math.min(1, (y - top) / 30));
      L.put(bx + off, y, CABLE[3]); L.put(bx + off + 1, y, CABLE[2]); L.put(bx + off + 2, y, CABLE[0]);
    }
  }
  L.brush({ z: Z.PROP - 0.004, occ: 0 });
  const x0 = right ? RW - C - 6 - (n - 1) * 5 - 3 : C + 7;
  for (let y = top + 30 + Math.floor(hash2(RS, 3, 201) * 30); y < bot - 10; y += 48 + Math.floor(hash2(y, RS, 202) * 40)) { L.rect(x0, y, n * 5 + 3, 3, PLATE[4]); L.hline(x0, x0 + n * 5 + 2, y, PLATE[7]); }
  if (!dc.length) {                                                                              // 바닥 도관 상자
    const bw = n * 5 + 8, bxx = right ? RW - C - bw - 1 : C + 4;
    const box = shapeRect(bxx, floorTop - 12, bw, 12);
    paintSurface(L, box, formBevel(box, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 4, occ: 0, seed: 203 + RS }, { z: Z.PROP - 0.006 });
    L.brush({ z: Z.PROP - 0.008, occ: 0 }); L.hline(bxx, bxx + bw - 1, floorTop - 12, PLATE[7]);
  }
}
/** 감시자 문장: 천장(또는 옆벽) 석재에 박은 청동 눈 판 (눈동자는 옅게 빛난다) */
function emblem(/** @type {any} */ L) {
  const sp = pickSpot(faceSpots(2, 1).filter(([c, r]) => (isSolid(c, r - 1) && isSolid(c + 1, r - 1)) || (!isSolid(c, r + 1) && !isSolid(c + 1, r + 1))), 4, 2, 1);
  if (!sp) return;
  const [c, r] = sp;
  const cx = c * C + C, cy = r * C + 15 + (isSolid(c, r - 1) ? 0 : 2), rw = 15, rh = 8;
  const plate = shapeFn(cx - rw - 3, cy - rh - 3, 2 * rw + 7, 2 * rh + 7, (x, y) => (Math.abs(x + 0.5 - cx) / (rw + 3) + Math.abs(y + 0.5 - cy) / (rh + 3) <= 1 ? 1 : 0));
  paintSurface(L, plate, formBevel(plate, { width: 2, profile: 'round' }), { ramp: BRONZE, body: 3, wear: 0.45, occ: 255, seed: 212 + RS }, { z: zS - 0.02 });
  L.brush({ z: zS - 0.024, occ: 255 });
  for (let x = -rw + 3; x <= rw - 3; x++) {                                                       // 눈꺼풀 선 (위는 밝게, 아래는 어둡게)
    const e = Math.round(rh * 0.7 * Math.sqrt(Math.max(0, 1 - (x / (rw - 2)) ** 2)));
    L.put(cx + x, cy - e, BRONZE[5]); L.put(cx + x, cy + e, BRONZE[1]);
  }
  L.rect(cx - 3, cy - 3, 7, 7, BRONZE[1]); L.rect(cx - 2, cy - 4, 5, 9, BRONZE[1]);
  L.brush({ z: zS - 0.028, occ: 255, emis: 80 }); L.rect(cx - 1, cy - 1, 3, 3, SCREEN[1]); L.put(cx - 1, cy - 1, SCREEN[2]); L.brush({ emis: 0 });
}
/** 무너진 자리: 바닥 구석에 깨진 큰 석재 덩이 둘셋 + 휜 철근 + 작은 결정 조각 */
function collapse(/** @type {any} */ L, /** @type {number} */ floorTop) {
  const runs = floorRuns(floorTop).filter(([a, b]) => b - a >= 4);
  if (!runs.length) return;
  const [a, b] = runs[Math.floor(hash2(RS, 1, 221) * runs.length)];
  const left = hash2(RS, 2, 221) < 0.5;
  const x0 = left ? a * C + 2 : (b + 1) * C - 2;
  if (nearLamp(x0, 60)) return;
  const sg = left ? 1 : -1;
  const chunks = [[0, 24, 15], [20, 18, 10], [36, 12, 7]];
  chunks.forEach(([dx, w, h], i) => {
    const cx0 = left ? x0 + dx : x0 - dx - w;
    const tilt = (hash2(i, RS, 222) - 0.5) * 0.4;
    const sh = shapeFn(cx0, floorTop - h - 4, w, h + 4, (x, y) => {
      const u = (x - cx0) / w, top = floorTop - h + Math.round(tilt * (u - 0.5) * w) + (u < 0.15 || u > 0.85 ? 2 : 0);
      return y >= top && y < floorTop ? 1 : 0;
    });
    paintSurface(L, sh, formRelief({ shape: sh, round: 2, bumps: [[0.25, 1]], seed: 224 + i + RS }), { ramp: SLATE, body: 5 - (i & 1), pattern: patternOf('grain', { seed: 225 + i + RS }), wear: 0.5, occ: 255, seed: 226 + i + RS }, { z: Z.PROP + 0.006 });
    L.brush({ z: Z.PROP + 0.002, occ: 255 });
    L.hline(cx0 + 1, cx0 + w - 2, floorTop - h + Math.round(tilt * -0.5 * w) + 1, SLATE[7]);
  });
  L.brush({ z: Z.PROP - 0.002, occ: 0 });                                                         // 휜 철근 둘
  for (let k = 0; k < 2; k++) {
    let x = x0 + sg * (8 + k * 14), y = floorTop - 10 - k * 3;
    for (let s = 0; s < 18; s++) { L.put(Math.round(x), Math.round(y), PLATE[k ? 3 : 5]); x += sg * 0.6; y -= s < 9 ? 1 : 0.3; }
  }
  for (let i = 0; i < 3; i++) shard(L, x0 + sg * (46 + i * 9), floorTop + 1, 5 + Math.floor(hash2(i, RS, 227) * 7), 4, sg * (hash2(i, RS, 228) - 0.4) * 0.5, -1, 240 + i, 0.5);
  L.brush({ z: Z.PROP, occ: 255 });
  for (let i = 0; i < 4; i++) { const sx = x0 + sg * (58 + Math.floor(hash2(i, RS, 229) * 24)), sw = 2 + Math.floor(hash2(i, RS, 230) * 3); L.rect(sx, floorTop - 2, sw, 2, SLATE[4]); L.hline(sx, sx + sw - 2, floorTop - 3, SLATE[6]); }
}

/** 떠 있는 덩어리: 석재 받침 + 양 옆 강철 앵글, 넓은 것은 윗면 갓돌 + 아래 강철 입술, 높은 것은 감시 슬릿 또는 옆구리 결정. 위로 쇠막대(턴버클) */
function hangingBlock(/** @type {any} */ L, /** @type {any} */ k) {
  const x = k.c0 * C, y = k.r0 * C, w = (k.c1 - k.c0 + 1) * C, h = (k.r1 - k.r0 + 1) * C;
  const kset = new Set(k.cells.map(([a, b]) => b * NC + a));
  const tall = h > w, seed = 40 + k.c0 * 3 + k.r0;
  const size = BAY_SIZES[Math.floor(hash2(k.c0, k.r0, 612 + RS) * 2)];
  ashlar(L, (px, py) => kset.has(Math.floor(py / C) * NC + Math.floor(px / C)), seed, zS, { box: [x, y, w, h], ...size, hMin: Math.min(size.hMin, 14), wMin: Math.min(size.wMin, 22), wMax: Math.min(size.wMax, Math.max(30, w - 8)) });
  const rect = k.cells.length === (k.c1 - k.c0 + 1) * (k.r1 - k.r0 + 1);
  if (rect) {                                                                                      // 앵글: 양 옆 세로 3px (위·아래 끝에 볼트)
    for (const ax of [x, x + w - 3]) {
      const sh = shapeRect(ax, y, 3, h);
      paintSurface(L, sh, formBevel(sh, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 4, wear: 0.4, occ: 255, seed: ax }, { z: zS - 0.008 });
      L.brush({ z: zS - 0.012, occ: 255 });
      L.vline(ax + (ax === x ? 0 : 2), y, y + h - 1, ax === x ? PLATE[6] : PLATE[1]);
      for (let ry = y + 5; ry < y + h - 3; ry += tall ? 13 : 10) L.put(ax + 1, ry, PLATE[8]);
    }
    if (!tall) {                                                                                   // 아래 강철 입술 (밑 그늘)
      const lip = shapeRect(x, y + h - 5, w, 5);
      paintSurface(L, lip, formBevel(lip, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 3, wear: 0.35, occ: 255, seed: seed + 9 }, { z: zS - 0.01 });
      L.brush({ z: zS - 0.012, occ: 255 }); L.hline(x, x + w - 1, y + h - 5, PLATE[6]);
      for (let rx = x + 6; rx < x + w - 4; rx += 12 + Math.floor(hash2(rx, seed, 613) * 6)) L.put(rx, y + h - 3, PLATE[7]);
    } else if (hash2(k.c0, k.r0, 614 + RS) < 0.55) {                                                 // 감시 슬릿: 안으로 판 세로 틈과 청록 눈 둘
      const sx = x + Math.floor(w / 2) - 2, sy = y + Math.round(h * 0.28), sh = Math.round(h * 0.34);
      L.brush({ z: zS - 0.014, occ: 255 });
      L.rect(sx - 1, sy - 1, 6, sh + 2, SLATE[2]); L.rect(sx, sy, 4, sh, OUTLINE[1]); L.hline(sx - 1, sx + 4, sy + sh, SLATE[7]);
      L.brush({ z: zS - 0.016, occ: 255, emis: 100 });
      L.rect(sx + 1, sy + 4, 2, 2, SCREEN[2]); L.rect(sx + 1, sy + 10, 2, 2, SCREEN[1]);
      L.brush({ emis: 0 });
      EXTRA_LIGHTS.push({ name: 'slit', x: sx + 2, y: sy + 8, color: CRYS_C, intensity: 0.4, radius: 60, kind: 'point', soft: true, important: false });
    } else {                                                                                       // 옆구리를 뚫고 나온 결정
      const sgn = k.c0 < NC / 2 ? 1 : -1, bx = sgn > 0 ? x + w - 4 : x + 3, by = y + Math.round(h * 0.6);
      for (let i = 0; i < 3; i++) shard(L, bx, by - i * 7, 10 + Math.floor(hash2(i, k.c0, 615) * 8) - i * 2, 6 - i, sgn * (1.3 + i * 0.4), -1, 250 + i + k.c0, 0.7);
      EXTRA_LIGHTS.push({ name: 'side', x: bx + sgn * 10, y: by - 10, color: CRYS_C, intensity: 0.7, radius: 90, kind: 'point', soft: true, important: false });
    }
  }
  if (!tall && rect) {
    const cap = shapeRect(x, y, w, 4);
    paintSurface(L, cap, formPlane({ origin: [x, y], pitch: 64 }), { ramp: SLATE, body: 7, pattern: patternOf('boards', { along: 'u', cell: 13, jitter: 0.5, seed: k.c0 }), wear: 0.25, occ: 255, seed: k.c0 + 5 }, { z: zS - 0.014 });
    L.brush({ z: zS - 0.014, occ: 255 }); L.hline(x, x + w - 1, y, SLATE[8]); L.hline(x, x + w - 1, y + 4, SLATE[2]);
  }
  for (const hx of [x + 6 + Math.floor(hash2(k.c0, 1, 616) * 4), x + w - 9 - Math.floor(hash2(k.c0, 2, 616) * 4)]) {   // 매단 쇠막대 (턴버클 하나)
    const col = Math.floor(hx / C), top = (Math.max(solidAbove(col, k.r0), 0) + 1) * C;
    if (!(top < y - 4 && y - top <= 6 * C)) continue;
    L.brush({ z: Z.PROP + 0.004, occ: 0 });
    L.vline(hx, top, y - 1, PLATE[5]); L.vline(hx + 1, top, y - 1, PLATE[2]);
    L.rect(hx - 2, top, 6, 2, PLATE[4]);
    const tb = top + Math.round((y - top) * (0.35 + 0.3 * hash2(hx, k.r0, 617)));
    L.rect(hx - 1, tb, 4, 7, PLATE[3]); L.vline(hx - 1, tb, tb + 6, PLATE[6]); L.put(hx, tb + 3, PLATE[0]); L.put(hx + 1, tb + 3, PLATE[0]);
  }
}

/** 통로를 매단 쇠막대 (천장이 다섯 칸 안일 때만) */
function hangers(/** @type {any} */ L, /** @type {any} */ p) {
  const x = p.c0 * C, w = (p.c1 - p.c0 + 1) * C, y = p.r * C;
  const n = Math.max(2, Math.round(w / 110));
  for (let i = 0; i < n; i++) {
    const hx = Math.round(x + 12 + (w - 26) * (n === 1 ? 0.5 : i / (n - 1)) + (i > 0 && i < n - 1 ? (hash2(i, p.c0, 631) - 0.5) * 20 : 0));
    const top = (Math.max(solidAbove(Math.floor(hx / C), p.r), 0) + 1) * C;
    if (y - top > 5 * C) continue;
    L.brush({ z: Z.PROP + 0.004, occ: 0 });
    L.vline(hx, top, y - 3, PLATE[5]); L.vline(hx + 1, top, y - 3, PLATE[2]);
    L.rect(hx - 2, top, 6, 2, PLATE[4]);
    L.rect(hx - 2, y - 4, 6, 3, PLATE[4]); L.put(hx - 2, y - 4, PLATE[7]);
  }
}

function plankRun(/** @type {any} */ L, /** @type {any} */ p) {
  const x = p.c0 * C, w = (p.c1 - p.c0 + 1) * C, y = p.r * C;
  const foot = scaffoldFoot(p);
  if (foot > 0 && w <= 6 * C) shelf(L, x, y, w, foot * C, p);
  else catwalk(L, x, y, w, p);
}

/** 강철 격자 통로: 밝은 판 윗면 3px(가로 이음 판, 앞 모서리 한 줄 가장 밝게) + 앞면 5px(2x1 구멍 두 줄) + 아래 버팀대(간격이 고르지 않다) + 끝 표시등 */
function catwalk(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ w, /** @type {any} */ p) {
  const seed = p.c0 * 13 + p.r;
  const deck = shapeRect(x, y, w, 4);
  paintSurface(L, deck, formPlane({ origin: [x, y], pitch: 66 }),
    { ramp: PLATE, body: 8, pattern: patternOf('boards', { along: 'v', cell: 16 + Math.floor(hash2(seed, RS, 3) * 10), jitter: 0.4, seed: seed + RS }), wear: 0.25, occ: 255, seed: seed + RS + 1 }, { z: zS - 0.008 });
  L.brush({ z: zS - 0.01, occ: 255 });
  for (let xx = x; xx < x + w; xx++) { L.put(xx, y, PLATE[hash2(xx, seed, 7) < 0.12 ? 8 : 9]); L.put(xx, y + 3, PLATE[5]); }
  const face = shapeRect(x, y + 4, w, 7);
  paintSurface(L, face, formBevel(face, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 5, wear: 0.35, occ: 255, seed: seed + 3 }, { z: zS - 0.004 });
  L.brush({ z: zS - 0.008, occ: 255 });
  L.hline(x, x + w - 1, y + 4, PLATE[2]); L.hline(x, x + w - 1, y + 5, PLATE[7]);
  for (let xx = x + 3; xx < x + w - 3; xx += 5) { L.rect(xx, y + 7, 3, 2, PLATE[0]); L.hline(xx, xx + 2, y + 6, PLATE[3]); }   // 구멍 줄 (그늘 진 위턱)
  L.hline(x, x + w - 1, y + 10, PLATE[1]);
  L.put(x, y + 4, PLATE[1]); L.put(x + w - 1, y + 4, PLATE[1]);
  const posts = [x + 4];
  for (let px = x + 30 + Math.floor(hash2(seed, 1, 8) * 18); px < x + w - 22; px += 34 + Math.floor(hash2(px, seed, 9) * 36)) posts.push(px);
  posts.push(x + w - 14);
  for (const px of posts) {                                                                         // 삼각 보강판: 판 밑에 꽂힌 강철 삼각 (빛 받는 빗변)
    const g = shapeFn(px, y + 11, 11, 9, (gx, gy) => (gx - px <= 10 - (gy - y - 11) * 1.2 ? 1 : 0));
    paintSurface(L, g, formFlat({ origin: [px, y + 11] }), { ramp: PLATE, body: 4, occ: 0, seed: px }, { z: Z.PROP });
    L.brush({ z: Z.PROP - 0.004, occ: 0 });
    for (let k = 0; k < 9; k++) L.put(px + Math.max(0, Math.floor(10 - k * 1.2)), y + 11 + k, PLATE[8]);
    L.vline(px, y + 11, y + 19, PLATE[2]); L.put(px + 2, y + 13, PLATE[7]);
  }
  L.brush({ z: zS - 0.012, occ: 255, emis: 90 });                                                    // 양 끝 표시등 (청록 2px)
  L.rect(x + 2, y + 7, 2, 2, SCREEN[2]); L.rect(x + w - 4, y + 7, 2, 2, SCREEN[2]);
  L.brush({ emis: 0 });
  const px0 = x + Math.round(w * (0.18 + 0.5 * hash2(seed, 1, 5))), patchW = 18 + Math.round(hash2(seed, 2, 5) * 14);   // 바꿔 끼운 판 하나 (색이 다르다)
  L.brush({ z: zS - 0.016, occ: 255 });
  L.rect(px0, y + 1, patchW, 2, PLATE[6]); L.put(px0 + 1, y + 1, PLATE[9]); L.put(px0 + patchW - 2, y + 1, PLATE[9]);
}

/** 강철 선반 (짧은 발판 아래 돌판): 판 3px + 앞면 4px + 네모 기둥 둘 + 대각 버팀 */
function shelf(/** @type {any} */ L, /** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ w, /** @type {number} */ footY, /** @type {any} */ p) {
  const seed = p.c0 * 17 + p.r;
  const top = shapeRect(x, y, w, 3);
  paintSurface(L, top, formPlane({ origin: [x, y], pitch: 66 }), { ramp: PLATE, body: 8, pattern: patternOf('boards', { along: 'v', cell: 12, seed }), wear: 0.25, occ: 255, seed: seed + 1 }, { z: zS - 0.008 });
  L.brush({ z: zS - 0.01, occ: 255 });
  for (let xx = x; xx < x + w; xx++) L.put(xx, y, PLATE[9]);
  const face = shapeRect(x, y + 3, w, 5);
  paintSurface(L, face, formBevel(face, { width: 1, profile: 'bevel' }), { ramp: PLATE, body: 4, wear: 0.35, occ: 255, seed: seed + 3 }, { z: zS - 0.004 });
  L.brush({ z: zS - 0.008, occ: 255 });
  L.hline(x, x + w - 1, y + 7, PLATE[1]);
  for (let rx = x + 4; rx < x + w - 2; rx += 9) L.put(rx, y + 5, PLATE[7]);
  const posts = [x + 8, x + w - 13];
  for (const px of posts) {
    const post = shapeRect(px, y + 8, 5, footY - y - 8);
    paintSurface(L, post, formRound({ of: 'cylinder', box: [px, y + 8, 5, footY - y - 8] }), { ramp: PLATE, body: 3, wear: 0.3, occ: 0, seed: px + 1 }, { z: Z.PROP });
    L.brush({ z: Z.PROP - 0.004, occ: 0 }); L.rect(px - 1, footY - 3, 7, 3, PLATE[4]); L.hline(px - 1, px + 5, footY - 3, PLATE[6]);
  }
  L.brush({ z: Z.PROP + 0.004, occ: 0 });
  const bx0 = posts[0] + 5, bx1 = posts[1], by0 = y + 10, by1 = footY - 6;
  for (let i = 0; i <= bx1 - bx0; i++) { const yy = Math.round(by0 + (by1 - by0) * i / (bx1 - bx0)); L.put(bx0 + i, yy, PLATE[3]); L.put(bx0 + i, yy + 1, PLATE[1]); }
}

/** 등 자리: 게임 소품 종류마다. crystal = 바닥에 선 결정 기둥(받침 + 큰 결정), searchlight = 천장 탐조등, broken_crystals = 게임이 그리므로 빛만 */
function lampAt(/** @type {any} */ L, /** @type {any} */ lm) {
  const kind = lm.name.split('_').slice(1).join('_');
  const x = lm.x;
  if (kind === 'crystal') {
    const by = lm.bottom, bw = 28;
    const base = shapeRect(x - bw / 2, by - 9, bw, 9);
    paintSurface(L, base, formBevel(base, { width: 2, profile: 'round' }), { ramp: SLATE, body: 5, pattern: patternOf('grain', { seed: x }), wear: 0.4, occ: 255, seed: x + 1 }, { z: Z.PROP + 0.004 });
    L.brush({ z: Z.PROP, occ: 255 });
    L.hline(x - bw / 2, x + bw / 2 - 1, by - 9, SLATE[8]); L.rect(x - bw / 2, by - 5, bw, 2, PLATE[4]); L.hline(x - bw / 2, x + bw / 2 - 1, by - 5, PLATE[7]);
    shard(L, x + 1, by - 9, Math.min(50, by - 9 - lm.top - 2), 15, (hash2(x, RS, 641) - 0.5) * 0.1, -1, 640 + x, 1.0);
    shard(L, x - 7, by - 9, 18, 7, -0.35, -1, 650 + x, 0.7);
    shard(L, x + 8, by - 9, 12, 6, 0.4, -1, 660 + x, 0.6);
    L.brush({ z: Z.PROP - 0.02, occ: 255 });                                                          // 물림쇠 (결정 앞)
    for (const cx of [x - 10, x + 8]) { L.rect(cx, by - 17, 3, 9, PLATE[4]); L.put(cx, by - 17, PLATE[8]); L.vline(cx + 2, by - 16, by - 9, PLATE[2]); }
    return;
  }
  if (kind === 'searchlight') {
    const top = lm.top;
    L.brush({ z: Z.PROP, occ: 0 });
    L.rect(x - 3, top, 7, 3, PLATE[4]); L.hline(x - 3, x + 3, top, PLATE[7]);                       // 천장 붙임판
    L.rect(x - 1, top + 3, 3, 5, PLATE[3]); L.put(x - 1, top + 3, PLATE[6]);                          // 목
    const hw = 13, hy = top + 8;
    const body = shapeFn(x - hw, hy, 2 * hw + 1, 11, (px, py) => (Math.abs(px - x) <= hw - Math.max(0, 3 - (py - hy)) ? 1 : 0));
    paintSurface(L, body, formRound({ of: 'cylinderX', box: [x - hw, hy, 2 * hw + 1, 11] }), { ramp: PLATE, body: 4, wear: 0.3, occ: 0, seed: x + 3 }, { z: Z.PROP - 0.002 });
    L.brush({ z: Z.PROP - 0.006, occ: 0 });
    L.hline(x - hw + 3, x + hw - 3, hy, PLATE[7]); for (let k = -hw + 4; k <= hw - 4; k += 4) L.put(x + k, hy + 4, PLATE[1]);   // 방열 홈
    L.brush({ z: Z.PROP - 0.01, occ: 0, emis: 125 });
    L.rect(x - hw + 3, hy + 10, 2 * hw - 5, 2, LENS[2]); L.rect(x - hw + 6, hy + 10, 2 * hw - 11, 1, LENS[3]);
    L.brush({ emis: 0 });
    return;
  }
  // broken_crystals 등: 그림은 게임이 그린다
}

// ---------------------------------------------------------------- 뒤 판 (비교용 _pc 배경, 기본 'old_veil'에서는 쓰지 않는다): 청록 안개 속 탑들
function paintSky(/** @type {any} */ S, /** @type {number} */ w) {
  S.brush({ z: 1, occ: 0 });
  for (let y = 0; y < H; y++) for (let x = 0; x < w; x++) {
    const t = y / H + (valueNoise(x / 260, y / 40, 3) - 0.5) * 0.035, glow = 1 - Math.min(1, Math.abs(t - 0.5) / 0.5);
    S.put(x, y, SKY[Math.min(SKY.length - 1, Math.max(0, Math.floor(glow * glow * 6.9)))]);
  }
  S.brush({ emis: 0 });
}
function paintFar(/** @type {any} */ F, /** @type {number} */ w, /** @type {number} */ zf) {
  const tops = [];
  let x = 0;
  while (x < w) { const bw = 30 + Math.round(hash2(x, 3, 1) * 60), bh = 120 + Math.round(hash2(x, 3, 2) * 260); tops.push([x, bw, H - bh]); x += bw + Math.round(hash2(x, 3, 4) * 40); }
  const sil = shapeFn(0, 0, w, H, (px, py) => (tops.some(([x0, bw, top]) => px >= x0 && px < x0 + bw && py >= top) || py > 430 ? 1 : 0));
  paintSurface(F, sil, formRidged(formBevel(sil, { width: 2, profile: 'bevel' }), { along: 'v', period: 30, profile: 'saw', jitter: 0.8, seed: 5 }), { ramp: FAR, body: 2, wear: 0.1, occ: 0, detail: L_FAR.detail, seed: 6 }, { z: zf });
  F.brush({ z: zf - 0.01, occ: 0, emis: 90 });
  for (const [x0, bw, top] of tops) if (hash2(x0, 3, 8) < 0.5) for (let k = 0; k < 3; k++) F.rect(x0 + 6 + k * 6, top + 20 + Math.round(hash2(x0, 3, 9) * 80), 3, 4, WIN[1]);
  F.brush({ emis: 0 });
}
function paintMid(/** @type {any} */ M, /** @type {number} */ w, /** @type {number} */ zm) {
  const bay = 240, n = Math.round(w / bay);
  const wall = shapeFn(0, 0, w, H, (x, y) => (y > 150 + 40 * Math.sin(x / bay * Math.PI * 2) && (y > 420 || (x % bay) < 50) ? 1 : 0));
  paintSurface(M, wall, formRidged(formBevel(wall, { width: 4, profile: 'round' }), { along: 'u', period: 12, profile: 'round', jitter: 0.3, seed: 57 }),
    { ramp: MID, body: 3, pattern: patternSum(patternOf('courses', { cell: 12, jitter: 0.3, seed: 52 }), patternOf('streaks', { along: 'v', amount: 0.25, seed: 53 })), wear: 0.25, occ: 0, detail: L_MID.detail, seed: 54 }, { z: zm });
  for (let i = 0; i < n; i++) {
    const band = shapeRect(i * bay + 50, 300 + Math.round(hash2(i, 1, 51) * 40), bay - 50, 8);
    paintSurface(M, band, formBevel(band, { width: 2, profile: 'bevel' }), { ramp: MID, body: 4, occ: 0, detail: L_MID.detail, seed: 60 + i }, { z: zm - 0.01 });
  }
  void shapeEdge; void shapeOp;
}

// ---------------------------------------------------------------- 굽기
const stages = [];
const ROOMISH = ['all', 'room', 'plug', 'plankmask'];
if (PART === 'all' || PART === 'far') stages.push({ name: 'sky', paint(/** @type {any} */ ctx) { paintSky(ctx.layers.sky, W); paintFar(ctx.layers.bg2, W, L_FAR.z); } });
if (PART === 'all' || PART === 'mid') stages.push({ name: 'mid', paint(/** @type {any} */ ctx) { paintMid(ctx.layers.bg1, W, L_MID.z); } });
if (ROOMISH.includes(PART)) stages.push({ name: 'room', paint(/** @type {any} */ ctx) { paintRoom(ctx.layers.surface, PART === 'plankmask'); } });

// 팔레트: 재질 램프 + 결정·탐조등·문빛 아래에서 생기는 색
const near = [0.40, 0.45, 0.47];                 // 채움빛 (cell과 같은 높이, 청록 쪽으로)
const slice = (/** @type {number[]} */ r, /** @type {number} */ b, n = 2) => r.slice(Math.max(0, b - n), b + n + 1);
const crysMax = CRYS_C.map((c) => c * 1.5 * 3), searchMax = SEARCH_C.map((c) => c * 1.7 * 3), doorMax = DOOR_C.map((c) => c * 0.7 * 3);
const o = { steps: 6, from: 0, to: 1, litClamp: 0.75, fill: near };
const PAL = {
  ramps: [OUTLINE, SLATE, PLATE, BRONZE, CRYS, GLASS, SCREEN, CABLE, LENS, SKY, FAR, MID, WIN,
    ...mixRamps([slice(SLATE, 5), slice(PLATE, 4)], [crysMax], o),
    ...mixRamps([slice(SLATE, 5), slice(PLATE, 5)], [searchMax], { ...o, steps: 5 }),
    ...mixRamps([slice(SLATE, 5), slice(PLATE, 4)], [doorMax], { ...o, steps: 4 }),
  ],
};
const budget = paletteBudget(PAL);
registerPalette('room', buildPalette(PAL));

const ENV = withUrlEnv(stack.apply(mergeEnv({
  palette: 'room',
  sky: { top: hexToLinear(0x04121a), bottom: hexToLinear(0x173a40) },
  ambient: { near, far: [0.2, 0.26, 0.28] },
  sun: { color: KEY_C, intensity: 0.6 },
  gi: { sky: [0.02, 0.04, 0.05], emissiveGain: 2.6 },
  dark: 0.3, darkFar: 0.2, darkAmbient: 0.6,
  lights: { wobble: 0.3, soak: 40, shadow: 6, penumbra: 0.25, normal: 0.5, dither: 0.02 },
  bloom: { threshold: 0.85, intensity: 1.0, radius: 8, halo: 0 },
  toe: [0.006, 0.0068, 0.0072, 5], actorLight: [0.1, 0.1, 0.12],
  litClamp: 0.75, emissiveGain: 0.5,
}, keyLight({ azimuth: 110, elevation: 50 }))));

const LIGHTS = [];
for (const [i, l] of ROOM.lamps.entries()) {
  const kind = l.name.split('_').slice(1).join('_');
  if (kind === 'searchlight') LIGHTS.push({ name: `search${i}`, x: l.x, y: l.top + 22, color: SEARCH_C, intensity: 1.3, radius: 170, kind: 'point', important: true });
  else if (kind === 'crystal') LIGHTS.push({ name: `crys${i}`, x: l.x, y: l.bottom - 34, color: CRYS_C, intensity: 1.2, radius: 150, kind: 'point', important: true });
  else LIGHTS.push({ name: `shard${i}`, x: l.x, y: l.bottom - 10, color: CRYS_C, intensity: 0.8, radius: 100, kind: 'point', soft: true, important: false });
}
for (const d of ['L', 'R']) {
  const cells = doorCells(d);
  if (!cells.length || PLUG) continue;
  const r0 = Math.min(...cells.map((p) => p[1])), r1 = Math.max(...cells.map((p) => p[1]));
  LIGHTS.push({ name: `door${d}`, x: d === 'L' ? C + 4 : RW - C - 4, y: (r0 + r1 + 1) * C / 2, color: DOOR_C, intensity: 0.7, radius: 140, kind: 'point', soft: true, aspect: 1.8, important: false });
}

/** @param {any} app */
const scene = (app) => ({
  camera: { x: 0, y: 0 },
  enter() {
    const baked = bakeScene({ layers: stack.layers, stages, view: [W, H], size: [W, H], seed: 7 });
    app.renderer.setEnvironment(ENV);
    if (ENV.palette) app.renderer.preloadPalette('room');
    app.setLayers(baked);
  },
  /** @param {any} r */
  render(r) { if (ROOMISH.includes(PART)) for (const l of LIGHTS.concat(EXTRA_LIGHTS)) r.addLight(l); },
  inspect: () => ({ part: PART, palette: budget.count, lamps: LIGHTS.length + EXTRA_LIGHTS.length }),
  boxes: () => [],
});

const app = await createApp({ canvas: /** @type {HTMLCanvasElement} */ (document.getElementById('view')), width: W, height: H,
  seed: 7, rendererOptions: { depth: stack.depth }, scenes: { main: scene }, initial: 'main' });
const px = /** @type {any} */ (globalThis).__px;
if (px) px.lights = () => LIGHTS.concat(EXTRA_LIGHTS);
app.start();
