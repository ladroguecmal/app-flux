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
une demi-section par station, une cage miroitée sous une subdivision ; le
passage de roue fait partie de la grille ; les pièces dures viennent de
profils propres (tour, prisme, contour extrudé) ; les pièces posées sur la
caisse y sont placées par lancer de rayons ; la livrée est peinte en numpy
dans les mètres du wagon, sur des UV que le script projette lui-même.

LE CONTRAT (lu par la visionneuse ; voir notes.md)
- Repère Blender : z vers le haut, le wagon avance vers +y, x en travers.
  Origine : sur l'axe de la voie, à la hauteur de l'axe des deux tubes.
  Exporté en glTF y vers le haut (le nez vers -z du glTF).
- Nœud racine « Wagon » ; bogies « BogieFL », « BogieFR », « BogieRL »,
  « BogieRR » ; chaque roue est un objet à part (les roues de droite sont
  construites pour la droite, pas copiées en miroir) dont la rotation autour
  de x peut être écrasée par le programme qui l'affiche.
- Racine « Track » pour le tronçon de rail.
- Matériaux cherchés par leur nom : Paint (livrée), Shell (orange uni),
  Seat, Restraint, Track.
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
# Le contrat : mesures (m). Tirées de la photo de référence, voir notes.md.

RAIL_GAUGE = 1.30          # entre axes des deux tubes
RAIL_R = 0.065
SPINE_DROP = 0.52          # axe de la poutre centrale sous l'axe des rails
SPINE_R = 0.12
BASE_Z = -1.0              # dessus du socle noir

HALF_W = 0.75
REAR_Y = -1.30
TUB_FRONT = 0.30           # la cuve s'arrête ici, le nez commence
NOSE_TIP = 1.80
SKIRT_Z = 0.37             # bas de la jupe noire
FLOOR_Z = 0.47             # haut de la jupe, plancher
WALL_TOP = 1.14
NOTCH_Z = 0.76             # fond des échancrures en U
WALL_T = 0.075
ROWS = (-0.42, -1.18)      # le dossier de chaque rangée (y)
SEAT_X = (-0.33, 0.33)

BOGIE_F = 0.62
BOGIE_R = -1.00
WHEEL_R = 0.145
WHEEL_W = 0.075
WHEEL_PITCH = 0.32
ARCH = dict(y=BOGIE_F, z=0.30, R=0.36)   # le passage de roue avant dans le flanc du nez
THETAS = (14, 28, 44, 60, 76, 90, 104, 120, 136, 152, 166)


def pin_z(y):
    """Le liseré : à hauteur constante sur la cuve, il descend le long du nez."""
    t = min(1.0, max(0.0, (y - TUB_FRONT) / (NOSE_TIP - TUB_FRONT)))
    return 0.73 - 0.17 * t * t * (3 - 2 * t)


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


def material(name, colour=(0.5, 0.5, 0.5), rough=0.5, metal=0.0, coat=0.0, image=None):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    if image is not None:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = image
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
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
# Le nez : des courbes le long du wagon, une demi-section par station, une
# cage miroitée sous une subdivision.

TOP = curve([(0.30, 1.02), (0.40, 1.015), (0.55, 0.99), (0.85, 0.93), (1.15, 0.84), (1.50, 0.72), (1.80, 0.615)], 0.12)
HALF = curve([(0.30, HALF_W), (1.20, HALF_W + 0.01), (1.58, HALF_W - 0.01), (1.80, HALF_W - 0.07)], 0.16)
LOWER = curve([(0.30, SKIRT_Z), (0.95, 0.39), (1.30, 0.44), (1.80, 0.535)], 0.2)
CROWN = curve([(0.30, 0.03), (0.9, 0.06), (1.8, 0.055)], 0.2)


def nose_section(y, theta=None):
    hw = HALF(y)
    top = TOP(y)
    lo = LOWER(y)
    cr = CROWN(y)
    pts = [
        (0.0, lo + 0.002),
        (hw - 0.40, lo + 0.002),
        (hw - 0.36, lo),
        (hw - 0.04, lo - 0.004),
        (hw + 0.012, lo + 0.026),
        (hw + 0.008, lo + 0.11),
        (hw + 0.002, lerp(lo, top, 0.55)),
        (hw - 0.004, top - 0.075),
        (hw - 0.028, top - 0.018),
        (hw - 0.10, top + cr * 0.4),
        (hw * 0.55, top + cr * 0.86),
        (0.0, top + cr),
    ]
    # Le passage de roue : les points bas du flanc suivent le cercle.
    dy = y - ARCH["y"]
    if abs(dy) < ARCH["R"]:
        az = ARCH["z"] + math.sqrt(ARCH["R"] ** 2 - dy * dy)
        for i, lift in ((2, 0.0), (3, 0.004), (4, 0.022), (5, 0.06)):
            x, z = pts[i]
            pts[i] = (x, min(max(z, az + lift), pts[6][1] - 0.04 - (5 - i) * 0.012))
    return pts


def nose_stations():
    ys = [TUB_FRONT + 0.001]
    y = TUB_FRONT
    while y < NOSE_TIP - 0.08:
        y += 0.07
        ys.append(y)
    ys += [NOSE_TIP - 0.05, NOSE_TIP - 0.02, NOSE_TIP]
    for th in THETAS:
        ys.append(ARCH["y"] - ARCH["R"] * cos(rad(th)))
    ys = sorted(v for v in ys if TUB_FRONT <= v <= NOSE_TIP)
    out = []
    for v in ys:
        if not out or v - out[-1] > 0.018:
            out.append(v)
    return out


def build_nose(mats):
    bm = bmesh.new()
    rows = []
    for y in nose_stations():
        half = nose_section(y)
        rows.append([bm.verts.new((x, y, z)) for x, z in half])
    n = len(rows[0])
    for A, B in zip(rows, rows[1:]):
        for j in range(n - 1):
            bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
    # Bouchons : l'arrière (contre la cuve) et la pointe, fermés en éventail.
    for row, flip in ((rows[0], True), (rows[-1], False)):
        vs = row[:]
        f = bm.faces.new(vs[::-1] if flip else vs)
        bmesh.ops.triangulate(bm, faces=[f])
    bmesh.ops.mirror(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], axis="X", merge_dist=1e-5)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = new_object("Nose", bm, mats)
    mod = o.modifiers.new("sub", "SUBSURF")
    mod.levels = mod.render_levels = 2
    mod.boundary_smooth = "PRESERVE_CORNERS"
    creases = o.data.attributes.get("crease_edge") or o.data.attributes.new("crease_edge", "FLOAT", "EDGE")
    for e in o.data.edges:
        a, b = (o.data.vertices[i].co for i in e.vertices)
        back = abs(a.y - TUB_FRONT) < 2e-3 and abs(b.y - TUB_FRONT) < 2e-3
        creases.data[e.index].value = 1.0 if back else 0.0
    apply_modifiers(o)
    sharp(o, 55)
    return o


# ---------------------------------------------------------------------------
# La cuve : des parois tirées de leur contour (y, z), échancrées en U.

def arc(cy, cz, r, a0, a1, n=14):
    return [(cy + r * cos(rad(a0 + (a1 - a0) * k / n)), cz + r * sin(rad(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def wall_outline():
    r = 0.22
    cz = NOTCH_Z + r
    T = WALL_TOP
    zf = TOP(TUB_FRONT) - 0.03
    pts = [(REAR_Y, FLOOR_Z), (TUB_FRONT, FLOOR_Z), (TUB_FRONT, zf), (0.245, zf)]
    pts += arc(0.025, cz, r, 0, -180)[1:]           # échancrure avant
    pts += [(-0.195, T - 0.08)] + arc(-0.275, T - 0.08, 0.08, 0, 90)[1:]
    pts += [(-0.46, T)] + arc(-0.46, T - 0.08, 0.08, 90, 180)[1:]
    pts += [(-0.54, cz)] + arc(-0.76, cz, r, 0, -180)[1:]
    pts += [(-0.98, T - 0.08)] + arc(-1.06, T - 0.08, 0.08, 0, 90)[1:]
    pts += [(REAR_Y + 0.09, T)] + arc(REAR_Y + 0.09, T - 0.09, 0.09, 90, 180)[1:]
    # le contour doit tourner dans un sens régulier, sans doublons
    out = []
    for p in pts:
        if not out or (abs(p[0] - out[-1][0]) > 1e-4 or abs(p[1] - out[-1][1]) > 1e-4):
            out.append(p)
    return out


def build_tub(paint, shell, dark):
    bm = bmesh.new()
    outline = wall_outline()
    for s in (-1, 1):
        x0 = s * (HALF_W - WALL_T)
        x1 = s * HALF_W
        a, b = plate_x(bm, [(y, z) for y, z in outline], x0, x1)
    o = new_object("TubWalls", bm, [paint, shell])
    # La face des parois : n-gones concaves ; on les triangule avant d'arrondir.
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bm.to_mesh(o.data)
    bm.free()
    bevel(o, 0.022, 3, 30)
    # paroi arrière
    bm = bmesh.new()
    plate_y(bm, rounded(-HALF_W, HALF_W, FLOOR_Z, WALL_TOP, 0.09, 6, 0.001), REAR_Y, REAR_Y + WALL_T)
    rear = new_object("TubRear", bm, [paint, shell])
    bevel(rear, 0.02, 3, 30)
    # jupe noire, en léger retrait
    bm = bmesh.new()
    box(bm, (-HALF_W + 0.025, REAR_Y + 0.02, SKIRT_Z), (HALF_W - 0.025, TUB_FRONT - 0.005, FLOOR_Z + 0.01))
    skirt = new_object("Skirt", bm, [dark])
    bevel(skirt, 0.012, 2, 30)
    # plancher
    bm = bmesh.new()
    box(bm, (-HALF_W + WALL_T, REAR_Y + WALL_T, FLOOR_Z), (HALF_W - WALL_T, TUB_FRONT, FLOOR_Z + 0.03))
    floor = new_object("Floor", bm, [material("Floor", lin("#2a2b2e"), 0.85)])
    # Les faces tournées vers l'intérieur de la cuve sont orange uni (Shell).
    for ob in (o, rear):
        for p in ob.data.polygons:
            c = p.center
            inward = (p.normal.x * (1 if c.x > 0 else -1) < -0.5) if abs(c.x) > 0.5 else False
            front_in = ob is rear and p.normal.y > 0.5
            up = p.normal.z > 0.5
            p.material_index = 1 if (inward or front_in or up) else 0
        sharp(ob, 50)
    return [o, rear, skirt, floor]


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
# Sièges : coque orange enveloppante, baquet noir, appuie-tête.

def build_seats(shell, seat):
    bm_s = bmesh.new()
    bm_b = bmesh.new()
    tilt = Matrix.Rotation(rad(11), 4, "X")   # le haut du dossier part vers l'arrière
    for yb in ROWS:
        for sx in SEAT_X:
            at = Matrix.Translation((sx, yb, 0))
            back = lambda yy, zz: at @ Matrix.Translation((0, yy, zz)) @ tilt @ Matrix.Translation((0, 0, -zz))
            # coque : un contour en (x, z) arrondi en haut, épaisse, inclinée
            plate_y(bm_s, rounded(-0.30, 0.30, 0.52, 1.38, 0.13, 6, 0.03), -0.035, 0.035, m=back(0.0, 0.52))
            # assise de coque
            box(bm_s, (-0.29, 0.0, FLOOR_Z + 0.03), (0.29, 0.5, 0.60), m=at)
            # baquet noir : dossier, joues, appuie-tête, assise
            plate_y(bm_b, rounded(-0.22, 0.22, 0.60, 1.08, 0.07, 5), 0.035, 0.11, m=back(0.0, 0.52))
            for s in (-1, 1):
                plate_y(bm_b, rounded(s * 0.255 - 0.035, s * 0.255 + 0.035, 0.58, 1.02, 0.03, 4), 0.035, 0.15, m=back(0.0, 0.52))
            plate_y(bm_b, rounded(-0.17, 0.17, 1.13, 1.33, 0.08, 6), 0.035, 0.12, m=back(0.0, 0.52))
            plate_y(bm_b, rounded(-0.23, 0.23, 0.60, 0.70, 0.04, 4, 0.02), 0.12, 0.54, m=at)
            for s in (-1, 1):
                plate_y(bm_b, rounded(s * 0.215 - 0.035, s * 0.215 + 0.035, 0.6, 0.75, 0.03, 4), 0.14, 0.5, m=at)
    so = new_object("SeatShells", bm_s, [shell])
    bevel(so, 0.018, 3, 30)
    sb = new_object("Seats", bm_b, [seat])
    bevel(sb, 0.02, 3, 30)
    sharp(so, 50)
    sharp(sb, 50)
    return [so, sb]


# ---------------------------------------------------------------------------
# Arceaux : de chaque côté du siège une boucle tubulaire, devant une barre.

def build_restraints(mat):
    bm = bmesh.new()
    for yb in ROWS:
        for sx in SEAT_X:
            for s in (-1, 1):
                x = sx + s * 0.285
                tube(bm, fillet([(x, yb + 0.14, 0.62), (x, yb + 0.12, 1.06), (x, yb + 0.48, 1.06), (x, yb + 0.5, 0.74)], 0.06), 0.017)
            tube(bm, fillet([(sx - 0.285, yb + 0.49, 1.0), (sx - 0.12, yb + 0.53, 1.0), (sx + 0.12, yb + 0.53, 1.0), (sx + 0.285, yb + 0.49, 1.0)], 0.05), 0.019)
            box(bm, (sx - 0.19, yb + 0.47, 0.76), (sx + 0.19, yb + 0.58, 0.84))
            for s in (-1, 1):
                tube(bm, [(sx + s * 0.11, yb + 0.53, 0.84), (sx + s * 0.11, yb + 0.53, 1.0)], 0.014)
    o = new_object("Restraints", bm, [mat])
    sharp(o, 60)
    return o


# ---------------------------------------------------------------------------
# Roues : bandage sombre, jante cuivrée, moyeu gris à 5 branches.

def wheel_object(name, side, mats, scale=1.0):
    R = WHEEL_R * scale
    w = WHEEL_W * scale
    tyre, copper, hub = mats
    bm = bmesh.new()
    h = w / 2
    # profil (le long de l'axe, rayon), de l'intérieur vers l'extérieur
    lathe(bm, [(-h, R - 0.022 * scale), (-h, R - 0.006 * scale), (-h + 0.008 * scale, R), (0, R + 0.002 * scale),
               (h - 0.008 * scale, R), (h, R - 0.006 * scale), (h, R - 0.022 * scale)], 48, 0)
    lathe(bm, [(h - 0.002 * scale, R - 0.022 * scale), (h + 0.004 * scale, R - 0.02 * scale), (h + 0.006 * scale, R - 0.032 * scale),
               (h + 0.002 * scale, R - 0.04 * scale), (h - 0.004 * scale, R - 0.05 * scale), (-h + 0.004 * scale, R - 0.05 * scale),
               (-h - 0.002 * scale, R - 0.04 * scale), (-h - 0.006 * scale, R - 0.032 * scale), (-h - 0.004 * scale, R - 0.02 * scale),
               (-h + 0.002 * scale, R - 0.022 * scale)], 48, 1)
    # étoile du moyeu : un contour extrudé le long de l'axe
    star = []
    ro = R - 0.046 * scale
    for i in range(5 * 16):
        a = 2 * pi * i / (5 * 16)
        k = (i % 16) / 16
        spoke = max(0.0, cos(k * 2 * pi)) ** 3
        r = 0.026 * scale + (ro - 0.026 * scale) * (0.2 + 0.8 * spoke)
        star.append((r * cos(a), r * sin(a)))
    a = [(-h * 0.55, y, z) for y, z in star]
    b = [(h * 0.55, y, z) for y, z in star]
    prism(bm, a, b, 2)
    # chapeau central
    lathe(bm, [(-h - 0.01 * scale, 0.0), (-h - 0.01 * scale, 0.03 * scale), (h + 0.012 * scale, 0.03 * scale), (h + 0.016 * scale, 0.0)], 20, 2)
    if side < 0:   # construite pour son côté : la face extérieure regarde vers -x
        for v in bm.verts:
            v.co.x = -v.co.x
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    o = new_object(name, bm, [tyre, copper, hub])
    sharp(o, 45)
    return o


def build_bogie(tag, y, side, root, mats):
    """side = +1 : rail de droite (x > 0)."""
    node = bpy.data.objects.new(f"Bogie{tag}{'R' if side > 0 else 'L'}", None)
    bpy.context.scene.collection.objects.link(node)
    node.parent = root
    node.location = (side * RAIL_GAUGE / 2, y, 0)
    OBJECTS.append(node)
    wheel_mats = (mats["tyre"], mats["copper"], mats["hub"])
    for k, dy in enumerate((-WHEEL_PITCH / 2, WHEEL_PITCH / 2)):
        w = wheel_object(f"{node.name}_Wheel{k + 1}", side, wheel_mats)
        w.parent = node
        w.location = (0, dy, RAIL_R + WHEEL_R)
    small = 0.45
    g = wheel_object(f"{node.name}_Guide", side, wheel_mats, small)
    g.parent = node
    g.rotation_euler = (0, rad(90), 0)
    g.location = (side * (RAIL_R + WHEEL_R * small), 0, 0)
    u = wheel_object(f"{node.name}_Upstop", side, wheel_mats, small)
    u.parent = node
    u.location = (0, 0, -(RAIL_R + WHEEL_R * small))
    bm = bmesh.new()
    zc = RAIL_R + WHEEL_R
    box(bm, (-side * 0.075 - 0.011, -0.29, zc - 0.1), (-side * 0.075 + 0.011, 0.29, zc + 0.09))      # flasque intérieure
    box(bm, (-0.03, -0.3, zc + WHEEL_R + 0.005), (0.03, 0.3, zc + WHEEL_R + 0.05))                    # longeron
    box(bm, (-side * 0.14 - 0.06, -0.1, zc + WHEEL_R + 0.0), (-side * 0.14 + 0.06, 0.1, SKIRT_Z - 0.0))  # bras vers la caisse
    xo = side * (RAIL_R + 2 * WHEEL_R * small + 0.02)
    box(bm, (xo - 0.013, -0.06, -0.15), (xo + 0.013, 0.06, 0.12))                                     # étrier extérieur
    box(bm, (min(xo, -side * 0.05), -0.06, -(RAIL_R + 2 * WHEEL_R * small + 0.03)), (max(xo, -side * 0.05), 0.06, -(RAIL_R + 2 * WHEEL_R * small + 0.005)))
    f = new_object(f"{node.name}_Frame", bm, [mats["frame"]])
    bevel(f, 0.008, 2, 30)
    f.parent = node
    return node


def build_coupler(mat):
    bm = bmesh.new()
    box(bm, (-0.07, REAR_Y - 0.3, SKIRT_Z - 0.06), (0.07, REAR_Y + 0.05, SKIRT_Z + 0.02))
    box(bm, (-0.11, REAR_Y - 0.36, SKIRT_Z - 0.09), (0.11, REAR_Y - 0.28, SKIRT_Z + 0.05))
    for y in (BOGIE_F, BOGIE_R):
        box(bm, (-RAIL_GAUGE / 2 + 0.1, y - 0.05, SKIRT_Z - 0.05), (RAIL_GAUGE / 2 - 0.1, y + 0.05, SKIRT_Z + 0.005))
    o = new_object("Chassis", bm, [mat])
    bevel(o, 0.01, 2, 30)
    return o


# ---------------------------------------------------------------------------
# Le tronçon de rail : deux tubes, une poutre centrale, des traverses en trapèze.

def build_track(mat):
    root = bpy.data.objects.new("Track", None)
    bpy.context.scene.collection.objects.link(root)
    OBJECTS.append(root)
    y0, y1 = -2.45, 2.45
    bm = bmesh.new()
    for x in (-RAIL_GAUGE / 2, RAIL_GAUGE / 2):
        tube(bm, [(x, y0, 0), (x, y1, 0)], RAIL_R, 24)
    tube(bm, [(0, y0 + 0.1, -SPINE_DROP), (0, y1 - 0.1, -SPINE_DROP)], SPINE_R, 28)
    zb = -(SPINE_DROP - SPINE_R) - 0.03
    for ty in (-1.85, -0.62, 0.62, 1.85, y0 + 0.04, y1 - 0.04):
        end = abs(abs(ty) - 2.41) < 0.05
        s = 0.055
        for side in (-1, 1):
            xr = side * RAIL_GAUGE / 2
            tube(bm, [(xr, ty, -RAIL_R * 0.6), (xr, ty, -0.12), (side * 0.32, ty, zb)], s / 2, 4)
        tube(bm, [(-0.34, ty, zb), (0.34, ty, zb)], s / 2, 4)
        # collier autour de la poutre, patins sous les tubes
        tube(bm, [(0, ty - 0.05, -SPINE_DROP), (0, ty + 0.05, -SPINE_DROP)], SPINE_R + 0.022, 28)
        for side in (-1, 1):
            box(bm, (side * RAIL_GAUGE / 2 - 0.05, ty - 0.06, -RAIL_R - 0.04), (side * RAIL_GAUGE / 2 + 0.05, ty + 0.06, -RAIL_R + 0.01))
        if not end:
            # pied carré jusqu'au socle
            box(bm, (-0.09, ty - 0.09, BASE_Z), (0.09, ty + 0.09, -SPINE_DROP - SPINE_R + 0.01))
            box(bm, (-0.2, ty - 0.2, BASE_Z), (0.2, ty + 0.2, BASE_Z + 0.06))
    o = new_object("TrackSection", bm, [mat], smooth=True)
    sharp(o, 40)
    o.parent = root
    return root


# ---------------------------------------------------------------------------
# La livrée : chaque face projetée selon son orientation dans son rectangle
# d'une texture carrée, à pixels par mètre fixes ; puis peinte en numpy dans
# les mètres du wagon.

SIZE = 2048
PPM = 400.0          # 2,5 mm par texel
PANEL = {            # (u0, v0) en pixels ; (axe a, axe b) en mètres
    "left": (8, 8), "right": (8, 392), "top": (8, 776), "bottom": (8, 1424),
    "front": (1320, 8), "rear": (1320, 392),
}
A0 = {"y": REAR_Y - 0.03, "x": -HALF_W - 0.04, "z": SKIRT_Z - 0.04}
B_TOP = WALL_TOP + 0.06   # le haut des rectangles de flanc


def region_of(n, c):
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
        n = (mw.to_3x3() @ p.normal).normalized()
        r = region_of(n, p.center)
        for li in p.loop_indices:
            co = mw @ me.vertices[me.loops[li].vertex_index].co
            u, v = to_px(r, co)
            uv.data[li].uv = (u / SIZE, 1 - v / SIZE)


def smooth(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


E = 0.0035   # les bords adoucis sur 3,5 mm


def band(v, a, b):
    return smooth(a - E, a + E, v) * (1 - smooth(b - E, b + E, v))


def paint_livery():
    """Chaque texel connaît sa place sur le wagon, en mètres ; la livrée est de
    l'arithmétique sur ces places."""
    C = {k: np.array(srgb_to_lin(hexcol(v))) for k, v in {
        "orange": "#ff7f10", "deep": "#f26a06", "light": "#ffae45", "yellow": "#ffe500",
        "pin": "#d9d7f0", "black": "#0c0c0e", "under": "#141416"}.items()}
    img = np.zeros((SIZE, SIZE, 3))
    img[:] = C["orange"]
    vv, uu = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64) + 0.5

    def paste(region, w, h, fn):
        u0, v0 = PANEL[region]
        u1, v1 = int(u0 + w * PPM), int(v0 + h * PPM)
        sl = (slice(int(v0), min(SIZE, v1)), slice(int(u0), min(SIZE, u1)))
        a = (uu[sl] - u0) / PPM
        b = (vv[sl] - v0) / PPM
        img[sl] = fn(a, b)

    yl = NOSE_TIP - REAR_Y + 0.1

    def side(a, b):
        y = a + A0["y"]
        z = B_TOP - b
        col = np.broadcast_to(C["orange"], y.shape + (3,)).copy()
        t = np.clip((y - TUB_FRONT) / (NOSE_TIP - TUB_FRONT), 0, 1)
        pz = 0.73 - 0.17 * t * t * (3 - 2 * t)   # pin_z, en tableau
        below = 1 - smooth(pz - 0.014 - E, pz - 0.014 + E, z)
        # bande jaune sur la cuve, terminée en arrondi devant le passage de roue
        r = 0.13
        end = TUB_FRONT - 0.03
        cz = np.clip(z, FLOOR_Z + r, pz - 0.014 - r)
        d = np.hypot(np.maximum(y - (end - r), 0), z - cz) - r
        yel = (1 - smooth(-E, E, d)) * below
        nose = below * smooth(end - 0.15 - E, end - 0.15 + E, y) * (1 - yel)
        col = col * (1 - nose[..., None]) + C["deep"] * nose[..., None]
        col = col * (1 - yel[..., None]) + C["yellow"] * yel[..., None]
        pin = band(z, pz - 0.009, pz + 0.009)
        col = col * (1 - pin[..., None]) + C["pin"] * pin[..., None]
        # jupe et intérieur du passage de roue : noirs
        sk = (1 - smooth(FLOOR_Z + 0.004 - E, FLOOR_Z + 0.004 + E, z)) * (1 - smooth(TUB_FRONT - E, TUB_FRONT + E, y))
        well = 1 - smooth(ARCH["R"] + 0.004 - E, ARCH["R"] + 0.004 + E, np.hypot(y - ARCH["y"], z - ARCH["z"]))
        dk = np.maximum(sk, well * smooth(TUB_FRONT - 0.06, TUB_FRONT - 0.04, y))
        return col * (1 - dk[..., None]) + C["black"] * dk[..., None]

    def top(a, b):
        y = a + A0["y"]
        x = b + A0["x"]
        col = np.broadcast_to(C["orange"], y.shape + (3,)).copy()
        r = np.abs(x) / np.maximum(y + 0.6, 0.1)
        w = 0.0025
        c = np.broadcast_to(C["light"], y.shape + (3,)).copy()
        for edge, key in ((0.055, "yellow"), (0.15, "orange"), (0.215, "yellow"), (0.29, "deep")):
            m = smooth(edge - w, edge + w, r)[..., None]
            c = c * (1 - m) + C[key] * m
        on = smooth(TUB_FRONT + 0.03 - E, TUB_FRONT + 0.03 + E, y)[..., None]
        col = col * (1 - on) + c * on
        lip = smooth(NOSE_TIP - 0.03 - E, NOSE_TIP - 0.03 + E, y)[..., None]
        return col * (1 - lip) + C["pin"] * lip

    def front(a, b):
        z = B_TOP - b
        col = np.broadcast_to(C["deep"], z.shape + (3,)).copy()
        lip = band(z, 0.0, LOWER(NOSE_TIP) + 0.03)[..., None]
        return col * (1 - lip) + C["pin"] * lip

    paste("left", yl, B_TOP - A0["z"], side)
    paste("right", yl, B_TOP - A0["z"], side)
    paste("top", yl, 2 * HALF_W + 0.1, top)
    paste("bottom", yl, 2 * HALF_W + 0.1, lambda a, b: np.broadcast_to(C["under"], a.shape + (3,)).copy())
    paste("front", 2 * HALF_W + 0.1, B_TOP - A0["z"], front)
    paste("rear", 2 * HALF_W + 0.1, B_TOP - A0["z"], lambda a, b: np.broadcast_to(C["orange"], a.shape + (3,)).copy())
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
# La mise en scène de la photo : socle noir brillant, mur blanc, lumière douce.

VIEW = {   # œil, visée, focale (mm)
    "photo": ((3.75, 2.05, 2.55), (0.0, 0.05, 0.32), 28),
    "side": ((7.5, 0.25, 0.75), (0.0, 0.25, 0.45), 50),
    "front34": ((2.6, 4.4, 1.5), (0.0, 0.4, 0.45), 35),
    "rear34": ((-2.8, -4.6, 2.2), (0.0, -0.4, 0.6), 35),
    "top": ((0.01, 0.25, 7.0), (0.0, 0.25, 0.0), 40),
    "seats": ((2.0, -2.6, 2.4), (0.0, -0.6, 0.85), 35),
    "wheel": ((1.7, 1.15, 0.35), (0.65, 0.62, 0.18), 45),
}


def stage():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.82, 0.83, 0.86, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    scene.world = world
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=12)
    floor = new_object("stage_floor", bm, [material("stage_black", (0.008, 0.008, 0.009), 0.06)])
    floor.location.z = BASE_Z
    OBJECTS.remove(floor)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=12)
    wall = new_object("stage_wall", bm, [material("stage_white", (0.78, 0.78, 0.8), 0.9)])
    wall.rotation_euler = (0, rad(90), 0)
    wall.location = (-3.2, 0, 3)
    OBJECTS.remove(wall)
    for name, loc, size, energy in (("key", (2.5, 3.0, 5.0), 4.0, 900), ("fill", (4.5, -2.5, 2.5), 5.0, 350), ("top", (-1.0, 0.0, 6.0), 6.0, 500)):
        L = bpy.data.lights.new(name, "AREA")
        L.size = size
        L.energy = energy
        o = bpy.data.objects.new(name, L)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 0.4)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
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
    scene.view_settings.exposure = -0.35
    scene.render.resolution_x, scene.render.resolution_y = RES
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    return cam


def shoot(cam, where, names):
    os.makedirs(where, exist_ok=True)
    for name in names:
        eye, at, lens = VIEW[name]
        cam.location = eye
        cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        bpy.context.scene.render.filepath = os.path.join(where, f"{name}.jpg")
        bpy.ops.render.render(write_still=True)
        log("picture", bpy.context.scene.render.filepath)


# ---------------------------------------------------------------------------

def export(path, roots):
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
    paint = material("Paint", (1, 1, 1) if tex else clay, 0.32, coat=0.5, image=tex)
    shell = material("Shell", lin("#ff7f10") if tex else clay, 0.4, coat=0.3)
    dark = material("Skirt", lin("#0c0c0e"), 0.55)
    mats = {
        "tyre": material("Tyre", lin("#1d1e22"), 0.65),
        "copper": material("Copper", lin("#c9682f"), 0.28, 0.95),
        "hub": material("Hub", lin("#a2a6ab"), 0.4, 0.6),
        "frame": material("Frame", lin("#0e0e10"), 0.45, 0.3),
    }
    seat = material("Seat", lin("#111113"), 0.6)
    restr = material("Restraint", lin("#0b0b0c"), 0.35, 0.3)
    track_mat = material("Track", lin("#14b4e2") if tex else (0.5, 0.6, 0.65), 0.42)

    root = bpy.data.objects.new("Wagon", None)
    bpy.context.scene.collection.objects.link(root)
    OBJECTS.append(root)

    nose = build_nose([paint])
    tub = build_tub(paint, shell, dark)
    for o in [nose] + tub:
        o.parent = root
    surf = Surface([nose] + tub[:2])
    loc, _ = surf.hit((0.0, 1.2, 3.0), (0, 0, -1))
    log("nose top at y=1.2:", f"{loc.z:.3f} m" if loc else "missed")
    for o in build_seats(shell, seat) + [build_restraints(restr), build_coupler(mats["frame"])]:
        o.parent = root
    for tag, y in (("F", BOGIE_F), ("R", BOGIE_R)):
        for side in (-1, 1):
            build_bogie(tag, y, side, root, mats)
    for o in [nose] + tub[:2]:
        lay_uv(o)
    build_track(track_mat)
    log("triangles:", count_triangles())
    export(os.path.join(OUT, "wagon.glb"), [root])
    if CHECK:
        cam = stage()
        shoot(cam, CHECK, VIEWS.split(",") if VIEWS else list(VIEW))
    log("done")


main()
