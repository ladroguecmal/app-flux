# Notes avant la géométrie

Écrites avant le premier sommet, à partir de la photo de référence : une
maquette imprimée en 3D du **wagon de tête du train du Carolina Cyclone**
(montagnes russes Arrow à loopings, Carowinds), orange, sur un tronçon de rail
cyan. Les harnais noirs sont les « over-the-shoulder restraints » des trains
Arrow à loopings. Toute décision de modélisation doit pouvoir se rattacher à
ces deux pages. Les nombres sont ceux de `tools/wagon.py` (après la manche 1
du juge, voir `judge/verdicts.md`).

## Proportions (en mètres, échelle réelle)

| Mesure | Valeur |
| --- | --- |
| Longueur de caisse | 3,15 m (arrière à −1,30, bec du nez à +1,85) |
| Capot / compartiment | ≈ 50 % / 50 % de la longueur de caisse |
| Largeur de caisse | 1,52 m (demi-largeur 0,76), le nez s'évase à 1,56 m |
| Bas de jupe → haut de paroi | 0,40 → 1,30 m |
| Sur le flanc, du bas (0) au haut (1) | jupe 0–0,14 · barre jaune 0,14–0,30 · bandeau orange · liseré 0,39 |
| Échancrure avant / arrière | fond à 0,88 m (U profond) / 1,04 m (encoche à pans coupés) |
| Dossiers | noirs, jusqu'à 1,47 m, chapeau orange jusqu'à 1,60 m |
| Capot | 1,13 m contre la cuve, bec à 0,78 m ; lèvre de ~8 cm |
| Roues porteuses | rayon 0,16 m, deux en tandem par côté et par bogie |
| Écartement des rails | 1,40 m : la face des roues affleure le flanc |
| Rail → socle | 0,48 m : une échelle basse |

## Les 12 choses qui font lire « ce wagon » au premier coup d'œil

1. **Le capot à facettes** : flanc droit, chanfrein qui s'élargit vers
   l'avant (le pli en diagonale), dessus légèrement bombé, arêtes vives.
2. **Les bandes du capot** : deux bandes jaune citron qui s'affinent vers
   l'avant, autour d'une bande orange clair ; orange au-delà.
3. **Le liseré lavande** à hauteur fixe sur la cuve, qui descend le long du
   nez jusqu'au coin bas du bec.
4. **La barre jaune** arrondie sous le bandeau orange, bout avant en quart
   de rond juste devant le passage de roue.
5. **La jupe noire** en bas, en retrait.
6. **Les parois en escalier** : coin arrière chanfreiné, encoche à pans
   coupés pour la rangée 2, U profond pour la rangée 1.
7. **Les dossiers noirs à chapeau orange**, qui dépassent nettement des parois.
8. **Les harnais noirs** : deux bras plats en L par siège, avec une poignée
   en fil de chaque côté.
9. **Les roues en tandem** : fin bandage cuivré, moyeu gris à 5 branches,
   carter noir derrière.
10. **Le bogie arrière en porte-à-faux** derrière la caisse, avec l'attelage.
11. **Le rail en échelle basse** cyan : deux tubes qui se recourbent vers le
    socle aux deux bouts, montants à goussets, patins plats.
12. **Le PLA** : couleurs franches, satiné, pièces de couleurs séparées.

## Ce que voit la caméra

- **La vue « photo »** (avant droit, en hauteur) : c'est la vue de la
  référence, celle que le juge compare d'abord. On y voit surtout le dessus
  du capot et ses bandes, le flanc, l'intérieur de la cuve, les roues avant.
- Les autres vues (flanc, trois-quarts, dessus, sièges, roue) ne peuvent être
  jugées que sur leur vraisemblance : la photo ne les montre pas.

## Le contrat

`tools/wagon.py` en est la source unique (son en-tête le répète).

- Repère Blender : **z vers le haut**, le wagon avance vers **+y**, x en
  travers ; origine sur l'axe de la voie, à la hauteur de l'axe des tubes.
  Exporté en glTF **y vers le haut** (le nez vers −z), lu par `src/main.js`.
- Nœud racine `Wagon` ; bogies `BogieFL`, `BogieFR`, `BogieRL`, `BogieRR` ;
  chaque roue est un objet à part, construit pour son côté (pas une copie en
  miroir), dont la rotation autour de x peut être écrasée.
- Racine `Track` pour le tronçon de rail ; le socle est à z = −0,48.
- Matériaux par leur nom : `Paint` (livrée), `Shell`, `Yellow`, `Skirt`,
  `Seat`, `Restraint`, `Track`, `Copper`, `Hub`, `Frame`.
