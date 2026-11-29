#!/bin/sh
# Construit le wagon depuis rien et rend les vues de contrôle.
#   sh tools/build.sh                -> public/wagon.glb + public/wagon_livery.png + out/check/*.jpg
#   VIEWS=photo sh tools/build.sh    -> une seule vue
#   GREY=1 sh tools/build.sh         -> argile : la forme seule
# Il faut Blender 5.x (BLENDER=/chemin/vers/blender) ou un Python avec le module bpy (PYTHON=...).
here=$(cd "$(dirname "$0")/.." && pwd)
extra=""
[ -n "$VIEWS" ] && extra="$extra --views $VIEWS"
[ -n "$GREY" ] && extra="$extra --grey"
[ -n "$SAMPLES" ] && extra="$extra --samples $SAMPLES"
if [ -n "$BLENDER" ]; then
  exec "$BLENDER" -b --python "$here/tools/wagon.py" -- "$here/public" --check "$here/out/check" $extra
fi
exec "${PYTHON:-python3}" "$here/tools/wagon.py" -- "$here/public" --check "$here/out/check" $extra
