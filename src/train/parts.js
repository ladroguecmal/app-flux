import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { CAR, RAIL } from './spec.js';

const strip = (g) => {
  const n = g.index ? g.toNonIndexed() : g;
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', n.getAttribute('position'));
  out.setAttribute('normal', n.getAttribute('normal'));
  return out;
};
const rbox = (w, h, d, r, m) => {
  const g = new RoundedBoxGeometry(w, h, d, 3, r);
  g.applyMatrix4(m);
  return g;
};
const M = (x, y, z, rx = 0, ry = 0, rz = 0) =>
  new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), new THREE.Vector3(1, 1, 1));

// ---------------------------------------------------------------------------
// Sièges : baquet noir + appuie-tête ; derrière, une coque orange plus grande.

export function buildSeats() {
  const black = [];
  const shell = [];
  const tilt = -0.2;
  for (const zb of CAR.rows) {
    for (const sx of CAR.seatX) {
      black.push(rbox(0.5, 0.12, 0.44, 0.04, M(sx, CAR.floorY + 0.2, zb + 0.3, 0.06)));
      black.push(rbox(0.5, 0.12, 0.3, 0.03, M(sx, CAR.floorY + 0.08, zb + 0.32)));
      // dossier et joues latérales
      black.push(rbox(0.48, 0.6, 0.1, 0.045, M(sx, 0.92, zb + 0.08, tilt)));
      for (const s of [-1, 1]) black.push(rbox(0.07, 0.5, 0.16, 0.03, M(sx + s * 0.235, 0.86, zb + 0.12, tilt)));
      // appuie-tête à oreilles
      black.push(rbox(0.34, 0.24, 0.12, 0.05, M(sx, 1.26, zb + 0.01, tilt)));
      for (const s of [-1, 1]) black.push(rbox(0.07, 0.2, 0.15, 0.03, M(sx + s * 0.17, 1.25, zb + 0.04, tilt)));
      // coque orange
      shell.push(rbox(0.58, 0.9, 0.07, 0.035, M(sx, 0.94, zb - 0.0, tilt)));
      shell.push(rbox(0.42, 0.3, 0.07, 0.035, M(sx, 1.27, zb - 0.06, tilt)));
    }
  }
  return { black: mergeGeometries(black.map(strip)), shell: mergeGeometries(shell.map(strip)) };
}

// ---------------------------------------------------------------------------
// Arceaux : de chaque côté du siège, une boucle tubulaire ; une barre ventrale.

function tube(points, r = 0.018) {
  const curve = new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p)), false, 'catmullrom', 0.08);
  return new THREE.TubeGeometry(curve, 48, r, 8, false);
}

export function buildRestraints() {
  const g = [];
  for (const zb of CAR.rows) {
    for (const sx of CAR.seatX) {
      for (const s of [-1, 1]) {
        const x = sx + s * 0.28;
        g.push(
          tube([
            [x, 0.6, zb + 0.16],
            [x, 1.04, zb + 0.13],
            [x, 1.09, zb + 0.2],
            [x, 1.08, zb + 0.44],
            [x, 1.02, zb + 0.5],
            [x, 0.74, zb + 0.5],
          ]),
        );
      }
      g.push(tube([[sx - 0.28, 1.02, zb + 0.5], [sx - 0.1, 1.035, zb + 0.53], [sx + 0.1, 1.035, zb + 0.53], [sx + 0.28, 1.02, zb + 0.5]], 0.02));
      // coussin de barre ventrale
      g.push(rbox(0.4, 0.08, 0.12, 0.035, M(sx, 0.8, zb + 0.5)));
    }
  }
  return mergeGeometries(g.map(strip));
}

// ---------------------------------------------------------------------------
// Roues : bandage sombre, jante cuivrée, moyeu gris à 5 branches.

function lathe(profile, seg = 40) {
  const g = new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)), seg);
  g.rotateZ(Math.PI / 2); // axe de révolution : x
  return g;
}

let wheelCache = null;
function wheelGeometries() {
  if (wheelCache) return wheelCache;
  const R = CAR.wheelRadius;
  const w = 0.075;
  const tyre = lathe([
    [R - 0.022, -w / 2],
    [R - 0.006, -w / 2],
    [R, -w / 2 + 0.008],
    [R + 0.002, 0],
    [R, w / 2 - 0.008],
    [R - 0.006, w / 2],
    [R - 0.022, w / 2],
  ]);
  const rim = lathe([
    [R - 0.052, -w / 2 + 0.006],
    [R - 0.02, -w / 2 + 0.002],
    [R - 0.016, -w / 2 - 0.004],
    [R - 0.024, -w / 2 - 0.008],
    [R - 0.034, -w / 2 - 0.002],
    [R - 0.034, w / 2 + 0.002],
    [R - 0.024, w / 2 + 0.008],
    [R - 0.016, w / 2 + 0.004],
    [R - 0.02, w / 2 - 0.002],
    [R - 0.052, w / 2 - 0.006],
  ]);
  // étoile à 5 branches extrudée
  const star = new THREE.Shape();
  const n = 5;
  const ro = R - 0.046;
  for (let i = 0; i <= n * 8; i++) {
    const a = (i / (n * 8)) * Math.PI * 2;
    const k = (i % 8) / 8;
    const spoke = Math.max(0, Math.cos(k * Math.PI * 2)) ** 3;
    const r = 0.028 + (ro - 0.028) * (0.18 + 0.82 * spoke);
    const p = [Math.cos(a) * r, Math.sin(a) * r];
    if (i === 0) star.moveTo(...p);
    else star.lineTo(...p);
  }
  const hub = new THREE.ExtrudeGeometry(star, { depth: w * 0.55, bevelEnabled: true, bevelThickness: 0.006, bevelSize: 0.005, bevelSegments: 2, curveSegments: 4 });
  hub.translate(0, 0, -w * 0.275);
  hub.rotateY(Math.PI / 2);
  const cap = new THREE.CylinderGeometry(0.03, 0.034, w + 0.02, 20);
  cap.rotateZ(Math.PI / 2);
  wheelCache = { tyre, rim, hub: mergeGeometries([strip(hub), strip(cap)]) };
  return wheelCache;
}

export function buildWheel(mats) {
  const g = wheelGeometries();
  const spin = new THREE.Group();
  spin.add(new THREE.Mesh(g.tyre, mats.tyre), new THREE.Mesh(g.rim, mats.copper), new THREE.Mesh(g.hub, mats.hub));
  spin.traverse((o) => (o.castShadow = true));
  return spin;
}

// Bogie : par côté, deux roues porteuses en tandem sur le tube, une roue de
// guidage à l'extérieur, une roue anti-soulèvement dessous, sur un support noir.
export function buildBogie(name, z, side, mats) {
  const node = new THREE.Group();
  node.name = name;
  const xr = side * (RAIL.gauge / 2);
  node.position.set(xr, 0, z);
  const spins = [];
  const R = CAR.wheelRadius;
  for (const dz of [-CAR.wheelPitch / 2, CAR.wheelPitch / 2]) {
    const w = buildWheel(mats);
    w.position.set(0, RAIL.radius + R, dz);
    node.add(w);
    spins.push({ obj: w, axis: 'x', r: R });
  }
  const small = 0.065;
  const guide = buildWheel(mats);
  guide.scale.setScalar(small / R);
  guide.rotation.z = Math.PI / 2;
  guide.position.set(side * (RAIL.radius + small), 0, 0);
  node.add(guide);
  const up = buildWheel(mats);
  up.scale.setScalar(small / R);
  up.position.set(0, -(RAIL.radius + small), 0);
  node.add(up);
  spins.push({ obj: up, axis: 'x', r: small, sign: -1 });

  const frame = [];
  // flasques de part et d'autre des roues porteuses
  // flasque intérieure seulement : la face extérieure des roues reste visible
  frame.push(rbox(0.022, 0.2, 0.56, 0.01, M(-side * 0.06, RAIL.radius + R + 0.01, 0)));
  frame.push(rbox(0.05, 0.05, 0.6, 0.01, M(0, RAIL.radius + 2 * R + 0.0, 0)));
  // étrier qui descend autour du tube, côté extérieur
  frame.push(rbox(0.025, 0.3, 0.1, 0.01, M(side * (RAIL.radius + small * 2 + 0.02), -0.02, 0)));
  frame.push(rbox(0.2 + RAIL.radius, 0.025, 0.1, 0.01, M(side * 0.06, -(RAIL.radius + small * 2 + 0.01), 0)));
  // bras vers la caisse
  frame.push(rbox(0.16, 0.06, 0.2, 0.015, M(-side * 0.05, RAIL.radius + 2 * R + 0.02, 0)));
  const f = new THREE.Mesh(mergeGeometries(frame.map(strip)), mats.frame);
  f.castShadow = true;
  node.add(f);
  return { node, spins };
}

export function buildCoupler() {
  const g = [
    rbox(0.14, 0.08, 0.34, 0.02, M(0, CAR.skirtY, CAR.rearZ - 0.1)),
    rbox(0.22, 0.12, 0.08, 0.02, M(0, CAR.skirtY, CAR.rearZ - 0.26)),
    rbox(RAIL.gauge, 0.06, 0.1, 0.02, M(0, CAR.skirtY - 0.02, CAR.rearBogieZ)),
    rbox(RAIL.gauge, 0.06, 0.1, 0.02, M(0, CAR.skirtY - 0.02, CAR.frontBogieZ)),
  ];
  return mergeGeometries(g.map(strip));
}
