"""Le wagon de tête d'une montagne russe, et son tronçon de rail, depuis rien.

Un seul script que Blender exécute sans fenêtre :

    python tools/wagon.py -- public --check out/check            (bpy installé comme module)
    blender -b --python tools/wagon.py -- public --check out/check

Il écrit `public/wagon.glb` (le wagon et le tronçon de rail), la livrée peinte
pixel par pixel (`public/wagon_livery.png`) et, avec --check, des rendus de
contrôle aux vues de `VIEW`. Options :

    --views photo,side     ne rendre que ces vues
    --samples 64           échantillons Cycles par pixel
    --res 1200x900         taille des rendus
    --grey                 argile : la forme seule, sans livrée

Méthode (d'après « How Claude built a 3D GT race car in 3,809 lines of
Python » et son kit gt-car-from-scratch) : des courbes 1-D le long du wagon,
une demi-section par station ; le passage de roue fait partie de la grille ;
les pièces dures viennent de profils propres (tour, prisme, contour extrudé) ;
la livrée est peinte en numpy dans les mètres du wagon, sur des UV que le
script projette lui-même ; un juge qui n'a pas construit le wagon compare les
rendus à la photo (judge/).

Manche 2 : le juge a dit du nez « une coque bombée et lisse en savonnette »,
la référence étant « un bloc à facettes nettes ». La manière a changé : plus
de subdivision ; le nez est fait de facettes (flanc droit, chanfrein, dessus
bombé) aux arêtes vives, et chaque couleur est une pièce, comme une
impression en PLA de plusieurs filaments.

LE CONTRAT (lu par la visionneuse ; voir notes.md)
- Repère Blender : z vers le haut, le wagon avance vers +y, x en travers.
  Origine : sur l'axe de la voie, à la hauteur de l'axe des deux tubes ; la
  racine « Wagon » est abaissée de BODY_DROP (ses bogies remontés d'autant).
  Exporté en glTF y vers le haut (le nez vers -z du glTF).
- Nœud racine « Wagon » ; bogies « BogieFL », « BogieFR », « BogieRL »,
  « BogieRR » ; chaque roue est un objet à part (les roues de droite sont
  construites pour la droite, pas copiées en miroir) dont la rotation autour
  de x peut être écrasée par le programme qui l'affiche.
- Racine « Track » pour le tronçon de rail ; le socle est à z = BASE_Z.
- Matériaux cherchés par leur nom : Paint (livrée), Shell (orange uni),
  Yellow, Skirt, Seat, Restraint, Track.
"""

import math
import os
import sys
import time
from math import cos, pi, sin
from math import radians as rad

import bpy  # en premier : en module Python, bpy fournit bmesh et mathutils
import bmesh  # noqa: E402
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS and not ARGS[0].startswith("--") else "public"


def opt(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS and ARGS.index(name) + 1 < len(ARGS) else default


CHECK = opt("--check")
VIEWS = opt("--views")
GREY = "--grey" in ARGS
SAMPLES = int(opt("--samples", 64))
RES = tuple(int(v) for v in opt("--res", "1200x900").split("x"))


def log(*a):
    print(f"[wagon {time.time() - T0:6.1f}s]", *a, flush=True)


# ---------------------------------------------------------------------------
# Le contrat : mesures (m), lues sur la photo de référence (voir notes.md).
# Hauteurs relevées sur le flanc, du bas de jupe (0) au haut de paroi (1) :
# châssis noir 0–0,16 (en retrait), barre jaune 0,16–0,34 (en retrait), liseré,
# bandeau orange 0,34–0,52 (en saillie), liseré, paroi jusqu'à 1 ; fond
# d'échancrure avant juste au-dessus du liseré haut, arrière vers 0,73.

RAIL_GAUGE = 1.40          # entre axes des deux tubes : les roues affleurent le flanc
RAIL_R = 0.08
BASE_Z = -0.36             # dessus du socle noir : le rail est une échelle basse
SPINE_Z = BASE_Z + 0.115   # le tube central, au ras des pavés
SPINE_R = 0.07

HALF_W = 0.76
REAR_Y = -1.30
TUB_FRONT = 0.30           # la cuve s'arrête ici, le nez commence
NOSE_TIP = 1.85
SKIRT_Z = 0.40             # bas du châssis noir
FLOOR_Z = 0.545            # haut du châssis, bas de la barre jaune, plancher
YELLOW_TOP = 0.72          # la barre jaune (en retrait) : FLOOR_Z → YELLOW_TOP ; liseré bas
PIN_Z = 0.91               # le bandeau orange en saillie : YELLOW_TOP → PIN_Z ; liseré haut
WALL_TOP = 1.14             # vrai train : parois basses, les coques de siège dépassent largement
MID_TOP = 1.12             # la paroi entre les deux rangées
NOTCH_F = 0.97             # fond de l'échancrure avant (rangée 1), juste au-dessus du liseré
NOTCH_R = 1.0              # fond de l'échancrure arrière (rangée 2)
PROUD = 0.012              # saillie du bandeau ; la barre jaune est en retrait de 8 mm
HOOD_TOP = 1.42            # le dessus du capot contre la cuve
WALL_T = 0.07
ROWS = (-0.40, -1.15)      # le dossier de chaque rangée (y)
SEAT_X = (-0.33, 0.33)

BODY_DROP = 0.12           # la caisse posée bas : le châssis juste au-dessus des tubes (racine abaissée d'autant)
BOGIE_F = 0.62
BOGIE_R = -0.98            # le bogie arrière dépasse derrière la cuve, avec l'attelage
WHEEL_R = 0.15             # petites roues rentrées sous la sangle (juge, manche 6)
WHEEL_W = 0.07
WHEEL_PITCH = 2 * 0.15 + 0.012   # les deux roues presque jointives
ARCH = dict(y=BOGIE_F, z=0.27, R=0.37)   # le passage de roue avant dans le flanc du nez
THETAS = (12, 24, 36, 48, 60, 72, 84, 96, 108, 120, 132, 144, 156, 168)
# ---------------------------------------------------------------------------
# Petits outils.

def curve(keys, soft=0.1):
    """Une fonction lisse par les clés : segments droits, arrondis sur `soft` m
    (fenêtre de Hann)."""
    keys = sorted(keys)
    xs = np.array([k[0] for k in keys])
    vs = np.array([k[1] for k in keys])
    grid = np.linspace(xs[0] - 1.0, xs[-1] + 1.0, 4001)
    lin = np.interp(grid, xs, vs)
    n = max(3, int(soft / (grid[1] - grid[0])) | 1)
    ker = np.hanning(n + 2)[1:-1]
    ker /= ker.sum()
    sm = np.convolve(np.pad(lin, (n, n), mode="edge"), ker, mode="same")[n:-n]
    return lambda y: float(np.interp(y, grid, sm))


def lerp(a, b, t):
    return a + (b - a) * t


MATS = {}


def material(name, colour=(0.5, 0.5, 0.5), rough=0.5, metal=0.0, coat=0.0, image=None, spec=0.5, layers=False):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    if image is not None:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = image
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if layers:
        # les stries d'une impression : de fines couches horizontales (un relief, ignoré par le glTF)
        nt = m.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 2 * pi / 0.004
        sine = nt.nodes.new("ShaderNodeMath")
        sine.operation = "SINE"
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.35
        bump.inputs["Distance"].default_value = 0.0004
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        nt.links.new(sep.outputs["Z"], mul.inputs[0])
        nt.links.new(mul.outputs[0], sine.inputs[0])
        nt.links.new(sine.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    MATS[name] = m
    return m


def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hexcol(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lin(h):
    return tuple(float(v) for v in srgb_to_lin(hexcol(h)))


OBJECTS = []


def new_object(name, bm, mats, parent=None, smooth=True, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    OBJECTS.append(o)
    return o


def apply_modifiers(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear()
    o.data = me
    me.name = o.name
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return o


def bevel(o, width, segments=3, angle=30):
    """Arêtes arrondies : rien n'est une boîte nette."""
    mod = o.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = rad(angle)
    mod.harden_normals = False
    return apply_modifiers(o)


def sharp(o, angle=40):
    """Ombrage lisse qui garde dures les arêtes plus vives que `angle`."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    lim = rad(angle)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > lim:
            e.smooth = False
    bm.to_mesh(o.data)
    bm.free()
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return o


def prism(bm, a, b, mat=0, caps=True):
    A = [bm.verts.new(p) for p in a]
    B = [bm.verts.new(p) for p in b]
    n = len(A)
    for k in range(n):
        bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k])).material_index = mat
    if caps:
        bm.faces.new(A[::-1]).material_index = mat
        bm.faces.new(B).material_index = mat
    return A, B


def plate_x(bm, outline, x0, x1, mat=0):
    """Un contour en (y, z), extrudé entre deux x."""
    return prism(bm, [(x0, y, z) for y, z in outline], [(x1, y, z) for y, z in outline], mat)


def plate_y(bm, outline, y0, y1, mat=0, m=None):
    """Un contour en (x, z), extrudé entre deux y (puis transformé par m)."""
    a = [Vector((x, y0, z)) for x, z in outline]
    b = [Vector((x, y1, z)) for x, z in outline]
    if m is not None:
        a = [m @ p for p in a]
        b = [m @ p for p in b]
    return prism(bm, a, b, mat)


def box(bm, lo, hi, mat=0, m=None):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    return plate_y(bm, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, mat, m)


def rounded(x0, x1, z0, z1, r, n=5, rb=None):
    """Contour d'un rectangle arrondi (r en haut, rb en bas)."""
    rb = r if rb is None else rb
    pts = []
    for cx, cz, a0, rr in ((x1 - r, z1 - r, 0, r), (x0 + r, z1 - r, 90, r), (x0 + rb, z0 + rb, 180, rb), (x1 - rb, z0 + rb, 270, rb)):
        for k in range(n + 1):
            a = rad(a0 + 90 * k / n)
            pts.append((cx + rr * cos(a), cz + rr * sin(a)))
    return pts


def lathe(bm, prof, n=48, mat=0):
    """Tourne un profil (le long de l'axe x, rayon) autour de l'axe x."""
    rings = []
    for k in range(n):
        a = 2 * pi * k / n
        rings.append([bm.verts.new((ax, r * cos(a), r * sin(a))) for ax, r in prof])
    for k in range(n):
        A, B = rings[k], rings[(k + 1) % n]
        for j in range(len(prof) - 1):
            bm.faces.new((A[j], A[j + 1], B[j + 1], B[j])).material_index = mat
    return rings


def tube(bm, pts, r, n=10, mat=0, caps=True):
    """Un tube rond le long d'une polyligne (repère transporté, sans vrille)."""
    pts = [Vector(p) for p in pts]
    d0 = (pts[1] - pts[0]).normalized()
    u = d0.cross(Vector((0, 0, 1)))
    if u.length < 1e-3:
        u = d0.cross(Vector((1, 0, 0)))
    u.normalize()
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        rings.append([bm.verts.new(p + (u * cos(2 * pi * k / n) + w * sin(2 * pi * k / n)) * r) for k in range(n)])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((A[k], A[(k + 1) % n], B[(k + 1) % n], B[k])).material_index = mat
    if caps:
        bm.faces.new(rings[0][::-1]).material_index = mat
        bm.faces.new(rings[-1]).material_index = mat


def fillet(pts, r, n=6):
    """Une polyligne aux coins arrondis de rayon r (pour les tubes d'arceau)."""
    P = [Vector(p) for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]
        u = (a - b).normalized()
        v = (c - b).normalized()
        ang = u.angle(v)
        if ang < 1e-3 or abs(ang - pi) < 1e-3:
            out.append(b)
            continue
        t = min(r / math.tan(ang / 2), (a - b).length * 0.45, (c - b).length * 0.45)
        p0 = b + u * t
        p1 = b + v * t
        for k in range(n + 1):
            s = k / n
            out.append((1 - s) ** 2 * p0 + 2 * (1 - s) * s * b + s * s * p1)
    out.append(P[-1])
    return out

# ---------------------------------------------------------------------------
# Le nez, fait de facettes : flanc droit, chanfrein qui s'élargit vers
# l'avant (le pli en diagonale de la photo), dessus légèrement bombé. Les
# courbes le long du wagon donnent les hauteurs ; aucune subdivision.

# Manche 3 : « une surface réglée presque droite qui descend doucement, avec
# un léger bombé transversal ; le bord avant large, une lèvre étroite rabattue
# vers le bas, avec une épaisseur visible ».
TOPN = curve([(0.30, HOOD_TOP), (0.5, HOOD_TOP - 0.02), (1.0, 1.17), (1.5, 0.95), (1.85, 0.77)], 0.3)   # haut à l'arrière, pointe abaissée
LOWN = curve([(0.30, SKIRT_Z), (0.95, 0.55), (1.40, 0.65), (1.85, 0.71)], 0.25)   # face avant de 10 cm : ni lame ni bloc
HWN = curve([(0.30, HALF_W), (1.85, HALF_W)], 0.3)   # largeur constante, dans le prolongement des flancs
CHAMF = curve([(0.30, 0.0), (0.55, 0.02), (1.85, 0.13)], 0.15)
CROWN = 0.025              # le dessus : deux pans qui se rejoignent sur une crête centrale


def tn(y):
    return min(1.0, max(0.0, (y - TUB_FRONT) / (NOSE_TIP - TUB_FRONT)))


def crease_z(y):
    """Le pli du flanc : part de l'angle haut arrière, finit au bec avant."""
    return lerp(HOOD_TOP - 0.03, LOWN(NOSE_TIP) + 0.016, tn(y))


def edge_z(y):
    """L'arête extérieure du dessus : un peu plus basse que l'axe, et
    tombante aux coins avant (le bec)."""
    return TOPN(y) - 0.004   # bord avant droit : les coins ne remontent ni ne tombent


def pin_z(y):
    """Le liseré : à hauteur fixe sur la cuve, il descend le long du nez
    jusqu'au coin bas du bec."""
    return lerp(PIN_Z, LOWN(NOSE_TIP) + 0.01, tn(y) ** 1.3)


def nose_section(y):
    hw = HWN(y)
    lo = LOWN(y)
    cw = CHAMF(y)
    zc = crease_z(y)
    te = edge_z(y)
    zt = TOPN(y) + CROWN
    pts = [
        (0.0, lo),
        (hw - 0.40, lo),
        (hw - 0.36, lo),
        (hw - 0.02, lo),
        (hw + 0.006, lo + 0.004),      # à peine un rebord en bas du flanc
        (hw + 0.002, lo + 0.05),
        (hw, zc),
        (hw - cw, te),
    ]
    for s in (0.35, 0.7, 0.93):   # pans presque plans, crête vive au centre
        pts.append(((hw - cw) * (1 - s), te + (zt - te) * (s + 0.06 * sin(s * pi))))
    pts.append((0.0, zt))
    # Le passage de roue : les points bas du flanc suivent le cercle.
    dy = y - ARCH["y"]
    if abs(dy) < ARCH["R"]:
        az = ARCH["z"] + math.sqrt(ARCH["R"] ** 2 - dy * dy)
        for i, lift in ((2, 0.0), (3, 0.004), (4, 0.012), (5, 0.06)):
            x, z = pts[i]
            pts[i] = (x, min(max(z, az + lift), zc - 0.03 - (5 - i) * 0.01))
    return pts


def nose_stations():
    ys = [TUB_FRONT]
    y = TUB_FRONT
    while y < NOSE_TIP - 0.05:
        y += 0.045
        ys.append(y)
    ys.append(NOSE_TIP)
    for th in THETAS:
        ys.append(ARCH["y"] - ARCH["R"] * cos(rad(th)))
    ys = sorted(v for v in ys if TUB_FRONT <= v <= NOSE_TIP)
    out = []
    for v in ys:
        if not out or v - out[-1] > 0.012:
            out.append(v)
    if out[-1] != NOSE_TIP:
        out[-1] = NOSE_TIP
    return out


def build_nose(mats):
    bm = bmesh.new()
    rows = []
    for y in nose_stations():
        rows.append([bm.verts.new((x, y, z)) for x, z in nose_section(y)])
    n = len(rows[0])
    for A, B in zip(rows, rows[1:]):
        for j in range(n - 1):
            bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
    for row, flip in ((rows[0], True), (rows[-1], False)):
        f = bm.faces.new(row[::-1] if flip else row[:])
        bmesh.ops.triangulate(bm, faces=[f], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis="X", merge_dist=1e-5)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    o = new_object("Nose", bm, mats)
    bevel(o, 0.0025, 1, 25)     # l'arête d'une pièce imprimée : vive, à peine cassée
    # vrai train : l'arrière du capot s'ouvre en un capotage sombre au-dessus des jambes du premier rang
    bm = bmesh.new()
    opening = [(x, z) for x, z in nose_section(TUB_FRONT) if z > WALL_TOP - 0.2]
    opening = [(x * 0.86, z - 0.035) for x, z in opening if x > 0.02 and z > WALL_TOP - 0.06]
    half = sorted(opening)
    if len(half) >= 2:
        outline = [(-x, z) for x, z in half[::-1]] + [(x, z) for x, z in half] + [(half[-1][0], WALL_TOP - 0.04), (-half[-1][0], WALL_TOP - 0.04)]
        outline = [p for p in outline]
        plate_y(bm, [(x, max(z, WALL_TOP - 0.04)) for x, z in outline], TUB_FRONT - 0.004, TUB_FRONT + 0.25)
        cowl = new_object("Cowl", bm, [material("CowlDark", lin("#141416"), 0.7)])
        del cowl
    sharp(o, 9)                 # ombrage plat par facette
    return o


# ---------------------------------------------------------------------------
# La cuve : des parois tirées de leur contour (y, z), échancrées en escalier
# (encoche à pans coupés pour la rangée 2, U profond pour la rangée 1).

def wall_outline():
    return [
        (REAR_Y, FLOOR_Z), (TUB_FRONT, FLOOR_Z), (TUB_FRONT, HOOD_TOP - 0.03), (0.245, HOOD_TOP - 0.03),
        (0.20, NOTCH_F), (0.02, NOTCH_F),          # échancrure avant : fond plat, pan avant court
        (-0.22, MID_TOP), (-0.47, MID_TOP),       # pan arrière long, puis la paroi entre les rangées
        (-0.54, NOTCH_R), (-0.83, NOTCH_R),       # échancrure arrière à pans coupés
        (-0.90, WALL_TOP), (REAR_Y + 0.03, WALL_TOP),
        (REAR_Y, WALL_TOP - 0.03),                # coin arrière presque vif
    ]


def build_tub(paint, shell, yellow, dark, interior):
    bm = bmesh.new()
    outline = wall_outline()
    for s in (-1, 1):
        plate_x(bm, [(y, max(z, PIN_Z)) for y, z in outline], s * (HALF_W - WALL_T), s * HALF_W)
    o = new_object("TubWalls", bm, [paint, interior])
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bm.to_mesh(o.data)
    bm.free()
    bevel(o, 0.0025, 1, 25)
    # paroi arrière, au profil du coin chanfreiné
    bm = bmesh.new()
    t = WALL_T
    rear_outline = [(REAR_Y, FLOOR_Z), (REAR_Y + t, FLOOR_Z), (REAR_Y + t, WALL_TOP), (REAR_Y + 0.03, WALL_TOP), (REAR_Y, WALL_TOP - 0.03)]
    # entre les deux flancs, pas par-dessus : sinon deux faces se superposent au coin
    a = [(-HALF_W + WALL_T - 0.002, y, z) for y, z in rear_outline]
    b = [(HALF_W - WALL_T + 0.002, y, z) for y, z in rear_outline]
    prism(bm, a, b)
    rear = new_object("TubRear", bm, [paint, interior])
    bevel(rear, 0.0025, 1, 25)
    # Le flanc en trois étages réels : bandeau orange en saillie entre deux
    # liserés, barre jaune en retrait (bout avant arrondi), châssis noir plus en retrait.
    bm = bmesh.new()
    for s in (-1, 1):
        plate_x(bm, [(REAR_Y, YELLOW_TOP), (TUB_FRONT, YELLOW_TOP), (TUB_FRONT, PIN_Z), (REAR_Y, PIN_Z)], s * (HALF_W - WALL_T), s * (HALF_W + PROUD))
    band = new_object("Band", bm, [shell])
    bevel(band, 0.002, 1, 25)
    bm = bmesh.new()
    for s in (-1, 1):
        for z in (YELLOW_TOP, PIN_Z):
            box(bm, (min(s * (HALF_W - 0.01), s * (HALF_W + PROUD + 0.002)), REAR_Y, z - 0.004), (max(s * (HALF_W - 0.01), s * (HALF_W + PROUD + 0.002)), TUB_FRONT, z + 0.004))
    pins = new_object("Pinstripes", bm, [material("Pin", lin(COLOURS["pin"]), 0.25, 0.8)])   # liserés argentés
    bm = bmesh.new()
    r = 0.15
    yb = [(REAR_Y + 0.005, FLOOR_Z), (0.27, FLOOR_Z)]
    yb += [(0.27 - r + r * cos(rad(a)), YELLOW_TOP - r + r * sin(rad(a))) for a in range(0, 91, 10)]
    yb += [(REAR_Y + 0.005, YELLOW_TOP)]
    for s in (-1, 1):
        plate_x(bm, yb, s * (HALF_W - WALL_T), s * (HALF_W + PROUD))   # affleurant : une seule coque
    ybar = new_object("YellowBar", bm, [yellow])
    bevel(ybar, 0.01, 2, 25)
    bm = bmesh.new()
    box(bm, (-HALF_W + 0.025, REAR_Y + 0.01, SKIRT_Z), (HALF_W - 0.025, TUB_FRONT - 0.005, FLOOR_Z))   # bande noire bien visible
    skirt = new_object("Skirt", bm, [dark])
    bevel(skirt, 0.004, 1, 25)
    # plancher
    bm = bmesh.new()
    box(bm, (-HALF_W + WALL_T, REAR_Y + WALL_T, FLOOR_Z), (HALF_W - WALL_T, TUB_FRONT, FLOOR_Z + 0.03))
    floor = new_object("Floor", bm, [interior])
    # Les faces tournées vers l'intérieur de la cuve : rouge-orangé foncé, comme sur la photo.
    for ob in (o, rear):
        for p in ob.data.polygons:
            c = p.center
            inward = abs(c.x) > 0.5 and p.normal.x * (1 if c.x > 0 else -1) < -0.5
            front_in = ob is rear and p.normal.y > 0.5
            p.material_index = 1 if (inward or front_in) else 0
        sharp(ob, 25)
    return [o, rear, band, pins, ybar, skirt, floor]


# ---------------------------------------------------------------------------
# Lancer de rayons sur la caisse : ce qui se pose dessus y colle.

class Surface:
    def __init__(self, objs):
        verts = []
        polys = []
        for o in objs:
            base = len(verts)
            mw = o.matrix_world
            verts += [mw @ v.co for v in o.data.vertices]
            polys += [[base + i for i in p.vertices] for p in o.data.polygons]
        self.tree = BVHTree.FromPolygons(verts, polys)

    def hit(self, origin, direction):
        loc, nrm, _, _ = self.tree.ray_cast(Vector(origin), Vector(direction).normalized())
        return loc, nrm


# ---------------------------------------------------------------------------
# Sièges : dossier noir rectangulaire, coiffé d'un chapeau orange ; assise
# noire sur un socle orange. Harnais : deux bras noirs en L et des poignées.

TILT = rad(8)


def seat_frame(sx, yb):
    """Repère du dossier : pivote vers l'arrière autour de son pied."""
    return Matrix.Translation((sx, yb, 0.62)) @ Matrix.Rotation(TILT, 4, "X") @ Matrix.Translation((0, 0, -0.62))


def thick_path(path, w):
    """Une bande de largeur w le long d'une polyligne (y, z) : son contour."""
    P = [Vector((0, y, z)) for y, z in path]
    left, right = [], []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = Vector((0, -d.z, d.y))
        left.append(p + nrm * w / 2)
        right.append(p - nrm * w / 2)
    pts = left + right[::-1]
    return [(v.y, v.z) for v in pts]


def build_seats(shell, seat, restraint, interior):
    bm_i = bmesh.new()
    bm_o = bmesh.new()
    bm_b = bmesh.new()
    bm_r = bmesh.new()
    for yb in ROWS:
        for sx in SEAT_X:
            m = seat_frame(sx, yb)
            # Vrai wagon (photos du Carolina Cyclone) : une coque orange, et devant elle le gros
            # rembourrage noir du harnais d'épaule ; vu de l'avant, le noir domine, coiffé d'orange.
            # mesuré sur la planche côte à côte : les sièges dépassent de la paroi d'environ 0,4 × la paroi
            # vrai train : une coque orange haute, à oreilles d'appui-tête, visible de face autour du harnais
            plate_y(bm_o, rounded(-0.215, 0.215, 0.62, 1.36, 0.08, 5), -0.05, 0.03, m=m)          # coque basse
            plate_y(bm_b, rounded(-0.19, 0.19, 1.1, 1.46, 0.14, 7, 0.02), -0.06, 0.16, m=m)   # harnais en fer à cheval : coiffe l'appui-tête
            for s in (-1, 1):
                plate_y(bm_b, rounded(s * 0.17 - 0.025, s * 0.17 + 0.025, 0.66, 1.0, 0.02, 3), 0.05, 0.17, m=m)
            box(bm_b, (sx - 0.17, yb + 0.1, 0.63), (sx + 0.17, yb + 0.5, 0.71))                   # assise
            box(bm_i, (sx - 0.22, yb + 0.06, FLOOR_Z + 0.02), (sx + 0.22, yb + 0.5, 0.63))          # socle
            # harnais : un arceau en U renversé, détaché du dossier (un vide entre les deux) :
            # deux montants plats qui partent du haut du dossier, avancent, puis descendent
            arm = thick_path([(p.y, p.z) for p in fillet([(0, 0.1, 1.38), (0, 0.22, 1.32), (0, 0.27, 1.05), (0, 0.3, 0.84)], 0.07)], 0.12)   # bras rembourrés
            for s in (-1, 1):
                x = sx + s * 0.185
                plate_x(bm_r, [(yb + a, b) for a, b in arm], x - 0.026, x + 0.026)
                # poignée en fil, de chaque côté, qui dépasse au-dessus de la paroi
                xo = x + s * 0.03
                continue
                tube(bm_r, fillet([(xo, yb + 0.06, 1.33), (xo + s * reach, yb + 0.06, 1.33), (xo + s * reach, yb + 0.28, 1.33), (xo, yb + 0.28, 1.33)], 0.025), 0.016, 8)   # cadre horizontal
            box(bm_r, (sx - 0.23, yb + 0.28, 0.8), (sx + 0.23, yb + 0.4, 0.89))                     # barre ventrale
    o = new_object("SeatCaps", bm_o, [shell])
    bevel(o, 0.004, 1, 25)
    i = new_object("SeatBases", bm_i, [interior])
    bevel(i, 0.004, 1, 25)
    b = new_object("Seats", bm_b, [seat])
    bevel(b, 0.01, 2, 25)
    r = new_object("Restraints", bm_r, [restraint])
    bevel(r, 0.006, 1, 25)
    for ob in (o, i, b, r):
        sharp(ob, 35)
    return [o, i, b, r]


# ---------------------------------------------------------------------------
# Roues (vrai train) : bandage noir épais au profil arrondi, tiré au tour ;
# moyeu argent à face plate, en retrait du flanc du bandage (un anneau d'ombre),
# cinq nervures fines ; chapeau d'axe au centre.

WHEEL_WIDE = 0.09   # le vrai bandage est large : sa face extérieure affleure le flanc


def wheel_object(name, side, mats, scale=1.0, n=40):
    R = WHEEL_R * scale
    q = scale
    h = WHEEL_WIDE * scale / 2
    tire, disc, hub = mats
    bm = bmesh.new()
    ri = R - 0.03 * q                 # le bandage noir : 3 cm d'épaisseur
    c = 0.014 * q                     # l'arrondi des épaules du bandage
    prof = [(-h + 0.004 * q, ri), (-h, ri + 0.004 * q), (-h, R - c)]
    prof += [(-h + c - c * cos(rad(a)), R - c + c * sin(rad(a))) for a in (30, 60)]
    prof += [(-h + c, R), (h - c, R)]
    prof += [(h - c + c * sin(rad(a)), R - c + c * cos(rad(a))) for a in (30, 60)]
    prof += [(h, R - c), (h, ri + 0.004 * q), (h - 0.004 * q, ri)]
    lathe(bm, prof, n, 0)
    # la face du moyeu, en retrait de 7 mm : plate, fermée ; le dos fermé aussi
    rec = h - 0.007 * q
    lathe(bm, [(h - 0.004 * q, ri), (rec, ri), (rec, 0.0)], n, 1)
    lathe(bm, [(-h + 0.004 * q, 0.0), (-h + 0.004 * q, ri)], max(12, n // 2), 1)
    # cinq nervures plates qui partent du chapeau
    for k in range(5):
        rot = Matrix.Rotation(k * 2 * pi / 5 + pi / 10, 4, "X")
        u0, u1, wd = 0.03 * q, ri - 0.006 * q, 0.006 * q
        poly = [(-wd, u0), (wd, u0), (wd, u1), (-wd, u1)]
        prism(bm, [rot @ Vector((rec - 0.002 * q, a, b)) for a, b in poly],
              [rot @ Vector((rec + 0.003 * q, a, b)) for a, b in poly], 1)
    # le chapeau d'axe, puis l'écrou
    lathe(bm, [(rec, 0.032 * q), (rec + 0.004 * q, 0.032 * q), (rec + 0.008 * q, 0.024 * q), (rec + 0.008 * q, 0.0)], 20, 2)
    if side < 0:   # construite pour son côté : la face extérieure regarde vers -x
        for v in bm.verts:
            v.co.x = -v.co.x
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    o = new_object(name, bm, [tire, disc, hub], recalc=False)
    sharp(o, 40)
    return o


def build_bogie(tag, y, side, root, mats):
    """side = +1 : rail de droite (x > 0). Repère du bogie : sur l'axe du tube.

    Le vrai bogie Arrow : deux roues porteuses en tandem sous un carter noir
    (un garde-boue plat dessus, aux bouts arrondis qui descendent sur les roues,
    marqué « NOT A STEP »), une flasque noire derrière les roues, une roue de
    guidage couchée contre le flanc intérieur du tube, une roue anti-soulèvement
    sous le tube. Le bogie avant (sous le nez) a un carter qui déborde des roues ;
    l'arrière, sous la cuve, reste en dessous de la caisse."""
    s = side
    node = bpy.data.objects.new(f"Bogie{tag}{'R' if s > 0 else 'L'}", None)
    bpy.context.scene.collection.objects.link(node)
    node.parent = root
    node.location = (s * RAIL_GAUGE / 2, y, 0)
    OBJECTS.append(node)
    wm = (mats["copper"], mats["disc"], mats["hub"])
    zc = RAIL_R + WHEEL_R
    xo = s * 0.015                                   # face extérieure des roues au ras du flanc
    yf = WHEEL_PITCH / 2
    for k, dy in enumerate((-yf, yf)):
        w = wheel_object(f"{node.name}_Wheel{k + 1}", s, wm)
        w.parent = node
        w.location = (xo, dy, zc)
    small = 0.42
    ru = WHEEL_R * small
    u = wheel_object(f"{node.name}_Upstop", s, wm, small, 20)
    u.parent = node
    u.location = (0, -0.08, -(RAIL_R + ru))
    g = wheel_object(f"{node.name}_Guide", s, wm, 0.4, 20)   # couchée : son axe est vertical
    g.parent = node
    g.rotation_euler = (0, rad(90), 0)
    g.location = (-s * (RAIL_R + WHEEL_R * 0.4), 0.08, 0)

    bm = bmesh.new()
    rr = WHEEL_R + 0.014
    t = 0.05
    top = zc + rr + t
    # Le garde-boue : un profil (y, z) au-dessus des deux roues, extrudé en x.
    end = 70 if tag == "F" else 90                   # à l'avant, il s'arrête avant le bord du passage de roue
    outer = [(-yf - (rr + t) * sin(rad(a)), zc + (rr + t) * cos(rad(a))) for a in range(end, -1, -10)]
    outer += [(yf + (rr + t) * sin(rad(a)), zc + (rr + t) * cos(rad(a))) for a in range(0, end + 1, 10)]
    inner = [(yf + rr * sin(rad(a)), zc + rr * cos(rad(a))) for a in range(end, -1, -10)]
    inner += [(-yf - rr * sin(rad(a)), zc + rr * cos(rad(a))) for a in range(0, end + 1, 10)]
    x_out = 0.10 if tag == "F" else 0.02           # à l'avant, il déborde : son dessus se voit du quai
    x0, x1 = sorted((-s * 0.06, s * x_out))
    plate_x(bm, outer + inner, x0, x1)
    # la flasque derrière les roues : un contour en stade, du bas des roues au garde-boue
    fl = rounded(-yf - 0.13, yf + 0.13, zc - 0.075, top - 0.01, 0.07, 4, 0.06)
    x0, x1 = sorted((-s * 0.045, -s * 0.15))
    plate_x(bm, fl, x0, x1)
    # le pivot qui monte dans la caisse
    box(bm, (-s * 0.2 - 0.06, -0.1, top - 0.03), (-s * 0.2 + 0.06, 0.1, SKIRT_Z + 0.03))
    # bras de la roue anti-soulèvement (à côté du tube, pas au travers) et son axe
    lo = -(RAIL_R + ru)
    xa = -s * 0.105
    box(bm, (xa - 0.02, -0.105, lo - 0.02), (xa + 0.02, -0.055, zc - 0.06))
    x0, x1 = sorted((xa, -s * 0.02))
    box(bm, (x0, -0.09, lo - 0.012), (x1, -0.07, lo + 0.012))
    # montant de la roue de guidage
    xg = -s * (RAIL_R + WHEEL_R * 0.4)
    box(bm, (xg - 0.015, 0.065, 0.02), (xg + 0.015, 0.095, zc - 0.06))
    f = new_object(f"{node.name}_Frame", bm, [mats["frame"]])
    bm2 = bmesh.new()
    bm2.from_mesh(f.data)
    bmesh.ops.triangulate(bm2, faces=[fc for fc in bm2.faces if len(fc.verts) > 4], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bm2.to_mesh(f.data)
    bm2.free()
    bevel(f, 0.006, 2, 25)
    sharp(f, 35)
    f.parent = node
    if tag == "F" and not GREY:
        # « NOT A STEP » en blanc sur le dessus du garde-boue, lu depuis le quai :
        # le haut des lettres vers l'intérieur du wagon.
        xm = s * (x_out - 0.06) / 2
        d = decal(f"{node.name}_NotAStep", "NOT A STEP", "#e9e9e6", "#0d0d0f", (xm, 0.0, top + 0.0009),
                  (0, s, 0), (-s, 0, 0), 0.05, rough=0.5, slant=0.2)
        d.parent = node
    return node


def build_coupler(mat):
    bm = bmesh.new()
    box(bm, (-0.08, BOGIE_R - 0.05, SKIRT_Z - 0.02), (0.08, REAR_Y + 0.12, SKIRT_Z + 0.06))
    for yb in (BOGIE_F, BOGIE_R):   # la traverse entre les deux bogies de chaque essieu
        box(bm, (-RAIL_GAUGE / 2 + 0.12, yb - 0.06, SKIRT_Z - 0.02), (RAIL_GAUGE / 2 - 0.12, yb + 0.06, SKIRT_Z + 0.02))
    box(bm, (-0.12, BOGIE_R - 0.2, SKIRT_Z - 0.06), (0.12, BOGIE_R - 0.1, SKIRT_Z + 0.08))
    o = new_object("Chassis", bm, [mat])
    bevel(o, 0.008, 2, 25)
    if not GREY:
        build_lettering(o)
    return o


# ---------------------------------------------------------------------------
# Le lettrage, sans moteur de rendu : le texte avec la police de Blender,
# converti en maillage ; ses triangles tracés dans un masque numpy
# (suréchantillonné 4×4, puis un peu épaissi : les lettres des vrais
# autocollants sont grasses ; « NOT A STEP » est en italique) ; le masque devient l'image d'une petite plaque
# à UV, posée à un millimètre de la surface.

def text_mask(body, px_h=72, pad=0.18, bold=0.025, ss=4, slant=0.0, font=None):
    """Masque (lignes du bas vers le haut, comme les pixels de Blender) et
    rapport largeur / hauteur. px_h : pixels pour la hauteur des capitales."""
    bpy.ops.object.text_add()
    ob = bpy.context.object
    ob.data.body = body
    path = os.path.join(bpy.utils.system_resource("DATAFILES", path="fonts") or "", font or "")
    if font and os.path.exists(path):            # une police livrée avec Blender (sinon la police par défaut)
        ob.data.font = bpy.data.fonts.load(path, check_existing=True)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.object
    me = ob.data
    me.calc_loop_triangles()
    co = np.array([v.co[:2] for v in me.vertices])
    tri = np.array([lt.vertices[:] for lt in me.loop_triangles])
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    co[:, 0] += slant * (co[:, 1] - co[:, 1].min())      # l'italique : un cisaillement
    cap = co[:, 1].max() - co[:, 1].min()                 # tout en capitales : la hauteur des lettres
    k = px_h * ss / cap
    pd = pad * px_h * ss
    p = (co - co.min(0)) * k + pd
    W = int(np.ceil(((co[:, 0].max() - co[:, 0].min()) * k + 2 * pd) / ss)) * ss
    H = int(np.ceil((px_h * ss + 2 * pd) / ss)) * ss
    m = np.zeros((H, W), bool)
    for a, b, c in p[tri]:
        lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int)
        hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
        yy, xx = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]] + 0.5
        e = [(q1[0] - q0[0]) * (yy - q0[1]) - (q1[1] - q0[1]) * (xx - q0[0]) for q0, q1 in ((a, b), (b, c), (c, a))]
        inside = ((e[0] >= 0) & (e[1] >= 0) & (e[2] >= 0)) | ((e[0] <= 0) & (e[1] <= 0) & (e[2] <= 0))
        m[lo[1]:hi[1], lo[0]:hi[0]] |= inside
    r = int(round(bold * px_h * ss))                      # le gras : une dilatation par un disque
    if r > 0:
        g = m.copy()
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r:
                    g |= np.roll(np.roll(m, dy, 0), dx, 1)
        m = g
    mask = m.reshape(H // ss, ss, W // ss, ss).mean(axis=(1, 3))
    return mask, mask.shape[1] / mask.shape[0]


def decal(name, body, fg, bg, centre, u, v, height, rough=0.22, coat=0.0, px_h=72, slant=0.0, bold=0.025, font=None):
    """Une plaque à UV portant `body` : centre, sens de lecture u, haut des
    lettres v (u × v sort de la surface), hauteur de la plaque en mètres."""
    mask, aspect = text_mask(body, px_h, bold=bold, slant=slant, font=font)
    hh, ww = mask.shape
    col = np.array(hexcol(bg)) * (1 - mask[..., None]) + np.array(hexcol(fg)) * mask[..., None]
    im = bpy.data.images.new(name, ww, hh, alpha=False)
    im.colorspace_settings.name = "sRGB"
    im.pixels.foreach_set(np.concatenate([col, np.ones((hh, ww, 1))], axis=2).astype(np.float32).ravel())
    im.pack()
    c, u, v = Vector(centre), Vector(u), Vector(v)
    w = height * aspect
    bm = bmesh.new()
    vs = [bm.verts.new(c + u * (a * w / 2) + v * (b * height / 2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(vs)
    mat = material(f"Decal_{name}", (1, 1, 1), rough, coat=coat, image=im, spec=0.5)
    o = new_object(name, bm, [mat], recalc=False)
    uv = o.data.uv_layers.new(name="UVMap")
    for li, st in zip(o.data.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = st
    return o


def build_lettering(parent):
    """« 1L » « 2L » « 1R » « 2R » en jaune sur les flancs, sous chaque place :
    sur la paroi orange juste au-dessus du liseré haut, sous l'assise."""
    out = []
    for k, yr in enumerate(ROWS):
        for s, lr in ((-1, "L"), (1, "R")):
            d = decal(f"Seat{k + 1}{lr}", f"{k + 1}{lr}", "#f7c81e", COLOURS["orange"],
                      (s * (HALF_W + 0.0008), yr + 0.12, PIN_Z + 0.04), (0, s, 0), (0, 0, 1), 0.058, coat=0.7,
                      bold=0.05, font="DejaVuSansMono.woff2")   # son « 1 » a un drapeau et un pied, comme sur la photo
            d.parent = parent
            out.append(d)
    return out


# ---------------------------------------------------------------------------
# Le tronçon de rail : une échelle basse. Deux tubes qui se recourbent vers le
# socle aux deux bouts ; dessous, des montants à goussets et des patins plats.

TRACK_Y = (-1.88, 1.8)    # du dessous du bogie arrière jusqu'à l'aplomb du nez


def build_track(mat):
    root = bpy.data.objects.new("Track", None)
    bpy.context.scene.collection.objects.link(root)
    OBJECTS.append(root)
    y0, y1 = TRACK_Y
    r = 0.2
    bm = bmesh.new()
    rc = 0.26
    for x in (-RAIL_GAUGE / 2, RAIL_GAUGE / 2):
        # coupé franc à l'arrière ; à l'avant le tube redescend en courbe jusqu'au socle
        tube(bm, [(x, y0, 0), (x, y1, 0)], RAIL_R, 24)
        # à chaque bout, une jambe plate en biais du bout du tube jusqu'au socle, et son pied
        for ye, dr in ((y1, 1), (y0, -1)):
            leg = [(ye - dr * 0.05, RAIL_R * 0.4), (ye + dr * 0.05, RAIL_R * 0.4), (ye + dr * 0.3, BASE_Z + 0.05), (ye + dr * 0.19, BASE_Z + 0.05)]
            if dr < 0:
                leg = leg[::-1]
            plate_x(bm, leg, x - 0.035, x + 0.035)
            if dr < 0:   # à l'arrière, une jambe en A : la seconde branche revient sous le tube
                back = [(ye + 0.19, BASE_Z + 0.05), (ye + 0.3, BASE_Z + 0.05), (ye + 0.05, RAIL_R * 0.4), (ye - 0.05, RAIL_R * 0.4)]
                plate_x(bm, [(ye - 0.06 + 0.22 - (p[0] - ye) * 0 + (p[0] - ye - 0.22) * 1 + 0.0, p[1]) for p in back], x - 0.03, x + 0.03)
            box(bm, (x - 0.08, min(ye + dr * 0.14, ye + dr * 0.36), BASE_Z), (x + 0.08, max(ye + dr * 0.14, ye + dr * 0.36), BASE_Z + 0.05))
    g = RAIL_GAUGE / 2
    # le tube central, au ras des pavés, qui dépasse devant
    tube(bm, [(0, y0 + 0.05, SPINE_Z), (0, y1, SPINE_Z)], SPINE_R, 24)
    for ye, dr in ((y1, 1), (y0, -1)):
        tube(bm, [(-g, ye + dr * 0.17, -0.2), (g, ye + dr * 0.17, -0.2)], 0.04, 16)   # entretoise entre les deux jambes
    for ty in (-1.5, -0.6, 0.3, 1.2):
        for side in (-1, 1):
            x = side * RAIL_GAUGE / 2
            box(bm, (x - 0.06, ty - 0.02, BASE_Z), (x + 0.06, ty + 0.02, -RAIL_R + 0.012))        # montant en plaque
            xs = x + side * (RAIL_R + 0.012)                                                       # patte plate, côté extérieur,
            box(bm, (xs - 0.012, ty - 0.035, -RAIL_R - 0.05), (xs + 0.012, ty + 0.035, RAIL_R + 0.09))  # qui dépasse du tube
            # gousset en trapèze, du montant au tube central
            tri = [(x - side * 0.05, -RAIL_R - 0.01), (x - side * 0.05, BASE_Z + 0.07), (side * 0.06, BASE_Z + 0.07), (side * 0.06, SPINE_Z + SPINE_R * 0.6)]
            a = [(px, ty - 0.02, pz) for px, pz in tri]
            b = [(px, ty + 0.02, pz) for px, pz in tri]
            prism(bm, a[::-1], b[::-1])   # dans le plan transversal, d'épaisseur franche
        box(bm, (-RAIL_GAUGE / 2 - 0.08, ty - 0.11, BASE_Z), (RAIL_GAUGE / 2 + 0.08, ty + 0.11, BASE_Z + 0.075))  # pavé à plat
    o = new_object("TrackSection", bm, [mat], smooth=True)
    bevel(o, 0.006, 2, 25)
    sharp(o, 35)
    o.parent = root
    return root


# ---------------------------------------------------------------------------
# La livrée : chaque face projetée selon son orientation dans son rectangle
# d'une texture carrée, à pixels par mètre fixes ; puis peinte en numpy dans
# les mètres du wagon.

SIZE = 2048
PPM = 400.0          # 2,5 mm par texel
PANEL = {            # (u0, v0) en pixels
    "left": (8, 8), "right": (8, 392), "top": (8, 776), "bottom": (8, 1424),
    "front": (1320, 8), "rear": (1320, 392),
}
A0 = {"y": REAR_Y - 0.03, "x": -HALF_W - 0.06, "z": SKIRT_Z - 0.04}
B_TOP = WALL_TOP + 0.04   # le haut des rectangles de flanc


def region_of(n):
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    if az >= ax and az >= ay * 0.9:
        return "top" if n.z > 0 else "bottom"
    if ax >= ay:
        return "right" if n.x > 0 else "left"
    return "front" if n.y > 0 else "rear"


def to_px(region, p):
    u0, v0 = PANEL[region]
    if region in ("left", "right"):
        return u0 + (p.y - A0["y"]) * PPM, v0 + (B_TOP - p.z) * PPM
    if region in ("top", "bottom"):
        return u0 + (p.y - A0["y"]) * PPM, v0 + (p.x - A0["x"]) * PPM
    return u0 + (p.x - A0["x"]) * PPM, v0 + (B_TOP - p.z) * PPM


def lay_uv(o):
    me = o.data
    uv = me.uv_layers.new(name="UVMap")
    mw = o.matrix_world
    for p in me.polygons:
        r = region_of((mw.to_3x3() @ p.normal).normalized())
        for li in p.loop_indices:
            u, v = to_px(r, mw @ me.vertices[me.loops[li].vertex_index].co)
            uv.data[li].uv = (u / SIZE, 1 - v / SIZE)


def smooth(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


E = 0.0035   # les bords adoucis sur 3,5 mm

# orange (247,123,1), jaune citron (225,207,0) : mesurés sur la photo par le juge de la manche 2
COLOURS = {"orange": "#ec6a0e", "deep": "#dc5f00", "light": "#f7962a", "yellow": "#f4a500", "pin": "#c9ccd1",
           "black": "#0c0c0e", "under": "#141416", "interior": "#b8360a", "track": "#2aa79c"}   # rail vert d'eau du vrai Carolina Cyclone


def paint_livery():
    """Chaque texel connaît sa place sur le wagon, en mètres ; la livrée est de
    l'arithmétique sur ces places."""
    C = {k: np.array(srgb_to_lin(hexcol(v))) for k, v in COLOURS.items()}
    img = np.zeros((SIZE, SIZE, 3))
    img[:] = C["orange"]
    vv, uu = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64) + 0.5

    def paste(region, w, h, fn):
        u0, v0 = PANEL[region]
        sl = (slice(int(v0), min(SIZE, int(v0 + h * PPM))), slice(int(u0), min(SIZE, int(u0 + w * PPM))))
        img[sl] = fn((uu[sl] - u0) / PPM, (vv[sl] - v0) / PPM)

    def mix(col, mask, key):
        return col * (1 - mask[..., None]) + C[key] * mask[..., None]

    yl = NOSE_TIP - REAR_Y + 0.1
    t_n = lambda y: np.clip((y - TUB_FRONT) / (NOSE_TIP - TUB_FRONT), 0, 1)

    def side(a, b):
        y = a + A0["y"]
        z = B_TOP - b
        col = np.broadcast_to(C["orange"], y.shape + (3,)).copy()
        t = t_n(y)
        # le triangle plus foncé au-dessus du pli du flanc
        zc = (HOOD_TOP - 0.03) + (LOWN(NOSE_TIP) + 0.016 - (HOOD_TOP - 0.03)) * t
        pz = PIN_Z + (LOWN(NOSE_TIP) + 0.01 - PIN_Z) * t ** 1.3
        col = mix(col, smooth(pz - 0.004 - E, pz - 0.004 + E, z) * (1 - smooth(pz + 0.004 - E, pz + 0.004 + E, z)), "pin")
        well = 1 - smooth(ARCH["R"] + 0.006 - E, ARCH["R"] + 0.006 + E, np.hypot(y - ARCH["y"], z - ARCH["z"]))
        return mix(col, well * smooth(TUB_FRONT - 0.12, TUB_FRONT - 0.1, y), "black")

    def top(a, b):
        y = a + A0["y"]
        x = np.abs(b + A0["x"])
        t = t_n(y)
        col = np.broadcast_to(C["orange"], y.shape + (3,)).copy()
        # deux bandes jaunes qui s'affinent vers l'avant, autour d'une bande orange clair
        c_half = 0.13 + 0.07 * t ** 0.8
        y_out = c_half + 0.1 * t + 0.48 * (1 - t) ** 1.25  # à l'arrière la bande jaune part de l'arête du capot
        on = smooth(TUB_FRONT + 0.004 - E, TUB_FRONT + 0.004 + E, y)
        xs_ = b + A0["x"]                                    # x signé : la bande est en diagonale
        topw = HWN(1.0) - 0.13 * t
        col = mix(col, on * (1 - smooth(topw - 0.02 - E, topw - 0.02 + E, x)), "yellow")
        diag = np.abs((y - 1.05) - 0.55 * xs_)
        col = mix(col, on * (1 - smooth(0.16 - E, 0.16 + E, diag)), "orange")
        # le chanfrein, vu d'en haut : plus foncé
        edge = HWN(1.0) - (0.0 + 0.13 * t)
        # les joints entre panneaux : un trait sombre de 1,5 mm
        joint = np.zeros_like(x)
        for b in (edge,):
            joint = np.maximum(joint, 1 - smooth(0.0, 0.0015, np.abs(x - b)))
        return col * (1 - 0.45 * (joint * on)[..., None])

    def front(a, b):
        z = B_TOP - b
        col = np.broadcast_to(C["orange"], z.shape + (3,)).copy()
        return mix(col, 1 - smooth(LOWN(NOSE_TIP) + 0.014 - E, LOWN(NOSE_TIP) + 0.014 + E, z), "pin")

    plain = lambda key: (lambda a, b: np.broadcast_to(C[key], a.shape + (3,)).copy())
    paste("left", yl, B_TOP - A0["z"], side)
    paste("right", yl, B_TOP - A0["z"], side)
    paste("top", yl, 2 * HALF_W + 0.14, top)
    paste("bottom", yl, 2 * HALF_W + 0.14, plain("under"))
    paste("front", 2 * HALF_W + 0.14, B_TOP - A0["z"], front)
    paste("rear", 2 * HALF_W + 0.14, B_TOP - A0["z"], plain("orange"))
    return img


def livery_image(path):
    px = paint_livery()
    im = bpy.data.images.new("wagon_livery", SIZE, SIZE, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "sRGB"
    srgb = np.where(px <= 0.0031308, px * 12.92, 1.055 * np.power(np.clip(px, 0, None), 1 / 2.4) - 0.055)
    rgba = np.concatenate([srgb[::-1], np.ones((SIZE, SIZE, 1))], axis=2).astype(np.float32)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    im.pack()
    log("livery", path)
    return im


# ---------------------------------------------------------------------------
# La mise en scène de la photo : socle noir miroir, mur blanc, lumière douce.

VIEW = {   # œil, visée, focale (mm)
    "photo": ((2.6, 1.85, 2.0), (-0.2, -0.25, 0.42), 25),
    "real_nose": ((1.7, 0.1, 2.7), (0.0, 1.05, 0.75), 24),      # comme lead_car_nose.jpg : le nez vu d'en haut
    "real_side": ((-3.3, -0.2, 1.9), (0.0, -0.1, 0.85), 30),    # comme lead_car_seats.jpg : le flanc vu du quai
    "side": ((7.5, 0.1, 0.65), (0.0, 0.1, 0.45), 50),
    "front34": ((2.4, 4.3, 1.4), (0.0, 0.5, 0.55), 35),
    "rear34": ((-2.6, -4.6, 2.1), (0.0, -0.5, 0.7), 35),
    "top": ((0.01, 0.1, 7.0), (0.0, 0.1, 0.0), 40),
    "seats": ((1.9, -2.4, 2.4), (0.0, -0.6, 1.0), 35),
    "wheel": ((1.75, 1.25, 0.4), (0.7, 0.62, 0.25), 45),
}


def stage():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.9, 0.9, 0.92, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    scene.world = world
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40)
    floor = new_object("stage_floor", bm, [material("stage_black", (0.22, 0.22, 0.21), 0.85)])
    floor.location.z = BASE_Z
    OBJECTS.remove(floor)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40)
    wall = new_object("stage_wall", bm, [material("stage_white", (0.86, 0.86, 0.88), 0.95)])
    wb = MATS["stage_white"].node_tree.nodes["Principled BSDF"]   # un mur blanc-gris uniforme
    wb.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1)       # un mur gris-blanc uniforme : il n'est que lumière
    wb.inputs["Emission Color"].default_value = (0.74, 0.745, 0.76, 1)
    wb.inputs["Emission Strength"].default_value = 1.0
    wall.rotation_euler = (0, rad(90), 0)
    wall.location = (-1.7, 0, 3)
    OBJECTS.remove(wall)
    for name, loc, size, energy in (("key", (4.5, 2.0, 2.6), 5.0, 290), ("fill", (3.5, -3.5, 2.2), 6.0, 160),
                                    ("top", (-0.5, 0.0, 5.5), 6.0, 70), ("wall", (-0.8, 0.0, 4.6), 3.0, 0.0)):
        L = bpy.data.lights.new(name, "AREA")
        L.size = size
        L.energy = energy
        o = bpy.data.objects.new(name, L)
        o.location = loc
        aim = Vector((-3.0, 0.0, 2.0)) if name == "wall" else Vector((0, 0, 0.5))
        o.rotation_euler = (aim - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        if name == "wall":
            L.spread = rad(35)   # n'éclaire que le mur : sinon il brûle le dessus du capot
        scene.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_start = 0.05
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    # « Standard » : les plastiques vifs de la photo ; AgX les tire vers le pastel.
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.2
    scene.render.resolution_x, scene.render.resolution_y = RES
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    return cam


def shoot(cam, where, names):
    os.makedirs(where, exist_ok=True)
    for name in names:
        eye, at, lens = VIEW[name]
        for o in bpy.data.objects:
            if o.name == "stage_wall":
                o.hide_render = name.startswith("real_") or eye[0] < o.location.x + 0.2
        cam.location = eye
        cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        # une légère profondeur de champ, comme la photo (l'arrière y est flou)
        cam.data.dof.use_dof = name == "photo"
        cam.data.dof.focus_distance = (Vector(at) - Vector(eye)).length * 0.92
        cam.data.dof.aperture_fstop = 0.9
        bpy.context.scene.render.filepath = os.path.join(where, f"{name}.jpg")
        bpy.ops.render.render(write_still=True)
        log("picture", bpy.context.scene.render.filepath)


# ---------------------------------------------------------------------------

def export(path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in OBJECTS:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True,
                              export_cameras=False, export_lights=False, export_apply=False)
    log("wrote", path, f"{os.path.getsize(path) / 1e6:.2f} MB")


def count_triangles():
    n = 0
    for o in OBJECTS:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
    return n


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    tex = None if GREY else livery_image(os.path.abspath(os.path.join(OUT, "wagon_livery.png")))
    clay = (0.6, 0.6, 0.6)
    pla = 0.36   # PLA satiné : un léger reflet
    paint = material("Paint", (1, 1, 1) if tex else clay, 0.22, coat=0.7, image=tex, spec=0.5)   # gel-coat verni
    shell = material("Shell", lin(COLOURS["orange"]) if tex else clay, 0.22, coat=0.7, spec=0.5)
    interior = material("Interior", lin(COLOURS["interior"]) if tex else clay, 0.55, spec=0.2)
    yellow = material("Yellow", lin(COLOURS["yellow"]) if tex else clay, 0.22, coat=0.7, spec=0.5)
    dark = material("Skirt", lin("#0c0c0e"), 0.5)
    mats = {
        "copper": material("Copper", lin("#18181a"), 0.6, 0.0),   # bandage noir (vrai train)
        "hub": material("Hub", lin("#b4b7bb"), 0.35, 0.6),
        "disc": material("Disc", lin("#a9adb2"), 0.3, 0.8),   # moyeu argent
        "frame": material("Frame", lin("#0d0d0f"), 0.5),
    }
    seat = material("Seat", lin("#111113"), 0.55)
    restr = material("Restraint", lin("#0e0e10"), 0.5)
    track_mat = material("Track", lin(COLOURS["track"]) if tex else (0.5, 0.6, 0.65), 0.6, spec=0.18, layers=True)   # cyan ciel mat

    root = bpy.data.objects.new("Wagon", None)
    bpy.context.scene.collection.objects.link(root)
    OBJECTS.append(root)

    nose = build_nose([paint])
    if bpy.data.objects.get("Cowl"):
        bpy.data.objects["Cowl"].parent = root
    tub = build_tub(paint, shell, yellow, dark, interior)
    for o in [nose] + tub:
        o.parent = root
    surf = Surface([nose] + tub[:2])
    loc, _ = surf.hit((0.0, 1.2, 3.0), (0, 0, -1))
    log("nose top at y=1.2:", f"{loc.z:.3f} m" if loc else "missed")
    for o in build_seats(shell, seat, restr, interior) + [build_coupler(mats["frame"])]:
        o.parent = root
    for tag, y in (("F", BOGIE_F), ("R", BOGIE_R)):
        for side in (-1, 1):
            build_bogie(tag, y, side, root, mats)
    for o in [nose] + tub[:2]:
        lay_uv(o)
    # La caisse descend ; les bogies remontent d'autant : les roues restent sur les tubes.
    # Le bogie arrière (celui de l'attelage) est plus haut, sur la jambe en A du bout du rail.
    root.location.z = -BODY_DROP
    for o in root.children:
        if o.name.startswith("Bogie"):
            o.location.z += BODY_DROP
    build_track(track_mat)
    log("triangles:", count_triangles())
    export(os.path.join(OUT, "wagon.glb"))
    if CHECK:
        cam = stage()
        shoot(cam, CHECK, VIEWS.split(",") if VIEWS else list(VIEW))
    log("done")


main()
