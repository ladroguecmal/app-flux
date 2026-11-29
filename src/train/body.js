import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { CAR } from './spec.js';
import { makeCurve, lerp } from '../lib/curves.js';

// ---------------------------------------------------------------------------
// Le nez : à chaque station le long du wagon, quatre courbes donnent les
// 10 points d'une demi-section. On empile, on miroite, on lisse.

const NOSE = {
  lead: {
    tip: CAR.noseTipLead,
    top: [[0.3, 1.0], [0.45, 0.99], [0.75, 0.945], [1.1, 0.855], [1.5, 0.72], [1.8, 0.62]],
    halfW: [[0.3, 0.75], [1.25, 0.76], [1.6, 0.74], [1.8, 0.67]],
    lower: [[0.3, 0.37], [0.9, 0.39], [1.3, 0.44], [1.8, 0.53]],
    crown: 0.055,
  },
  short: {
    tip: CAR.noseTipShort,
    top: [[0.3, 0.985], [0.45, 0.95], [0.75, 0.78]],
    halfW: [[0.3, 0.75], [0.62, 0.75], [0.75, 0.71]],
    lower: [[0.3, 0.37], [0.75, 0.42]],
    crown: 0.04,
  },
};

const SEG = [2, 1, 3, 1, 4, 3, 3, 5, 4];
const LINEAR = new Set([0, 1, 2]);
const ARCH_LIFT = { 2: 0.0, 3: 0.006, 4: 0.02 };

function cr(p0, p1, p2, p3, t) {
  const d = (a, b) => Math.max(1e-4, Math.hypot(b[0] - a[0], b[1] - a[1]) ** 0.5);
  const t1 = d(p0, p1);
  const t2 = t1 + d(p1, p2);
  const t3 = t2 + d(p2, p3);
  const u = lerp(t1, t2, t);
  const L = (a, b, ta, tb) => [
    ((tb - u) / (tb - ta)) * a[0] + ((u - ta) / (tb - ta)) * b[0],
    ((tb - u) / (tb - ta)) * a[1] + ((u - ta) / (tb - ta)) * b[1],
  ];
  const A1 = L(p0, p1, 0, t1);
  const A2 = L(p1, p2, t1, t2);
  const A3 = L(p2, p3, t2, t3);
  return L(L(A1, A2, 0, t2), L(A2, A3, t1, t3), t1, t2);
}

function noseSection(c, z, crown) {
  const hw = c.halfW(z);
  const top = c.top(z);
  const lo = c.lower(z);
  const pts = [
    [0, lo],
    [hw - 0.4, lo],
    [hw - 0.36, lo + 0.005],
    [hw - 0.03, lo],
    [hw + 0.015, lo + 0.02],
    [hw, top - 0.17],
    [hw - 0.02, top - 0.05],
    [hw - 0.09, top + crown * 0.3],
    [hw * 0.5, top + crown * 0.85],
    [0, top + crown],
  ];
  // Passage de roue : le bas du flanc suit le cercle ; il fait partie de la grille.
  const dz = z - CAR.frontBogieZ;
  if (Math.abs(dz) < CAR.archRadius) {
    const ay = CAR.archCenterY + Math.sqrt(CAR.archRadius ** 2 - dz * dz);
    for (const [i, lift] of Object.entries(ARCH_LIFT)) {
      pts[i][1] = Math.min(Math.max(pts[i][1], ay + lift), pts[5][1] - 0.03 - (4 - i) * 0.004);
    }
  }
  const out = [];
  for (let s = 0; s < pts.length - 1; s++) {
    for (let k = 0; k < SEG[s]; k++) {
      const t = k / SEG[s];
      if (LINEAR.has(s)) out.push([lerp(pts[s][0], pts[s + 1][0], t), lerp(pts[s][1], pts[s + 1][1], t)]);
      else {
        const p0 = LINEAR.has(s - 1) ? [2 * pts[s][0] - pts[s + 1][0], 2 * pts[s][1] - pts[s + 1][1]] : pts[s - 1];
        out.push(cr(p0, pts[s], pts[s + 1], pts[Math.min(pts.length - 1, s + 2)], t));
      }
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}

function buildNose(kind) {
  const spec = NOSE[kind];
  const c = {
    top: makeCurve(spec.top, { smooth: 0.18 }),
    halfW: makeCurve(spec.halfW, { smooth: 0.16 }),
    lower: makeCurve(spec.lower, { smooth: 0.2 }),
  };
  const z0 = CAR.tubFrontZ;
  const zs = [];
  for (let z = z0; z < spec.tip - 0.06; z += 0.02) zs.push(z);
  for (let z = spec.tip - 0.06; z < spec.tip; z += 0.012) zs.push(z);
  zs.push(spec.tip);
  for (const s of [-1, 1]) {
    const e = CAR.frontBogieZ + s * CAR.archRadius;
    if (e > z0 + 0.01 && e < spec.tip - 0.01) zs.push(e - s * 0.003, e + s * 0.003);
  }
  zs.sort((a, b) => a - b);
  const Z = zs.filter((z, i) => i === 0 || z - zs[i - 1] > 0.002);

  const rings = Z.map((z) => {
    const half = noseSection(c, z, spec.crown);
    const ring = half.map(([x, y]) => [x, y]);
    for (let j = half.length - 2; j >= 1; j--) ring.push([-half[j][0], half[j][1]]);
    return { z, ring };
  });
  const R = rings[0].ring.length;
  const pos = [];
  for (const { z, ring } of rings) for (const [x, y] of ring) pos.push(x, y, z);
  const idx = [];
  for (let i = 0; i < rings.length - 1; i++) {
    for (let j = 0; j < R; j++) {
      const a = i * R + j;
      const b = i * R + ((j + 1) % R);
      const d = (i + 1) * R + j;
      const e = (i + 1) * R + ((j + 1) % R);
      idx.push(a, b, d, d, b, e);
    }
  }
  const shell = new THREE.BufferGeometry();
  shell.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  shell.setIndex(idx);
  shell.computeVertexNormals();

  const caps = [];
  for (const [ri, dir] of [[0, -1], [rings.length - 1, 1]]) {
    const { z, ring } = rings[ri];
    let cy = 0;
    for (const p of ring) cy += p[1];
    cy /= R;
    const cp = [];
    for (let j = 0; j < R; j++) {
      const a = ring[j];
      const b = ring[(j + 1) % R];
      if (dir > 0) cp.push(0, cy, z, a[0], a[1], z, b[0], b[1], z);
      else cp.push(0, cy, z, b[0], b[1], z, a[0], a[1], z);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(cp, 3));
    g.computeVertexNormals();
    caps.push(g);
  }
  return mergeGeometries([shell.toNonIndexed(), ...caps]);
}

// ---------------------------------------------------------------------------
// La cuve : parois extrudées depuis leur profil (z, y), échancrées en U.

function sideWallShape() {
  const { rearZ, tubFrontZ, floorY, wallTopY: T } = CAR;
  const nb = CAR.notchBottomY;
  const r = 0.22;
  const cy = nb + r;
  const s = new THREE.Shape();
  s.moveTo(rearZ, floorY);
  s.lineTo(tubFrontZ, floorY);
  s.lineTo(tubFrontZ, 0.97);
  s.lineTo(0.24, 0.97);
  s.absarc(0.02, cy, r, 0, Math.PI, true);
  s.lineTo(-0.2, T - 0.08);
  s.quadraticCurveTo(-0.2, T, -0.28, T);
  s.lineTo(-0.46, T);
  s.quadraticCurveTo(-0.54, T, -0.54, T - 0.08);
  s.lineTo(-0.54, cy);
  s.absarc(-0.76, cy, r, 0, Math.PI, true);
  s.lineTo(-0.98, T - 0.08);
  s.quadraticCurveTo(-0.98, T, -1.06, T);
  s.lineTo(rearZ + 0.09, T);
  s.quadraticCurveTo(rearZ, T, rearZ, T - 0.09);
  s.lineTo(rearZ, floorY);
  return s;
}

function buildTub() {
  const t = CAR.wallThickness;
  const bevel = 0.014;
  const opts = { depth: t - 2 * bevel, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 3, curveSegments: 18 };
  const parts = [];
  const shape = sideWallShape();
  for (const side of [-1, 1]) {
    const g = new THREE.ExtrudeGeometry(shape, opts);
    // forme (z, y) extrudée selon +Z -> paroi dans le plan du flanc
    g.applyMatrix4(new THREE.Matrix4().makeRotationY(-Math.PI / 2));
    g.translate(side < 0 ? -(CAR.halfWidth - t + bevel) : CAR.halfWidth - bevel, 0, 0);
    parts.push(g);
  }
  // paroi arrière
  const w = CAR.halfWidth;
  const rs = new THREE.Shape();
  const T = CAR.wallTopY;
  rs.moveTo(-w + bevel, CAR.floorY);
  rs.lineTo(w - bevel, CAR.floorY);
  rs.lineTo(w - bevel, T - 0.1);
  rs.quadraticCurveTo(w - bevel, T, w - 0.1, T);
  rs.lineTo(-w + 0.1, T);
  rs.quadraticCurveTo(-w + bevel, T, -w + bevel, T - 0.1);
  rs.lineTo(-w + bevel, CAR.floorY);
  const rg = new THREE.ExtrudeGeometry(rs, opts);
  rg.translate(0, 0, CAR.rearZ + bevel);
  parts.push(rg);
  // jupe noire, légèrement en retrait
  const skirt = new RoundedBoxGeometry(2 * w - 0.05, CAR.floorY - CAR.skirtY + 0.02, CAR.tubFrontZ - CAR.rearZ - 0.03, 2, 0.015);
  skirt.translate(0, (CAR.floorY + CAR.skirtY) / 2 - 0.01, (CAR.tubFrontZ + CAR.rearZ) / 2);
  parts.push(skirt);
  return parts.map((g) => (g.index ? g.toNonIndexed() : g));
}

export function buildBodyGeometry(kind) {
  const geos = [buildNose(kind), ...buildTub()].map((g) => {
    const keep = new THREE.BufferGeometry();
    keep.setAttribute('position', g.getAttribute('position'));
    keep.setAttribute('normal', g.getAttribute('normal'));
    return keep;
  });
  const out = mergeGeometries(geos);
  out.computeBoundingSphere();
  return out;
}

export function buildFloorGeometry() {
  const g = new THREE.BoxGeometry(2 * CAR.halfWidth - 2 * CAR.wallThickness, 0.04, CAR.tubFrontZ - CAR.rearZ - CAR.wallThickness);
  g.translate(0, CAR.floorY - 0.02 + 0.005, (CAR.tubFrontZ + CAR.rearZ + CAR.wallThickness) / 2);
  return g;
}
