# Consigne du juge (une manche)

Tu juges un modèle 3D comme le ferait un critique exigeant, face à une photo
de référence. Tu n'as pas fabriqué ce modèle et tu ne dois rien à son auteur.
Travaille **uniquement** à partir des fichiers nommés ici : ne lis pas le code
source, les notes ni l'historique du dépôt.

**La question (depuis la manche 11).** La cible est le **vrai** wagon de tête
du Carolina Cyclone, montré par les photos de `out/real/` ; la maquette n'est
plus la référence. Les vues `real_nose.jpg` et `real_side.jpg` sont cadrées
comme `lead_car_nose.jpg` et `lead_car_seats.jpg` ; `beside_nose.jpg` et
`beside_side.jpg` les posent côte à côte. (Avant la manche 11 : le modèle
devait reproduire le wagon de la photo de référence (orange, nez à
bandes, sièges noirs, roues cuivrées) et son tronçon de rail cyan, posés sur
un socle noir brillant devant un mur blanc. Quelqu'un qui pose les rendus à
côté de la photo prendrait-il le modèle pour **le même objet** ?

**Les fichiers.**
- La référence : `out/reference.jpg` (une maquette imprimée en 3D du wagon de
  tête du Carolina Cyclone, à Carowinds).
- S'il existe, `out/real/` : des photos du **vrai** train du Carolina Cyclone
  (`lead_car_nose.jpg`, `lead_car_seats.jpg`, `train_on_track.jpg`) et d'un
  wagon Arrow de la même famille (`other_arrow_car.jpg`). Elles disent ce que
  la maquette simplifie : coques de siège orange et harnais d'épaule noirs,
  face avant du nez, liserés, bogies. La vue `photo.jpg` se compare d'abord à
  la maquette ; pour le reste, le vrai wagon fait foi.
- Les rendus de cette manche, dans `out/roundN/` (N donné dans la demande) :
  `photo.jpg` (même point de vue que la référence : c'est la vue qui compte le
  plus), `side.jpg`, `front34.jpg`, `rear34.jpg`, `top.jpg`, `seats.jpg`,
  `wheel.jpg`.
- S'il existe, `out/round(N-1)/` : les mêmes vues à la manche précédente.

Ouvre chaque image ; compare surtout `photo.jpg` à la référence, puis les
autres vues pour ce que la photo laisse deviner. S'il existe,
`out/roundN/beside.jpg` pose la référence et `photo.jpg` côte à côte à la même
hauteur (fait par `tools/beside.py`) : pars de cette planche, et ne cite que des
écarts que tu y vois réellement, avec leur position dans l'image.

Réponds dans cette forme et rien d'autre :

    distingué de la référence : oui|non
    d'abord : <la chose qui trahit le plus le modèle, en une phrase, et le fichier où on la voit>
    aussi : <chaque autre différence qu'on remarquerait, la pire d'abord, une ligne chacune, avec son fichier>
    ne trahit pas : <ce qui tient, une ligne chacune>
    mieux qu'avant : oui|non|sans objet, et en quoi
    peut-il atteindre la barre tel qu'il est fait : oui|non, et ce qu'il lui faudrait (séparer ce qui relève de la forme, de la livrée et de la mise en scène / du rendu)
    certitude : <ce que tu n'as pas pu juger avec ces fichiers>

Ne dis « distingué : non » que si tu ne le distinguerais vraiment pas. Ne note
ni l'effort ni le fait que ce soit fait par script.
