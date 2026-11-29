import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

// Visionneuse du wagon construit par tools/wagon.py (public/wagon.glb),
// dans la mise en scène de la photo : socle noir brillant, mur blanc.
const canvas = document.getElementById('view');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(2, devicePixelRatio));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xe9eaed);
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.6;

const BASE_Y = -1.0; // dessus du socle, dans le repère du wagon (voir le contrat de tools/wagon.py)
const mirror = new Reflector(new THREE.PlaneGeometry(16, 16), { textureWidth: 1024, textureHeight: 1024, color: 0x404044 });
mirror.rotation.x = -Math.PI / 2;
mirror.position.y = BASE_Y - 0.002;
scene.add(mirror);
const tint = new THREE.Mesh(new THREE.PlaneGeometry(16, 16), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.8 }));
tint.rotation.x = -Math.PI / 2;
tint.position.y = BASE_Y;
scene.add(tint);
const wall = new THREE.Mesh(new THREE.PlaneGeometry(30, 14), new THREE.MeshStandardMaterial({ color: 0xf2f2f4, roughness: 0.95 }));
wall.position.set(-3.2, 5, 0);
wall.rotation.y = Math.PI / 2;
scene.add(wall);

const key = new THREE.DirectionalLight(0xffffff, 2.4);
key.position.set(3, 7, -2.5);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4 });
key.shadow.bias = -0.0004;
key.shadow.normalBias = 0.02;
scene.add(key, new THREE.HemisphereLight(0xffffff, 0x3a3a3a, 0.5));

// glTF : y vers le haut ; le nez du wagon (+y de Blender) regarde vers -z.
const camera = new THREE.PerspectiveCamera(36, 1, 0.05, 100);
camera.position.set(3.75, 2.55, -2.05);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0.32, -0.05);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.495;
controls.minDistance = 1.5;
controls.maxDistance = 14;
controls.update();

const status = document.getElementById('status');
new GLTFLoader().load(
  './wagon.glb',
  (gltf) => {
    gltf.scene.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    scene.add(gltf.scene);
    status.textContent = '';
    window.__ready = true;
  },
  undefined,
  (e) => {
    status.textContent = 'Impossible de charger wagon.glb : lancez d’abord npm run wagon.';
    console.error(e);
  },
);

function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();
renderer.setAnimationLoop(() => {
  controls.update();
  renderer.render(scene, camera);
});
