# Pièce : le capot (nez), son capotage et sa livrée

Le juge de la manche 11 : « Le capot est un panneau plat avec une bande noire en
travers à l'arrière ; sur le vrai wagon le capotage est creux et montre une grande
ouverture sombre côté cockpit. » « La livrée du capot : le vrai est surtout jaune
vif, barré d'une large bande orange diagonale, avec un logo en relief. »
Référence : `lead_car_nose.jpg` (vue `real_nose`).

Refais le capot, profondeur d'abord : un capotage réellement **creux** (une
ouverture découpée par une opération booléenne EXACT, `material_mode="TRANSFER"`,
dont les parois prennent un matériau sombre, comme `carve()` dans le kit), les
facettes et arêtes du vrai capot, la pointe. Puis la livrée (jaune, bande orange
diagonale, flancs orange, liserés argent) et l'emblème du capot en relief simple.
Fonctions : `TOPN … build_nose`, la partie `top()`/`front()` de `paint_livery`.
