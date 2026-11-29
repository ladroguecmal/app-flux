# Wagon Flux

Le wagon de tête du train du **Carolina Cyclone** (montagnes russes Arrow à
loopings, Carowinds), et un tronçon de son rail, **générés entièrement par un
script Blender** : aucun modèle téléchargé, aucun maillage produit par IA,
aucune modélisation à la main.

La méthode est celle de l'article *« How Claude built a 3D GT race car in 3,809
lines of Python »* et de son kit
[gt-car-from-scratch](https://github.com/satyam-fp/gt-car-from-scratch),
appliquée à un autre objet :

1. **Des mots avant la géométrie** : `notes.md` (proportions en mètres, les 12
   choses qui font reconnaître ce wagon, ce que voit la caméra, le contrat).
2. **Un seul script** (`tools/wagon.py`) que Blender exécute sans fenêtre :
   courbes 1-D lissées le long du wagon, une section par station, passage de
   roue dans la grille ; pièces dures tirées de profils propres (tour,
   prisme, contour extrudé) ; une pièce par couleur, comme une impression en
   PLA ; livrée peinte en numpy dans les mètres du wagon.
3. **Un juge qui ne l'a pas construit** : il ne reçoit que les rendus et les
   photos de référence, et répond dans une forme fixe (`judge/brief.md`). Ses
   verdicts sont dans `judge/verdicts.md`.
4. **Quand le juge dit « non tel qu'il est fait », on change de manière**
   (manche 2 : le nez lissé sous subdivision est devenu un capot à facettes).

`pictures/` montre l'évolution, manche par manche, de la vue comparée à la photo
de référence. Depuis la manche 8, `tools/beside.py` pose chaque rendu à côté de
la référence (la planche que reçoit le juge), comme le `beside.sh` du kit.

## Construire le wagon

```sh
npm run wagon          # public/wagon.glb, public/wagon_livery.png, out/check/*.jpg (~3 min)
VIEWS=photo npm run wagon
GREY=1 npm run wagon   # argile : la forme seule
```

Il faut Blender 5.x (`BLENDER=/chemin/vers/blender`) ou un Python avec le
module `bpy` (`PYTHON=/chemin/vers/python`, par exemple
`uv pip install bpy==5.3.0 numpy` dans un Python 3.13).

## Le voir

```sh
npm install
npm run dev            # visionneuse three.js de public/wagon.glb
```

Les photos de référence (la maquette et le vrai train) ne sont pas dans le
dépôt.
