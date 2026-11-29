"""Pose un rendu à côté de la référence, à la même hauteur, pour le juge.

    python tools/beside.py out/reference.jpg out/round7/photo.jpg out/round7/beside.jpg
"""
import sys

from PIL import Image, ImageDraw

ref_path, render_path, out_path = sys.argv[1:4]
H = 900
ref = Image.open(ref_path).convert("RGB")
ren = Image.open(render_path).convert("RGB")
ref = ref.resize((int(ref.width * H / ref.height), H))
ren = ren.resize((int(ren.width * H / ren.height), H))
sheet = Image.new("RGB", (ref.width + ren.width + 12, H + 40), (255, 255, 255))
sheet.paste(ref, (0, 40))
sheet.paste(ren, (ref.width + 12, 40))
d = ImageDraw.Draw(sheet)
d.text((10, 12), "REFERENCE", fill=(0, 0, 0))
d.text((ref.width + 22, 12), "RENDU", fill=(0, 0, 0))
sheet.save(out_path, quality=90)
