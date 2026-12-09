// @ts-check
// 《헤이즈》 UX1 HUD·증강 카드 부품: mist 부품의 모양(알파)과 색 역할을 그대로 받아 pixelcore의 형태(form)·재질(material)·
// 무늬(pattern)로 다시 칠한다 (계획은 DECISIONS.md). 부품 명세 parts.json은 tools/bake_ui.py setup이 쓴다:
//   { size: [W, H], parts: [{ name, x, y, w, h, mask: ['..01..', ...], roles: [{ color: 0xRRGGBB, form, shade, pattern, emis, ramp? }] }] }
// mask 글자 = 역할 번호(0~9, a~z), '.' = 빈 칸. 좌표는 그림 px(게임의 도트 1칸), y는 아래로.
// 색은 빛을 받지 않는 재질(light.unlit)로 칠한다: UI 부품은 방 조명이 바뀌어도 같은 색이어야 해서다
// (색의 뜻: 회백 기본, 청록 헤이즈, 금 합성·특별, 빨강 위험·저주). 빛의 방향(위에서 온다)은 bake_ui.py가 역할로 나눈다:
// 위 가장자리 밝게, 아래 가장자리 어둡게, 판 안쪽 한 줄 그늘·반사, 막대 속의 반사 줄과 아래 그늘
// (pixelcore의 띠 단계 o.shade는 도트 1칸 선에는 기울기가 없어 단계가 생기지 않았다). 찍을 때는 albedo 보기(톤 매핑 전 칠한 색).
// 빛나는 것(헤이즈 게이지 속, 안개)은 emis로 표시하고 번짐은 계단식 단단한 띠로 부품 안에 그린다 (반투명 없음).
import {
  createApp, setFrame, bakeScene, layerStack, paintSurface, shapeFn, formBevel, formRound, formFlat, patternOf, Z, hexToLinear,
} from './engine/pixelcore.js';

const SPEC = await (await fetch('./parts.json')).json();
const [W, H] = SPEC.size;
setFrame(W, H);
const stack = layerStack({ planes: 1, sky: false });         // 뒤 판은 비워 둔다 (부품은 모두 놀이 판)
const zS = Z.SURFACE;

/** 기준 색 하나에서 7단 램프: 어두운 셋 · 기준 · 밝은 셋 (밝은 쪽은 흰색 쪽으로, 어두운 쪽은 남색 쪽으로) */
function rampAround(/** @type {number} */ c) {
  const r = (c >> 16) & 255, g = (c >> 8) & 255, b = c & 255;
  const mix = (/** @type {number[]} */ t, /** @type {number} */ k) => {
    const v = [r + (t[0] - r) * k, g + (t[1] - g) * k, b + (t[2] - b) * k].map((x) => Math.max(0, Math.min(255, Math.round(x))));
    return (v[0] << 16) | (v[1] << 8) | v[2];
  };
  const deep = [6, 8, 16], hi = [255, 255, 255];
  return [mix(deep, 0.6), mix(deep, 0.4), mix(deep, 0.2), c, mix(hi, 0.2), mix(hi, 0.38), mix(hi, 0.55)];
}

function paintPart(/** @type {any} */ L, /** @type {any} */ p) {
  const at = (/** @type {number} */ x, /** @type {number} */ y) => {
    const row = p.mask[y - p.y];
    return row ? row[x - p.x] ?? '.' : '.';
  };
  const all = shapeFn(p.x, p.y, p.w, p.h, (x, y) => (at(x, y) !== '.' ? 1 : 0));
  // 결·흐름 무늬가 있는 역할(어두운 속, 빛나는 기체)은 paintSurface로 먼저 칠하고, 한 색 역할(테두리 선·반사 줄)은
  // 그 위에 한 칸씩 찍는다 (한 색은 무늬가 없고, 같은 깊이의 표면끼리 칠하는 순서에 따라 덮이는 일이 없게)
  const order = p.roles.map((/** @type {any} */ r, /** @type {number} */ i) => [r, i]).sort((/** @type {any} */ a, /** @type {any} */ b) => (a[0].pattern ? 0 : 1) - (b[0].pattern ? 0 : 1));
  for (const [r, i] of order) {
    const key = i.toString(36);
    if (!r.pattern) {
      L.brush({ z: zS - 0.01, occ: 0, emis: r.emis ?? 0 });
      for (let y = p.y; y < p.y + p.h; y++) for (let x = p.x; x < p.x + p.w; x++) if (at(x, y) === key) L.put(x, y, r.color);
      L.brush({ emis: 0 });
      continue;
    }
    const shape = shapeFn(p.x, p.y, p.w, p.h, (x, y) => (at(x, y) === key ? 1 : 0));
    const form = r.form === 'tubeX' ? formRound({ of: 'cylinderX', box: [p.x, p.y, p.w, p.h], bands: r.bands ?? 3 })
      : r.form === 'bevel' ? formBevel(all, { width: 1, profile: 'round' }) : formFlat();
    const ramp = r.ramp ?? rampAround(r.color);
    const pattern = r.pattern === 'grain' ? patternOf('grain', { cell: [9, 3], seed: 7 + i })
      : patternOf('streaks', { along: 'u', amount: 0.5, seed: 11 + i });
    paintSurface(L, shape, form, { ramp, body: 3, pattern, vary: r.vary ?? 0.3, emis: r.emis ?? 0, occ: 0, light: { unlit: true } },
      { z: zS, origin: [p.x, p.y] });
  }
}

const stages = [{ name: 'parts', paint(/** @type {any} */ ctx) { for (const p of SPEC.parts) paintPart(ctx.layers.surface, p); } }];
const ENV = stack.apply({
  sky: { top: hexToLinear(0x000000), bottom: hexToLinear(0x000000) },
  ambient: { near: [1, 1, 1], far: [1, 1, 1] },
  bloom: { threshold: 2, intensity: 0, radius: 1, halo: 0 },
  toe: [0, 0, 0, 1],
  emissiveGain: 0,
});

/** @param {any} app */
const scene = (app) => ({
  camera: { x: 0, y: 0 },
  enter() {
    app.renderer.setEnvironment(ENV);
    // 마무리(join)는 1칸 선·외톨이 점을 이웃 색으로 메운다: UI 부품의 도트 1칸 테두리·꺾쇠·반사 줄이 지워져서 끈다
    const layers = stack.layers.map((/** @type {any} */ l) => (l.finish ? { ...l, finish: false } : l));
    app.setLayers(bakeScene({ layers, stages, view: [W, H], size: [W, H], seed: 3 }));
  },
  render() {},
  inspect: () => ({ parts: SPEC.parts.length }),
  boxes: () => [],
});

const app = await createApp({ canvas: /** @type {HTMLCanvasElement} */ (document.getElementById('view')), width: W, height: H,
  seed: 3, rendererOptions: { depth: stack.depth }, scenes: { main: scene }, initial: 'main' });
app.start();
