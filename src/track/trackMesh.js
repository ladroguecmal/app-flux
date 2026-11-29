import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { RAIL } from '../train/spec.js';

const strip = (g) => {
  const n = g.index ? g.toNonIndexed() : g;
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', n.getAttribute('position'));
  out.setAttribute('normal', n.getAttribute('normal'));
  return out;
};

// La voie est construite à partir d'une liste de repères le long de l'axe :
// { p: position, t: tangente, u: haut, r: droite } (Vector3).

export const trackMaterial = () => new THREE.MeshStandardMaterial({ color: 0x12b6e2, roughness: 0.5, metalness: 0.05 });

// Balaye un cercle le long des repères, décalé de (dx, dy) dans le repère local.
// On n'utilise pas TubeGeometry : ses repères de Frenet tourneraient tout seuls.
function sweep(frames, dx, dy, radius, closed, radial = 12) {
  const n = frames.length;
  const pos = [];
  const nrm = [];
  const c = new THREE.Vector3();
  const d = new THREE.Vector3();
  for (const f of frames) {
    c.copy(f.p).addScaledVector(f.r, dx).addScaledVector(f.u, dy);
    for (let k = 0; k < radial; k++) {
      const a = (k / radial) * Math.PI * 2;
      d.copy(f.r).multiplyScalar(Math.cos(a)).addScaledVector(f.u, Math.sin(a));
      pos.push(c.x + d.x * radius, c.y + d.y * radius, c.z + d.z * radius);
      nrm.push(d.x, d.y, d.z);
    }
  }
  const idx = [];
  const rows = closed ? n : n - 1;
  for (let i = 0; i < rows; i++) {
    const i2 = (i + 1) % n;
    for (let k = 0; k < radial; k++) {
      const k2 = (k + 1) % radial;
      const a = i * radial + k;
      const b = i * radial + k2;
      const e = i2 * radial + k;
      const g = i2 * radial + k2;
      idx.push(a, e, b, b, e, g);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  geo.setIndex(idx);
  return geo;
}

// Traverse en trapèze, profils carrés, dans le repère local (x droite, y haut, z le long).
function tieGeometry() {
  const g = [];
  const bar = (a, b, s = 0.06) => {
    const A = new THREE.Vector3(...a);
    const B = new THREE.Vector3(...b);
    const len = A.distanceTo(B);
    const box = new THREE.BoxGeometry(s, len + s * 0.6, s);
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
    box.applyMatrix4(new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(0.5), q, new THREE.Vector3(1, 1, 1)));
    return box;
  };
  const h = RAIL.gauge / 2;
  const yb = -(RAIL.spineDrop - RAIL.spineRadius) - 0.03;
  g.push(bar([-h, -0.02, 0], [-0.3, yb, 0]));
  g.push(bar([h, -0.02, 0], [0.3, yb, 0]));
  g.push(bar([-0.33, yb, 0], [0.33, yb, 0]));
  // patins sous les tubes
  for (const s of [-1, 1]) {
    const pad = new THREE.BoxGeometry(0.1, 0.05, 0.12);
    pad.translate(s * h, -RAIL.radius - 0.01, 0);
    g.push(pad);
  }
  // collier autour de la poutre
  const col = new THREE.CylinderGeometry(RAIL.spineRadius + 0.02, RAIL.spineRadius + 0.02, 0.1, 20);
  col.rotateX(Math.PI / 2);
  col.translate(0, -RAIL.spineDrop, 0);
  g.push(col);
  return mergeGeometries(g.map(strip));
}

export function buildTrack(frames, { closed = true, material = trackMaterial(), supports = null, extras = [] } = {}) {
  const group = new THREE.Group();
  const h = RAIL.gauge / 2;
  const parts = [sweep(frames, -h, 0, RAIL.radius, closed), sweep(frames, h, 0, RAIL.radius, closed), sweep(frames, 0, -RAIL.spineDrop, RAIL.spineRadius, closed, 16)];
  if (!closed) {
    // bouchons aux extrémités d'un tronçon ouvert
    for (const f of [frames[0], frames[frames.length - 1]]) {
      for (const [dx, dy, r] of [[-h, 0, RAIL.radius], [h, 0, RAIL.radius], [0, -RAIL.spineDrop, RAIL.spineRadius]]) {
        const cap = new THREE.CylinderGeometry(r * 1.15, r * 1.15, 0.03, 20);
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), f.t);
        const p = f.p.clone().addScaledVector(f.r, dx).addScaledVector(f.u, dy);
        cap.applyMatrix4(new THREE.Matrix4().compose(p, q, new THREE.Vector3(1, 1, 1)));
        parts.push(cap.toNonIndexed());
      }
    }
  }
  const rails = new THREE.Mesh(mergeGeometries(parts.map(strip)), material);
  rails.castShadow = rails.receiveShadow = true;
  group.add(rails);

  // traverses à intervalle régulier
  const step = Math.max(1, Math.round(RAIL.tieSpacing / frames.ds));
  const tieIdx = [];
  for (let i = closed ? 0 : 1; i < frames.length - (closed ? 0 : 1); i += step) tieIdx.push(i);
  const ties = new THREE.InstancedMesh(tieGeometry(), material, tieIdx.length);
  const m = new THREE.Matrix4();
  tieIdx.forEach((i, k) => {
    const f = frames[i];
    m.makeBasis(f.r, f.u, f.t).setPosition(f.p);
    ties.setMatrixAt(k, m);
  });
  ties.castShadow = ties.receiveShadow = true;
  group.add(ties);

  if (supports) group.add(buildSupports(frames, supports, material));
  for (const e of extras) group.add(e(frames));
  return group;
}

// Poteaux jusqu'au sol sous la poutre centrale.
function buildSupports(frames, { every = 7, groundY = 0, color = 0xf2f3f5 }, railMat) {
  const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.45, metalness: 0.3 });
  const step = Math.max(1, Math.round(every / frames.ds));
  const list = [];
  for (let i = 0; i < frames.length; i += step) {
    const f = frames[i];
    const base = f.p.clone().addScaledVector(f.u, -RAIL.spineDrop - RAIL.spineRadius);
    if (base.y - groundY > 1.2 && f.u.y > 0.3) list.push(base);
  }
  const col = new THREE.CylinderGeometry(0.22, 0.26, 1, 16);
  col.translate(0, 0.5, 0);
  const cols = new THREE.InstancedMesh(col, mat, list.length);
  const foot = new THREE.CylinderGeometry(0.55, 0.6, 0.25, 16);
  foot.translate(0, 0.125, 0);
  const feet = new THREE.InstancedMesh(foot, new THREE.MeshStandardMaterial({ color: 0xb8b6b0, roughness: 0.9 }), list.length);
  const m = new THREE.Matrix4();
  list.forEach((b, k) => {
    m.makeScale(1, b.y - groundY, 1).setPosition(b.x, groundY, b.z);
    cols.setMatrixAt(k, m);
    m.makeTranslation(b.x, groundY, b.z);
    feet.setMatrixAt(k, m);
  });
  cols.castShadow = true;
  feet.receiveShadow = true;
  const g = new THREE.Group();
  g.add(cols, feet);
  void railMat;
  return g;
}

// Repères d'un tronçon droit le long de +z, pour la vitrine.
export function straightFrames(z0, z1, y = 0, ds = 0.05) {
  const frames = [];
  for (let z = z0; z <= z1 + 1e-6; z += ds) {
    frames.push({ p: new THREE.Vector3(0, y, z), t: new THREE.Vector3(0, 0, 1), u: new THREE.Vector3(0, 1, 0), r: new THREE.Vector3(1, 0, 0) });
  }
  frames.ds = ds;
  return frames;
}
