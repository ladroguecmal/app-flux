# Notes avant la géométrie

Écrites avant le premier sommet, à partir de la photo de référence (wagon de
tête orange sur un tronçon de rail cyan). Toute décision de modélisation doit
pouvoir se rattacher à ces deux pages.

## Proportions (en mètres, échelle réelle)

| Mesure | Valeur visée |
| --- | --- |
| Longueur du wagon de tête | 3,10 m (arrière à −1,30, pointe du nez à +1,80) |
| Longueur d'un wagon suiveur | 2,05 m (nez court jusqu'à +0,75) |
| Largeur de caisse | 1,50 m (demi-largeur 0,75) |
| Écartement des rails | 1,10 m entre axes de tube |
| Rayon d'un tube de rail | 0,065 m |
| Bas de jupe | 0,30 m au-dessus de l'axe des rails |
| Haut des parois (hors échancrures) | 1,10 m, fond d'échancrure à 0,72 m |
| Haut des appuie-têtes | 1,32 m |
| Nez | 0,98 m à l'arrière, 0,58 m à la pointe : un long coin |
| Roues porteuses | rayon 0,12 m, deux en tandem par côté et par bogie |

## Les 12 choses qui font lire « wagon de montagnes russes » au premier coup d'œil

1. **Le long nez en coin**, bombé, qui dépasse loin devant les roues.
2. **Les bandes en éventail** jaune / orange clair / orange foncé sur le nez, qui s'élargissent vers l'avant.
3. **Le liseré clair** qui court de l'arrière jusqu'à la pointe en descendant.
4. **La bande jaune** sous le liseré sur la cuve, qui s'arrête en arrondi devant la roue avant.
5. **La jupe noire** en bas, légèrement en retrait.
6. **Les parois échancrées en U** : une échancrure par rangée pour enjamber.
7. **Les sièges baquets noirs** avec appuie-tête, dos de coque orange.
8. **Les arceaux de sécurité** noirs, tubulaires, qui dépassent des parois.
9. **Les roues en tandem** à jante cuivrée et moyeu gris à 5 branches, sur support noir.
10. **Le rail à deux tubes** cyan avec traverses en trapèze et poutre centrale.
11. **Le passage de roue** découpé dans le flanc du nez, sombre dedans.
12. **Des arêtes arrondies** partout : rien n'est une boîte nette.

## Ce que voient les caméras

- **Vue embarquée** (premier rang, tête à 1,25 m) : le dessus du nez et ses
  bandes, les parois et arceaux du premier rang, le rail qui file devant.
  C'est la vue la plus importante : les bandes du nez doivent être nettes.
- **Vue de poursuite** (8 m derrière, 3 m au-dessus) : les dos de sièges,
  les appuie-têtes, l'arrière des cuves, le rail, les traverses.
- **Vitrine** : la même mise en scène que la photo (sol noir brillant, mur
  blanc, tronçon de rail), pour comparer à la référence.

## Le contrat avec le code du manège

`src/train/spec.js` en est la source unique ; le modèle et la physique lisent
les mêmes nombres.

- Repère du wagon : **y vers le haut**, le wagon avance vers **+z**, origine
  sur l'axe des rails (entre les deux tubes, à hauteur de leur centre).
- Le wagon est posé sur la voie par ses **deux bogies** (`frontBogieZ`,
  `rearBogieZ`) : on cherche ces deux points sur la courbe du rail, la caisse
  suit la corde entre les deux.
- Les roues sont des nœuds nommés `Bogie{F,R}{L,R}` ; le jeu écrase leur
  rotation à chaque image, donc les roues droites sont construites pour le
  côté droit, **pas des copies en miroir**.
- Matériaux que le jeu cherche par leur nom : `Paint` (livrée calculée dans
  le repère du wagon), `Seat`, `Restraint`.
