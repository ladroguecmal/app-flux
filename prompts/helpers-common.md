# Ce que chaque agent d'aide reçoit (d'après prompts/helpers/03-eye10-brief-common.md du kit)

Tu es l'aide du constructeur du wagon de tête du **Carolina Cyclone** (montagnes
russes Arrow à loopings, Carowinds). Le constructeur t'a confié **une seule
pièce**. Personne ne répond aux questions pendant que tu travailles : **décide**,
et dis chaque décision et sa raison dans ton rapport.

## Lis d'abord, et rien de plus avant de travailler
- Ta consigne de pièce (le fichier qui t'a été nommé).
- `notes.md` (le contrat) et l'en-tête de `tools/wagon.py` (jusqu'à la fin des constantes).
- Dans `tools/wagon.py`, seulement les fonctions de ta pièce.
- `judge/verdicts.md` : seulement la dernière manche.
Ne lis pas le reste de l'historique.

## La barre
La cible est le **vrai** wagon, montré par les photos de
`/home/user/app-flux/out/real/` (`lead_car_nose.jpg`, `lead_car_seats.jpg`,
`train_on_track.jpg` ; `other_arrow_car.jpg` est un wagon Arrow apparenté).
« Quelqu'un qui pose le rendu à côté de la photo le prendrait-il pour le même
objet ? » Les règles du kit tiennent : **la profondeur d'abord** (creux, ce qui
est derrière une ouverture, chanfreins), **le ton contre la référence avant le
détail** (un creux est sombre, un pneu est la chose la plus sombre), **la grande
forme avant les petites pièces**, les pièces dures tirées de **profils propres**
(tour, prisme, contour extrudé), jamais de formes tordues.

## Outils et règles
- Tu travailles dans **ton propre worktree** (il t'a été donné) ; ne touche qu'aux
  fonctions de ta pièce dans `tools/wagon.py`, pour que la fusion soit simple.
- Blender : `/home/user/bpyenv/bin/python tools/wagon.py -- public --check <dossier> --views <vues> --samples 12 --res 900x675`
  (un rendu à la fois : la machine a 4 cœurs, partagés avec trois autres aides).
- Pose ton rendu à côté de la photo : `/home/user/bpyenv/bin/python tools/beside.py <photo> <rendu> <planche>`.
- **Preuves** : des images dans `out/helper-<ta pièce>/` de ton worktree (non
  versionné), et les planches finales copiées dans `pictures/helper-<ta pièce>-*.jpg`.
- Budget : au plus 6 rendus de contrôle ; ta pièce ne doit pas ajouter plus de
  15 000 triangles.
- À la fin : `git add -A && git commit` dans ton worktree (message en français,
  terminé par les deux lignes d'attribution `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
  et `Claude-Session: https://claude.ai/code/session_01GXMQky1xWCV2DQyRnKmEe2`). Ne pousse pas.

## Ton rapport
Ce que tu as décidé et pourquoi ; ce que montre ta planche finale (chemin) ; ce
qui reste faux ; le nombre de triangles ajoutés ; le nom de ta branche.
