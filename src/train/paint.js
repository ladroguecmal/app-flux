import * as THREE from 'three';
import { CAR } from './spec.js';

// La livrée n'est pas une texture : elle est calculée pixel par pixel dans le
// repère du wagon, en mètres. Les bords sont adoucis sur ~3 mm (fwidth), donc
// nets de près et sans escalier de loin.

export const PALETTE = {
  orange: '#ff8c1a',
  orangeDeep: '#f47a10',
  orangeLight: '#ffb54d',
  yellow: '#fff200',
  pin: '#dcdcf2',
  skirt: '#0d0d0f',
  under: '#151517',
};

const glslColor = (hex) => {
  const c = new THREE.Color(hex).convertSRGBToLinear();
  return `vec3(${c.r.toFixed(4)}, ${c.g.toFixed(4)}, ${c.b.toFixed(4)})`;
};

const LIVERY_GLSL = /* glsl */ `
varying vec3 vLivPos;
varying vec3 vLivNrm;

float band(float v, float a, float b, float w) {
  return smoothstep(a - w, a + w, v) * (1.0 - smoothstep(b - w, b + w, v));
}

float pinY(float z) {
  float t = clamp((z - ${CAR.tubFrontZ.toFixed(3)}) / ${(CAR.noseTipLead - CAR.tubFrontZ).toFixed(3)}, 0.0, 1.0);
  return 0.73 - 0.17 * t * t * (3.0 - 2.0 * t);
}

vec3 livery(vec3 p, vec3 n, out float rough) {
  vec3 orange = ${glslColor(PALETTE.orange)};
  vec3 deep = ${glslColor(PALETTE.orangeDeep)};
  vec3 light = ${glslColor(PALETTE.orangeLight)};
  vec3 yellow = ${glslColor(PALETTE.yellow)};
  vec3 pin = ${glslColor(PALETTE.pin)};
  vec3 skirt = ${glslColor(PALETTE.skirt)};
  vec3 under = ${glslColor(PALETTE.under)};
  rough = 0.38;
  vec3 col = orange;
  float ax = abs(p.x);
  bool outerSide = n.x * sign(p.x) > 0.45 && ax > ${(CAR.halfWidth - 0.05).toFixed(3)};
  float w = max(fwidth(p.y), fwidth(p.z)) * 0.75 + 0.0015;

  if (outerSide) {
    float py = pinY(p.z);
    // sous le liseré : bande jaune sur la cuve, orange foncé sur le nez
    float lower = 1.0 - smoothstep(py - 0.014 - w, py - 0.014 + w, p.y);
    float tubEnd = ${CAR.tubFrontZ.toFixed(3)} - 0.02;
    // la bande jaune s'arrête en arrondi devant le passage de roue
    float r = 0.13;
    float cy = clamp(p.y, ${CAR.floorY.toFixed(3)} + r, py - 0.014 - r);
    float d = length(vec2(max(p.z - (tubEnd - r), 0.0), p.y - cy)) - r;
    float yel = (1.0 - smoothstep(-w, w, d)) * lower;
    col = mix(col, deep, lower * step(tubEnd - 0.2, p.z) * (1.0 - yel));
    col = mix(col, yellow, yel);
    // liseré
    col = mix(col, pin, band(p.y, py - 0.009, py + 0.009, w));
  }
  // dessus du nez : bandes en éventail qui s'élargissent vers l'avant
  if (n.y > 0.25 && p.z > ${CAR.tubFrontZ.toFixed(3)} + 0.02 && p.y > 0.5) {
    float r = ax / (p.z + 0.55);
    float wr = fwidth(r) * 0.75 + 0.002;
    vec3 c = light;
    c = mix(c, yellow, smoothstep(0.05 - wr, 0.05 + wr, r));
    c = mix(c, orange, smoothstep(0.14 - wr, 0.14 + wr, r));
    c = mix(c, yellow, smoothstep(0.205 - wr, 0.205 + wr, r));
    c = mix(c, deep, smoothstep(0.285 - wr, 0.285 + wr, r));
    col = c;
    // liseré blanc sur l'arête avant
    col = mix(col, pin, smoothstep(${(CAR.noseTipLead - 0.035).toFixed(3)} - w, ${(CAR.noseTipLead - 0.035).toFixed(3)} + w, p.z));
  }
  // jupe et dessous
  if (p.y < ${CAR.floorY.toFixed(3)} + 0.005 && p.z < ${CAR.tubFrontZ.toFixed(3)} + 0.02) { col = skirt; rough = 0.55; }
  if (n.y < -0.55) { col = under; rough = 0.7; }
  return col;
}
`;

export function makePaintMaterial() {
  const mat = new THREE.MeshPhysicalMaterial({
    name: 'Paint',
    color: 0xffffff,
    roughness: 0.32,
    metalness: 0,
    clearcoat: 0.25,
    clearcoatRoughness: 0.3,
  });
  mat.onBeforeCompile = (sh) => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vLivPos;\nvarying vec3 vLivNrm;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvLivPos = position;\nvLivNrm = normal;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\n' + LIVERY_GLSL)
      .replace(
        'vec4 diffuseColor = vec4( diffuse, opacity );',
        'float livRough;\nvec4 diffuseColor = vec4( livery(vLivPos, normalize(vLivNrm), livRough), opacity );',
      )
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = livRough;');
  };
  mat.customProgramCacheKey = () => 'coaster-livery-v1';
  return mat;
}
