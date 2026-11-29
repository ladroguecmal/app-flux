import * as THREE from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { buildCar } from '../train/buildCar.js';
import { buildTrack, straightFrames } from '../track/trackMesh.js';
import { RAIL } from '../train/spec.js';

// La vitrine reprend la mise en scène de la photo de référence : un tronçon de
// rail posé sur un socle noir brillant, devant un mur blanc.
export function createShowroom(renderer) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xe8e9ec);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.55;

  const baseY = -(RAIL.spineDrop + RAIL.spineRadius) - 0.33;
  const mirror = new Reflector(new THREE.PlaneGeometry(14, 14), {
    textureWidth: 1024,
    textureHeight: 1024,
    color: 0x3a3a3e,
  });
  mirror.rotation.x = -Math.PI / 2;
  mirror.position.y = baseY;
  scene.add(mirror);
  const tint = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.78 }));
  tint.rotation.x = -Math.PI / 2;
  tint.position.y = baseY + 0.002;
  scene.add(tint);
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(30, 16), new THREE.MeshStandardMaterial({ color: 0xf1f1f3, roughness: 0.95 }));
  wall.position.set(5, 6, 0);
  wall.rotation.y = -Math.PI / 2;
  scene.add(wall);

  const frames = straightFrames(-2.4, 2.4);
  const track = buildTrack(frames, { closed: false });
  scene.add(track);
  // pieds du tronçon jusqu'au socle
  const legMat = track.children[0].material;
  for (const z of [-1.6, 0, 1.6]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.16, -baseY - RAIL.spineDrop, 0.22), legMat);
    leg.position.set(0, (baseY - RAIL.spineDrop) / 2, z);
    leg.castShadow = true;
    scene.add(leg);
  }

  const car = buildCar({ lead: true });
  car.root.position.z = -0.25;
  scene.add(car.root);

  const key = new THREE.DirectionalLight(0xffffff, 2.2);
  key.position.set(-4, 8, 3);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.left = -4;
  key.shadow.camera.right = 4;
  key.shadow.camera.top = 4;
  key.shadow.camera.bottom = -4;
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.02;
  scene.add(key);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x404040, 0.6));

  const camera = new THREE.PerspectiveCamera(32, 1, 0.05, 100);
  camera.position.set(-4.6, 3.6, 2.6);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.45, 0.35);
  controls.enableDamping = true;
  controls.maxPolarAngle = Math.PI * 0.49;
  controls.minDistance = 2;
  controls.maxDistance = 14;
  controls.autoRotate = false;
  controls.autoRotateSpeed = 0.6;
  controls.enabled = false;
  controls.update();

  return {
    scene,
    camera,
    controls,
    setView(name) {
      const views = {
        photo: [[-4.6, 3.6, 2.6], [0, 0.45, 0.35]],
        side: [[-6.5, 1.2, 0.2], [0, 0.55, 0.2]],
        front: [[-1.6, 2.0, 5.4], [0, 0.6, 0.6]],
        rear: [[2.2, 2.6, -5.2], [0, 0.7, -0.4]],
        top: [[-0.01, 7, 0.3], [0, 0.4, 0.3]],
        seats: [[-1.9, 2.6, -2.6], [0, 0.9, -0.5]],
      };
      const v = views[name] || views.photo;
      camera.position.set(...v[0]);
      controls.target.set(...v[1]);
      controls.update();
    },
    update(dt) {
      controls.update(dt);
    },
  };
}
