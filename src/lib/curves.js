// Une ligne de caractère = une fonction 1-D le long de la longueur.
// Quelques paires (position, valeur) reliées par des segments, puis floutées
// par une fenêtre de Hann. Changer une clé, relancer : la forme change.

export function makeCurve(keys, { smooth = 0.2, z0 = -3, z1 = 3, step = 0.004 } = {}) {
  const k = [...keys].sort((a, b) => a[0] - b[0]);
  const lin = (z) => {
    if (z <= k[0][0]) return k[0][1];
    for (let i = 1; i < k.length; i++) {
      if (z <= k[i][0]) {
        const [za, va] = k[i - 1];
        const [zb, vb] = k[i];
        return va + ((vb - va) * (z - za)) / (zb - za);
      }
    }
    return k[k.length - 1][1];
  };
  if (smooth <= 0) return lin;
  const n = Math.round((z1 - z0) / step) + 1;
  const half = Math.max(1, Math.round(smooth / 2 / step));
  const kernel = [];
  let ksum = 0;
  for (let i = -half; i <= half; i++) {
    const w = 0.5 + 0.5 * Math.cos((Math.PI * i) / (half + 1));
    kernel.push(w);
    ksum += w;
  }
  const raw = new Float64Array(n + 2 * half);
  for (let i = 0; i < raw.length; i++) raw[i] = lin(z0 + (i - half) * step);
  const table = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    let s = 0;
    for (let j = 0; j < kernel.length; j++) s += raw[i + j] * kernel[j];
    table[i] = s / ksum;
  }
  return (z) => {
    const f = Math.min(n - 1.0001, Math.max(0, (z - z0) / step));
    const i = Math.floor(f);
    const t = f - i;
    return table[i] * (1 - t) + table[i + 1] * t;
  };
}

export const lerp = (a, b, t) => a + (b - a) * t;
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const smoothstep = (a, b, v) => {
  const t = clamp((v - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
