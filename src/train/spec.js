// Le contrat entre le wagon, la voie et la physique. Une seule source.
export const RAIL = {
  gauge: 1.3, // entre axes des deux tubes
  radius: 0.065,
  spineDrop: 0.52, // centre de la poutre centrale sous l'axe des rails
  spineRadius: 0.13,
  tieSpacing: 1.25,
};

export const CAR = {
  halfWidth: 0.75,
  rearZ: -1.3,
  tubFrontZ: 0.3,
  noseTipLead: 1.8,
  noseTipShort: 0.75,
  frontBogieZ: 0.62,
  rearBogieZ: -1.0,
  wheelRadius: 0.145,
  wheelPitch: 0.32, // entre les deux roues en tandem
  skirtY: 0.37, // bas de jupe
  floorY: 0.47, // dessus du plancher, haut de la jupe
  wallTopY: 1.14,
  notchBottomY: 0.76,
  wallThickness: 0.075,
  // dossier de chaque rangée (z du dossier)
  rows: [-0.42, -1.18],
  seatX: [-0.33, 0.33],
  // passage de roue avant dans le flanc du nez
  archCenterY: 0.3,
  archRadius: 0.36,
  // les wagons se suivent à ce pas le long de la voie
  pitch: 2.3,
};

// Liseré : descend de l'arrière vers la pointe du nez.
export function pinY(z) {
  const t = Math.min(1, Math.max(0, (z - CAR.tubFrontZ) / (CAR.noseTipLead - CAR.tubFrontZ)));
  return 0.73 - 0.17 * t * t * (3 - 2 * t);
}

export const MAT = { paint: 'Paint', seat: 'Seat', restraint: 'Restraint' };
