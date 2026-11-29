# Pièce : les bogies, les roues, et le lettrage

Le juge de la manche 11 : « Les vraies roues ont un bandage noir et un moyeu
argent, et le bogie est un carter noir marqué « NOT A STEP », posé sous la caisse
derrière le nez. » Références : `lead_car_nose.jpg`, `lead_car_seats.jpg`,
`other_arrow_car.jpg` (le bogie Arrow vu de près).

1. Les bogies : le carter noir du vrai train (sa forme, sa place), les roues en
   tandem (profil du bandage au tour, moyeu), les roues de guidage et
   anti-soulèvement. Fonctions : `wheel_object`, `build_bogie`, `build_coupler`.
2. Le lettrage, comme `render_masks()` du kit mais sans moteur de rendu (EEVEE
   et Workbench ne tournent pas ici) : le texte avec la police de Blender
   (`bpy.ops.object.text_add`, converti en maillage), ses triangles tracés dans
   un masque numpy, puis tamponné dans la livrée ou sur une petite plaque à UV.
   À écrire : « NOT A STEP » sur le carter (blanc), « 1L » « 2L » « 1R » « 2R »
   sur les flancs sous chaque place (jaune), comme sur les photos.
