import * as THREE from 'three';
import { CAR, MAT } from './spec.js';
import { makePaintMaterial } from './paint.js';
import { buildBodyGeometry, buildFloorGeometry } from './body.js';
import { buildSeats, buildRestraints, buildBogie, buildCoupler } from './parts.js';

let shared = null;
function materials() {
  if (shared) return shared;
  shared = {
    paint: makePaintMaterial(),
    seat: new THREE.MeshStandardMaterial({ name: MAT.seat, color: 0x101012, roughness: 0.62 }),
    restraint: new THREE.MeshStandardMaterial({ name: MAT.restraint, color: 0x0b0b0c, roughness: 0.38, metalness: 0.25 }),
    floor: new THREE.MeshStandardMaterial({ color: 0x2a2b2e, roughness: 0.9 }),
    tyre: new THREE.MeshStandardMaterial({ color: 0x1d1e22, roughness: 0.7 }),
    copper: new THREE.MeshStandardMaterial({ color: 0xd0703c, roughness: 0.28, metalness: 0.9 }),
    hub: new THREE.MeshStandardMaterial({ color: 0x9da2a8, roughness: 0.42, metalness: 0.55 }),
    frame: new THREE.MeshStandardMaterial({ color: 0x0e0e10, roughness: 0.5, metalness: 0.3 }),
  };
  return shared;
}

const geoCache = {};
function geometries(kind) {
  if (!geoCache[kind]) {
    geoCache[kind] = { body: buildBodyGeometry(kind), floor: buildFloorGeometry() };
    if (!geoCache.seats) {
      geoCache.seats = buildSeats();
      geoCache.restraints = buildRestraints();
      geoCache.coupler = buildCoupler();
    }
  }
  return { ...geoCache[kind], seats: geoCache.seats, restraints: geoCache.restraints, coupler: geoCache.coupler };
}

// Un wagon complet. `lead` : wagon de tête avec le long nez.
export function buildCar({ lead = true } = {}) {
  const m = materials();
  const g = geometries(lead ? 'lead' : 'short');
  const root = new THREE.Group();
  root.name = lead ? 'CarLead' : 'Car';
  const add = (geo, mat) => {
    const mesh = new THREE.Mesh(geo, mat);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    root.add(mesh);
    return mesh;
  };
  add(g.body, m.paint);
  add(g.seats.shell, m.paint);
  add(g.seats.black, m.seat);
  add(g.restraints, m.restraint);
  add(g.floor, m.floor);
  add(g.coupler, m.frame);

  const spins = [];
  for (const [tag, z] of [['F', CAR.frontBogieZ], ['R', CAR.rearBogieZ]]) {
    // face à +z avec y en haut, la droite du passager est -x
    for (const [s, side] of [['L', 1], ['R', -1]]) {
      const b = buildBogie(`Bogie${tag}${s}`, z, side, m);
      root.add(b.node);
      spins.push(...b.spins);
    }
  }

  let angle = 0;
  return {
    root,
    lead,
    // le jeu écrase la rotation des roues à chaque image
    update(speed, dt) {
      angle += (speed * dt) / CAR.wheelRadius;
      for (const s of spins) s.obj.rotation.x = (angle * CAR.wheelRadius * (s.sign || 1)) / s.r;
    },
  };
}
