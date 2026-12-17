"""
Tiberian Fallout – Nod Obelisk of Light (NAOBEL), hybrid Higgsfield PBR + precision Blender rig.

Combines neutral-lit Higgsfield PBR sub-assemblies (``blender/sources/NAOBEL/dome.glb``,
``blade.glb``, and ``shaft.glb``) with precision Blender components (chamfered 2x2 concrete
footing with expansion joints, ``RemapDelta`` hexagonal front Nod emblem plate, open
hollow ``Socket`` with ``RemapTrim`` collar band, ``RemapTrim`` crescent blade inner bevel,
sprung hydraulic blade strut, faceted ``RemapCrystal`` laser crystal + side shard cradled
inside the twin apex prongs, ``Flash`` tip discharge node, ``CrystalGlow`` /
``ChargeGlow`` / ``BandGlow`` additive halos, and blinking upper-tier ``DomeLamp*`` beacons).

Nodes:
    Flash        glow at the crystal's tip where the laser beam leaves (Fire)
    Blade        sweeping crescent sickle with its sprung strut (rises & swings in Build)
    Tower        leaning obelisk frame (static)
    TowerLift    slides the shaft up along its leaning axis in Build
    CrystalGlow  additive halo around the crystal (swells in Fire)
    ChargeGlow   additive glow hugging the full front cooling-fin rail (Fire)
    BandGlow     additive glow around the socket band (Idle)
    DomeLamp0/1  upper-tier dome beacon housings (Build) + lights (Idle)

Animations (glTF clips, strict channel isolation):
    Build    one-shot, 2.4 s (72 frames): footing and dome rise, blade rises and swings
             out, shaft slides up out of open socket, crystal emerges from head cradle
    Idle     loop, 2.0 s (60 frames): socket band pulses, dome lamps blink
    Fire     one-shot, 1.2 s (36 frames): charge glow sweeps up rail, crystal halo swells,
             discharges in a flash at tip, returns to rest

Run headless:

    blender -b --factory-startup --python blender/NAOBEL.py [-- --preview <dir>]

Units: 1 = one map cell. Blender Z is up; -Y is the front (glTF +Z). The 2x2 cells of
the foundation are centred at (±0.5, ±0.5); origin in the middle on the ground.
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import GAPILE as kit  # noqa: E402
import hybrid  # noqa: E402
import nodstructure as nb  # noqa: E402

PROJECT = os.path.dirname(HERE)
OUT = os.path.join(PROJECT, 'public', 'models', 'NAOBEL.glb')
BLEND = os.path.join(HERE, 'NAOBEL.blend')
DOME_SRC = os.path.join(hybrid.SOURCES_DIR, 'NAOBEL', 'dome.glb')
BLADE_SRC = os.path.join(hybrid.SOURCES_DIR, 'NAOBEL', 'blade.glb')
SHAFT_SRC = os.path.join(hybrid.SOURCES_DIR, 'NAOBEL', 'shaft.glb')

box, cylinder, sphere, beam = kit.box, kit.cylinder, kit.sphere, kit.beam
HIDDEN = kit.HIDDEN
UP = Vector((0, 0, 1))

BUILD_END = 72
FIRE_FRAMES = 36
FOOTING = 0.045
C = Vector((-0.18, -0.18, 0.0))  # dome center (front-left so blade & lean sweep back-right)

# Dome scaling (raw dome ~1.83 x 1.90 x 0.903)
DOME_SCALE_XY = 0.76
DOME_SCALE_Z = 0.56
DOME_HEIGHT = 0.9034 * DOME_SCALE_Z
DOME_TOP = FOOTING + DOME_HEIGHT

# Crescent blade polar remap targets around dome center C (degrees from +X, clockwise)
BLADE_FROM_DEG = 212.0
BLADE_TO_DEG = 24.0
BLADE_SCALE_Z = 1.20
BLADE_Z_BASE = FOOTING + 0.31

# Obelisk lean direction (back-right, over the crescent blade) and angle
LEAN_TO = math.radians(64.0)
LEAN = math.radians(27.0)
D = Vector((math.cos(LEAN_TO), math.sin(LEAN_TO), 0.0))
SOCKET_TOP = DOME_TOP + 0.052
FOOT = C + Vector((0.0, 0.0, SOCKET_TOP - 0.025))

# Shaft scaling (raw shaft height 1.891, base -0.9409 .. top +0.9501)
SHAFT_SCALE_XY = 0.62
SHAFT_SCALE_Z = 0.82
SHAFT_Z_BASE = -0.22
SHAFT_RAW_ZMIN = -0.9409
SHAFT_RAW_H = 1.8910
SHAFT_H = SHAFT_RAW_H * SHAFT_SCALE_Z
SHAFT_CRADLE_Z = SHAFT_Z_BASE + 0.887 * SHAFT_H   # ~1.155
SHAFT_PRONG_TOP_Z = SHAFT_Z_BASE + SHAFT_H         # ~1.331
CRYSTAL = (SHAFT_CRADLE_Z - 0.015, SHAFT_CRADLE_Z + 0.240)  # (1.140, 1.395): nestled in prongs

FOOT_CONCRETE = '#525357'

# Polycount & GLB size budgets (target 6,000-14,000 tris, <= 2.5 MB)
DOME_TRIS = 3_100
BLADE_TRIS = 2_400
SHAFT_TRIS = 3_100
MAX_BYTES = 2_500_000
MAX_TRIS = 14_000


# --------------------------------------------------------------------------- helpers

def _raycast_surface(target_obj, origin, direction):
    """Casts a ray onto ``target_obj`` in its local space."""
    ok, loc, norm, _ = target_obj.ray_cast(Vector(origin), Vector(direction).normalized())
    if ok:
        return loc, norm.normalized()
    ok2, loc2, norm2, _ = target_obj.closest_point_on_mesh(Vector(origin))
    return (loc2, norm2.normalized()) if ok2 else (Vector(origin), UP.copy())


def _decimate_preserve_normals(obj, max_tris):
    """Collapse-decimates ``obj`` to ``max_tris`` while preserving original outward face
    winding on open/non-manifold PBR sub-assemblies (avoids ``recalc_face_normals`` flips)."""
    obj.data.calc_loop_triangles()
    for _pass in range(3):
        obj.data.calc_loop_triangles()
        current = len(obj.data.loop_triangles)
        if current <= max_tris:
            break
        ratio = max(0.01, min(1.0, (max_tris / current) * (0.98 if _pass > 0 else 1.0)))
        mod = obj.modifiers.new('DecimateBudget', 'DECIMATE')
        mod.decimate_type = 'COLLAPSE'
        mod.use_collapse_triangulate = False
        mod.ratio = ratio
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.data.validate(verbose=False)

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    obj.data.validate(verbose=False)
    obj.data.update()
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def _prepare_pbr_material(obj, name):
    """Renames primary imported PBR material, enforces opaque rendering, enables
    backface culling, and sets ``nodColour = '#ffffff'`` so house tints preserve textures."""
    if not obj.data.materials or obj.data.materials[0] is None:
        return
    mat = obj.data.materials[0]
    mat.name = name
    mat.use_backface_culling = True
    mat.surface_render_method = 'DITHERED'
    mat['nodColour'] = '#ffffff'
    if mat.use_nodes and mat.node_tree:
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            alpha = bsdf.inputs.get('Alpha')
            if alpha:
                for link in list(alpha.links):
                    mat.node_tree.links.remove(link)
                alpha.default_value = 1.0


def _materials():
    """Creates Nod dark steel, baked concrete, Remap*, Lamp*, and additive Glow* materials."""
    m = nb.materials()
    m.update({
        'remap_delta': hybrid.make_remap_material(
            'RemapDelta', '#c42a1c', roughness=0.40, metallic=0.30, nod_accent=True,
        ),
        'remap_trim': hybrid.make_remap_material(
            'RemapTrim', '#c42a1c', roughness=0.42, metallic=0.35, nod_accent=True,
        ),
        'remap_crystal': hybrid.make_remap_material(
            'RemapCrystal',
            '#c42a1c',
            roughness=0.14,
            metallic=0.15,
            nod_accent=True,
        ),
    })
    return m


def _place(obj, at, normal):
    """Places an object built around origin (face +Z, top +Y) flush onto surface at ``at``."""
    n = Vector(normal).normalized()
    x = UP.cross(n)
    x = x.normalized() if x.length > 1e-6 else Vector((1, 0, 0))
    y = n.cross(x)
    mat = Matrix((x, y, n)).transposed().to_4x4()
    mat.translation = Vector(at)
    obj.matrix_world = mat @ obj.matrix_world
    return obj


def _along(obj, a, b):
    """Orients a unit-Z cylinder between endpoints ``a`` and ``b``."""
    a, b = Vector(a), Vector(b)
    obj.location = (a + b) / 2
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = (b - a).to_track_quat('Z', 'Y')
    return obj


def _hexagon(r):
    """Point-top hexagon matching the sculpted bezel on dome.glb."""
    return [(r * math.cos(math.pi / 6 + math.pi / 3 * k), r * math.sin(math.pi / 6 + math.pi / 3 * k)) for k in range(6)]


def _delta(s):
    return [(0, s), (-s * 0.866, -s / 2), (s * 0.866, -s / 2)]


def _rotated(points, angle, centre):
    ca, sa = math.cos(angle), math.sin(angle)
    return [
        (
            centre.x + (x - centre.x) * ca - (y - centre.y) * sa,
            centre.y + (x - centre.x) * sa + (y - centre.y) * ca,
        )
        for x, y in points
    ]


def _hollow_collar(name, mat, centre, outer_bot, outer_top, inner_bot, inner_top, z0, z1, angle, bevel=0.004, chamfer=0.24):
    """Builds a watertight hollow chamfered octagonal collar ring between inner & outer walls."""
    ob = _rotated(nb.chamfered(centre.x, centre.y, outer_bot, outer_bot, outer_bot * chamfer), angle, centre)
    ot = _rotated(nb.chamfered(centre.x, centre.y, outer_top, outer_top, outer_top * chamfer), angle, centre)
    ib = _rotated(nb.chamfered(centre.x, centre.y, inner_bot, inner_bot, inner_bot * chamfer), angle, centre)
    it = _rotated(nb.chamfered(centre.x, centre.y, inner_top, inner_top, inner_top * chamfer), angle, centre)
    sections = [
        [Vector((*p, z0)) for p in ob],
        [Vector((*p, z1)) for p in ot],
        [Vector((*p, z1)) for p in it],
        [Vector((*p, z0)) for p in ib],
        [Vector((*p, z0)) for p in ob],
    ]
    # Close loop by repeating first point of each ring
    sections = [ring + [ring[0]] for ring in sections]
    obj = nb.loft(name, sections, lambda _i, _k: mat, cap=None)
    if bevel:
        mod = obj.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(35)
        mod.harden_normals = True
    return obj


# --------------------------------------------------------------------------- footing

def build_footing(m, root):
    """Builds the chamfered 2x2 concrete footing pad with steel edge trim and expansion joints."""
    body = nb.concrete(
        'Footing',
        [
            nb.prism(
                'FootingSlab',
                m['steel'],
                nb.chamfered(0, 0, 1.92, 1.92, 0.46),
                nb.chamfered(0, 0, 1.86, 1.86, 0.44),
                0.0,
                FOOTING,
                bevel=0.006,
            ),
        ],
        root,
        FOOT_CONCRETE,
    )
    parts = [
        nb.prism(
            'FootingDirt',
            m['dirt'],
            nb.chamfered(0, 0, 2.02, 2.02, 0.50),
            nb.chamfered(0, 0, 2.02, 2.02, 0.50),
            0.0,
            0.008,
            bevel=0,
        ),
        nb.prism(
            'FootingCurb',
            m['nplate_dark'],
            nb.chamfered(0, 0, 1.94, 1.94, 0.47),
            nb.chamfered(0, 0, 1.90, 1.90, 0.45),
            0.006,
            0.022,
            bevel=0.002,
        ),
    ]
    for k, (a, b) in enumerate((
        ((0.42, -0.90), (0.42, 0.90)),
        ((-0.90, 0.42), (0.90, 0.42)),
        ((0.42, -0.42), (0.90, -0.42)),
        ((-0.42, 0.42), (-0.42, 0.90)),
    )):
        parts.append(beam(f'Joint{k}', m['nplate_dark'], (*a, FOOTING), (*b, FOOTING), 0.016, 0.006))
    return body, kit.merge('FootingDetails', parts)


# --------------------------------------------------------------------------- dome

def build_dome(m):
    """Imports ``dome.glb``, aligns the front hex mount to -Y, decimates to budget,
    and attaches the ``RemapDelta`` Nod emblem, open hollow armored socket, and ``RemapTrim`` collar."""
    col = kit.collection()
    dome = hybrid.import_source(DOME_SRC, 'Dome', col)

    # Raw dome has front-diagonal hex mounts at 225° and 315°; yaw -45° puts 315° -> 270° (-Y front)
    raw_zmin = min(v.co.z for v in dome.data.vertices)
    dome.data.transform(
        Matrix.Translation((C.x, C.y, FOOTING))
        @ Matrix.Diagonal((DOME_SCALE_XY, DOME_SCALE_XY, DOME_SCALE_Z, 1.0))
        @ Matrix.Translation((0.0, 0.0, -raw_zmin))
        @ Matrix.Rotation(math.radians(-45.0), 4, 'Z')
    )
    dome.data.update()
    _prepare_pbr_material(dome, 'NodDomePBR')
    _decimate_preserve_normals(dome, DOME_TRIS)
    hybrid.normalize_textures(dome, max_size=1024)

    details = []
    # Raycast onto the front (-Y) flat hex interior and mount centered RemapDelta emblem
    p_panel, _ = _raycast_surface(dome, (C.x, C.y - 1.5, FOOTING + 0.130), (0.0, 1.0, 0.0))
    n_front = Vector((0.0, -0.878, 0.478)).normalized()
    dz_hex = 0.214 - p_panel.z
    p_front = Vector((C.x, p_panel.y + dz_hex * (n_front.z / abs(n_front.y)), 0.214))
    emblem = [
        nb.prism('PlateFrame', m['nplate_dark'], _hexagon(0.136), _hexagon(0.128), -0.012, 0.010, bevel=0.002),
        nb.prism('Plate', m['remap_delta'], _hexagon(0.118), _hexagon(0.110), 0.002, 0.018, bevel=0.002),
        nb.prism('Delta', m['nplate_dark'], _delta(0.070), _delta(0.066), 0.014, 0.024, bevel=0),
        nb.prism('DeltaInner', m['remap_delta'], _delta(0.031), _delta(0.028), 0.016, 0.028, bevel=0),
    ]
    for k, (hx, hy) in enumerate(_hexagon(0.124)):
        emblem.append(cylinder(f'PlateBolt{k}', m['nsteel'], 0.008, 0.010, (hx, hy, 0.010), segments=6, bevel=0))
    details += [_place(obj, p_front + n_front * 0.008, n_front) for obj in emblem]

    # Cap the secondary -X hex mount with a dark armored steel junction cover
    p_side_hit, _ = _raycast_surface(dome, (C.x - 1.5, C.y, FOOTING + 0.130), (1.0, 0.0, 0.0))
    n_side = Vector((-0.878, 0.0, 0.478)).normalized()
    dz_side = 0.214 - p_side_hit.z
    p_side = Vector((p_side_hit.x + dz_side * (n_side.z / abs(n_side.x)), C.y, 0.214))
    side_cap = [
        nb.prism('SideCap', m['nplate_dark'], _hexagon(0.134), _hexagon(0.124), -0.012, 0.016, bevel=0.002),
        nb.prism('SideCapBoss', m['nsteel'], _hexagon(0.068), _hexagon(0.058), 0.014, 0.024, bevel=0.002),
    ]
    details += [_place(obj, p_side + n_side * 0.008, n_side) for obj in side_cap]

    # Open hollow armored socket collar (inner 0.525->0.485 clears 27-deg tilted shaft cleanly) + well floor
    turn = LEAN_TO - math.pi / 2
    details.append(
        _hollow_collar(
            'Socket',
            m['nplate_dark'],
            C,
            outer_bot=0.580,
            outer_top=0.535,
            inner_bot=0.525,
            inner_top=0.485,
            z0=DOME_TOP - 0.056,
            z1=SOCKET_TOP,
            angle=turn,
            bevel=0.004,
            chamfer=0.24,
        ),
    )
    details.append(
        nb.prism(
            'SocketWellFloor',
            m['dark'],
            _rotated(nb.chamfered(C.x, C.y, 0.520, 0.520, 0.520 * 0.24), turn, C),
            _rotated(nb.chamfered(C.x, C.y, 0.520, 0.520, 0.520 * 0.24), turn, C),
            DOME_TOP - 0.095,
            DOME_TOP - 0.070,
            bevel=0,
        ),
    )
    # Hollow RemapTrim collar wrapping cleanly outside Socket perimeter
    details.append(
        _hollow_collar(
            'SocketBand',
            m['remap_trim'],
            C,
            outer_bot=0.595,
            outer_top=0.575,
            inner_bot=0.525,
            inner_top=0.520,
            z0=DOME_TOP - 0.018,
            z1=DOME_TOP + 0.024,
            angle=turn,
            bevel=0.002,
            chamfer=0.24,
        ),
    )
    return dome, kit.merge('DomeDetails', details, C)


# --------------------------------------------------------------------------- crescent blade

def _remap_blade_arc(blade_obj):
    """Smoothly unwraps raw blade polar arc (~205°..-60°) into a tight dome-hugging spiral
    from 212° (horn inside 2x2 pad) to 24° (right scythe point), keeping all verts within ±1.0."""
    pts = [v.co for v in blade_obj.data.vertices]

    def raw_cw_offset(x, y):
        ang = math.degrees(math.atan2(y, x))
        return (215.0 - ang) % 360.0

    cws = [raw_cw_offset(v.x, v.y) for v in pts]
    cw_min, cw_max = min(cws), max(cws)
    target_span = BLADE_FROM_DEG - BLADE_TO_DEG  # 188°

    for v in blade_obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        r = math.hypot(x, y)
        if r < 1e-5:
            continue
        t = (raw_cw_offset(x, y) - cw_min) / max(1e-5, cw_max - cw_min)
        new_ang = math.radians(BLADE_FROM_DEG - t * target_span)
        # Spiral inward on left/back to hug dome & stay inside X >= -1.0, clear SocketBand on back arch, flare to right tip
        r_scaled = r * (0.76 + 0.13 * (math.sin(math.pi * t) ** 2) + 0.27 * (t ** 1.35))
        z_arch = z * BLADE_SCALE_Z + BLADE_Z_BASE + 0.10 * math.sin(math.pi * t) - 0.11 * (t ** 2.2)
        v.co = Vector((C.x + r_scaled * math.cos(new_ang), C.y + r_scaled * math.sin(new_ang), max(FOOTING + 0.04, z_arch)))

    blade_obj.data.update()


def _smooth_series(values, passes=1):
    out = list(values)
    for _ in range(passes):
        nxt = [out[0]]
        for i in range(1, len(out) - 1):
            nxt.append(0.25 * out[i - 1] + 0.50 * out[i] + 0.25 * out[i + 1])
        nxt.append(out[-1])
        out = nxt
    return out


def build_blade(m, dome_obj):
    """Imports ``blade.glb``, remaps its spiral sweep around the dome within the 2x2 cell
    bounds, samples a polar-smoothed inner-upper bevel guide directly on ``BladeShell``
    (independent of concrete dome ribs), decimates preserving normals, anchors a sleek
    ``RemapTrim`` edge onto the decimated mesh, and attaches the sprung hydraulic strut."""
    col = kit.collection()
    shell = hybrid.import_source(BLADE_SRC, 'BladeShell', col)
    _prepare_pbr_material(shell, 'NodBladePBR')
    _remap_blade_arc(shell)

    # Sample the smooth inner-upper bevel lip at a uniform radial offset from r_min (no stepped shield elbow)
    dense_pts = [v.co.copy() for v in shell.data.vertices]
    steps = 64
    raw_guide = []
    for i in range(steps + 1):
        t = 0.09 + 0.81 * (i / steps)
        ang = math.radians(BLADE_FROM_DEG - t * (BLADE_FROM_DEG - BLADE_TO_DEG))
        near = []
        for p in dense_pts:
            dp = p - Vector((C.x, C.y, 0.0))
            pa = math.atan2(dp.y, dp.x)
            diff = (pa - ang + math.pi) % (2 * math.pi) - math.pi
            if abs(diff) < math.radians(3.5):
                near.append((math.hypot(dp.x, dp.y), p))
        if not near:
            continue
        r_min = min(r for r, _ in near)
        band = sorted((p for r, p in near if r_min + 0.022 <= r <= r_min + 0.056), key=lambda p: p.z)
        if not band:
            band = sorted((p for r, p in near if r <= r_min + 0.060), key=lambda p: p.z)
        pick = band[min(len(band) - 1, int(len(band) * 0.88))]
        raw_guide.append((t, ang, math.hypot(pick.x - C.x, pick.y - C.y), pick.z))

    _decimate_preserve_normals(shell, BLADE_TRIS)
    hybrid.normalize_textures(shell, max_size=1024)

    parts = [shell]
    if len(raw_guide) >= 4:
        angs = [g[1] for g in raw_guide]
        gr = _smooth_series([g[2] for g in raw_guide], passes=5)
        gz = _smooth_series([g[3] for g in raw_guide], passes=5)
        trim_sections = []
        n_pts = len(raw_guide)
        for idx, (ang, rr, zz) in enumerate(zip(angs, gr, gz)):
            dir_r = Vector((math.cos(ang), math.sin(ang), 0.0))
            target = Vector((C.x + rr * dir_r.x, C.y + rr * dir_r.y, zz))
            ok, surf_p, _surf_n, _ = shell.closest_point_on_mesh(target)
            if not ok:
                continue
            # Taper smoothly from tucked-inside ends out to a crisp 1.2 cm proud bevel edge
            taper = min(1.0, idx / 6.0, (n_pts - 1 - idx) / 7.0)
            proud = 0.012 * taper
            embed = 0.038
            thick = 0.25 + 0.75 * taper
            ring = [
                surf_p - dir_r * proud + UP * (0.011 * thick),
                surf_p + dir_r * embed + UP * (0.014 * thick),
                surf_p + dir_r * embed - UP * (0.016 * thick),
                surf_p - dir_r * (proud * 0.85) - UP * (0.008 * thick),
            ]
            trim_sections.append(ring + [ring[0]])
        if len(trim_sections) >= 4:
            parts.append(nb.loft('BladeInnerTrim', trim_sections, lambda _i, _k: m['remap_trim'], cap=None))

    # Sprung hydraulic strut connecting the dome flank to the outer blade wing underside
    strut_ang = math.radians(BLADE_FROM_DEG - 0.84 * (BLADE_FROM_DEG - BLADE_TO_DEG))
    strut_dir = Vector((math.cos(strut_ang), math.sin(strut_ang), 0.0))
    blade_hit, _ = _raycast_surface(
        shell,
        (C.x + strut_dir.x * 0.86, C.y + strut_dir.y * 0.86, FOOTING + 0.01),
        (0.0, 0.0, 1.0),
    )
    top = blade_hit + UP * 0.015
    dome_hit, _ = _raycast_surface(
        dome_obj,
        (C.x + strut_dir.x * 1.1, C.y + strut_dir.y * 1.1, FOOTING + 0.14),
        (-strut_dir.x, -strut_dir.y, 0.0),
    )
    foot = dome_hit - strut_dir * 0.015
    axis = (top - foot).normalized()
    seg_len = (top - foot).length

    housing = _along(
        cylinder('StrutHousing', m['nplate_dark'], 0.038, 1.0, (0, 0, 0), segments=10, bevel=0.003),
        foot - axis * 0.02,
        foot + axis * (seg_len * 0.36),
    )
    housing.scale = (1.0, 1.0, seg_len * 0.38)
    rod = _along(cylinder('StrutRod', m['nsteel_light'], 0.013, 1.0, (0, 0, 0), segments=8, bevel=0), foot, top)
    rod.scale = (1.0, 1.0, seg_len)
    clevis = _along(
        cylinder('StrutClevis', m['nplate_dark'], 0.026, 1.0, (0, 0, 0), segments=8, bevel=0.003),
        top - axis * 0.06,
        top,
    )
    clevis.scale = (1.0, 1.0, 0.06)
    parts += [housing, rod, clevis]

    for j in range(6):
        q = foot.lerp(top, 0.32 + 0.078 * j)
        coil = _along(cylinder(f'StrutCoil{j}', m['nsteel'], 0.028, 1.0, (0, 0, 0), segments=10, bevel=0),
                      q, q + axis * 0.014)
        coil.scale = (1.0, 1.0, 0.014)
        parts.append(coil)

    return kit.merge('Blade', parts, C)


# --------------------------------------------------------------------------- obelisk shaft & crystal

def build_shaft(m):
    """Imports ``shaft.glb`` upright in local TowerLift space, decimates preserving
    outward normals, adds flush ``RemapTrim`` collar/head inlays and nestled ``RemapCrystal``."""
    col = kit.collection()
    shaft = hybrid.import_source(SHAFT_SRC, 'Shaft', col)
    shaft.data.transform(
        Matrix.Translation((0.0, 0.0, SHAFT_Z_BASE))
        @ Matrix.Diagonal((SHAFT_SCALE_XY, SHAFT_SCALE_XY, SHAFT_SCALE_Z, 1.0))
        @ Matrix.Translation((0.0, 0.0, -SHAFT_RAW_ZMIN))
    )
    shaft.data.update()
    _prepare_pbr_material(shaft, 'NodShaftPBR')
    _decimate_preserve_normals(shaft, SHAFT_TRIS)
    hybrid.normalize_textures(shaft, max_size=1024)

    # Flush RemapTrim side/back inlays at mid-collar & head crown (raycast onto shaft sides)
    z_collar = SHAFT_Z_BASE + 0.355 * SHAFT_H
    z_head = SHAFT_Z_BASE + 0.840 * SHAFT_H
    cx_hit, _ = _raycast_surface(shaft, (1.0, 0.0, z_collar), (-1.0, 0.0, 0.0))
    cy_hit, _ = _raycast_surface(shaft, (0.0, 1.0, z_collar), (0.0, -1.0, 0.0))
    hx_hit, _ = _raycast_surface(shaft, (1.0, 0.0, z_head), (-1.0, 0.0, 0.0))
    hy_hit, _ = _raycast_surface(shaft, (0.0, 1.0, z_head), (0.0, -1.0, 0.0))
    details = [
        box('CollarInlayXpos', m['remap_trim'], (0.008, 0.120, 0.020), (cx_hit.x - 0.001, 0.0, z_collar), bevel=0.002),
        box('CollarInlayXneg', m['remap_trim'], (0.008, 0.120, 0.020), (-cx_hit.x + 0.001, 0.0, z_collar), bevel=0.002),
        box('CollarInlayYpos', m['remap_trim'], (0.120, 0.008, 0.020), (0.0, cy_hit.y - 0.001, z_collar), bevel=0.002),
        box('HeadInlayXpos', m['remap_trim'], (0.008, 0.076, 0.016), (hx_hit.x - 0.001, 0.0, z_head), bevel=0.002),
        box('HeadInlayXneg', m['remap_trim'], (0.008, 0.076, 0.016), (-hx_hit.x + 0.001, 0.0, z_head), bevel=0.002),
        box('HeadInlayYpos', m['remap_trim'], (0.076, 0.008, 0.016), (0.0, hy_hit.y - 0.001, z_head), bevel=0.002),
    ]
    shaft_details = kit.merge('ShaftDetails', details)

    # Faceted RemapCrystal + small side shard cradled deeply inside twin steel prongs up to waist
    lo, tip = CRYSTAL
    mid = SHAFT_Z_BASE + 0.945 * SHAFT_H  # widest waist squarely inside open prong cradle (~1.245)

    def section(rx, ry):
        return [(rx * math.cos(math.pi / 3 * k), ry * math.sin(math.pi / 3 * k)) for k in range(6)]

    shard = nb.prism('CrystalShard', m['remap_crystal'], section(0.018, 0.015), section(0.0025, 0.0025), 0.0, 0.11, bevel=0.0015)
    shard.rotation_euler = (0.0, math.radians(-14), 0.0)
    shard.location = (-0.018, 0.015, mid - 0.055)
    crystal = kit.merge(
        'Crystal',
        [
            nb.prism('CrystalLow', m['remap_crystal'], section(0.020, 0.017), section(0.050, 0.042), lo, mid, bevel=0.002),
            nb.prism('CrystalHigh', m['remap_crystal'], section(0.050, 0.042), section(0.0035, 0.003), mid, tip, bevel=0.002),
            shard,
        ],
        Vector((0.0, 0.0, lo)),
    )
    return shaft, shaft_details, crystal


def _build_charge_glow(m, shaft_obj):
    """Builds ``ChargeGlow`` hugging the full front (-Y) cooling rail across both shaft segments."""
    fracs = (0.21, 0.30, 0.355, 0.42, 0.63, 0.84)
    sections = []
    origin = None
    for f in fracs:
        z_s = SHAFT_Z_BASE + f * SHAFT_H
        hit, _ = _raycast_surface(shaft_obj, (0.0, -1.0, z_s), (0.0, 1.0, 0.0))
        y_f = hit.y
        if origin is None:
            origin = Vector((0.0, y_f, z_s))
        ring = [
            Vector((-0.028, y_f - 0.010, z_s)),
            Vector((0.028, y_f - 0.010, z_s)),
            Vector((0.028, y_f + 0.004, z_s)),
            Vector((-0.028, y_f + 0.004, z_s)),
        ]
        sections.append(ring + [ring[0]])
    strip = nb.loft('ChargeStrip', sections, lambda _i, _k: m['glow_red'], cap=m['glow_red'])
    return kit.merge('ChargeGlow', [strip], origin or Vector((0.0, -0.11, 0.1)))


# --------------------------------------------------------------------------- build & animate

def build():
    """Assembles NAOBEL rig and keys Build, Idle, and Fire with strict channel isolation."""
    root = nb.start('NodObelisk', 'NodObelisk', BUILD_END)
    m = _materials()
    keys = kit.keys

    # ---- 1. Footing rises out of the ground (Build frames 0..8)
    base, dirt = build_footing(m, root)
    kit.parent(base, root)
    kit.parent(dirt, base)
    nb.rise(base, 0, 8, FOOTING + 0.02)

    # ---- 2. DomeGroup rises out of the footing (Build frames 4..18)
    dome_group = kit.parent(kit.empty('DomeGroup'), root)
    dome_body, dome_details = build_dome(m)
    kit.parent(dome_body, dome_group)
    kit.parent(dome_details, dome_body)
    nb.rise(dome_group, 4, 18, DOME_TOP + 0.08)

    # ---- 3. Crescent Blade rises and swings out around dome (Build frames 18..41)
    crescent = kit.parent(build_blade(m, dome_body), dome_group)
    rest_blade = Vector(crescent.location)
    keys(crescent, 'location', {0: rest_blade - UP * 0.80, 18: rest_blade - UP * 0.80, 34: rest_blade + UP * 0.01, 38: rest_blade})
    turned = Euler((0.0, 0.0, math.radians(80)))
    keys(crescent, 'rotation_euler', {0: turned, 18: turned, 37: Euler((0.0, 0.0, math.radians(-3))), 41: Euler((0.0, 0.0, 0.0))})

    # ---- 4. Leaning Obelisk Shaft + Crystal + Fire glows
    tower = kit.parent(kit.empty('Tower'), root)
    lift = kit.parent(kit.empty('TowerLift'), tower)
    sbody, sdetails, crystal = build_shaft(m)
    kit.parent(sbody, lift)
    kit.parent(sdetails, sbody)

    holder = kit.parent(kit.empty('CrystalHolder', (0.0, 0.0, CRYSTAL[0])), lift)
    kit.parent(crystal, holder)
    tip = Vector((0.0, 0.0, CRYSTAL[1]))
    waist = Vector((0.0, 0.0, SHAFT_Z_BASE + 0.945 * SHAFT_H))
    halo = kit.parent(
        kit.merge('CrystalGlow', [sphere('CrystalHalo', m['glow_red'], 0.040, waist, 14)], waist),
        holder,
    )
    halo.scale = (0.72, 0.72, 1.45)
    flash = kit.parent(nb.glow(m, 'Flash', tip, 0.072, 'glow_laser', balls=1), holder)
    charge = kit.parent(_build_charge_glow(m, sbody), lift)

    tower.location = FOOT
    tower.rotation_euler = Euler((-LEAN, 0.0, LEAN_TO - math.pi / 2))

    # Build: TowerLift slides along its leaning axis (24..56), CrystalHolder emerges (54..69)
    low = Vector((0.0, 0.0, -(SHAFT_CRADLE_Z + 0.45)))
    keys(lift, 'location', {0: low, 24: low, 52: Vector((0.0, 0.0, 0.01)), 56: Vector((0.0, 0.0, 0.0))})
    sunk = Vector((0.0, 0.0, -(CRYSTAL[1] - CRYSTAL[0] + 0.05)))
    rest_holder = Vector(holder.location)
    keys(holder, 'location', {0: rest_holder + sunk, 54: rest_holder + sunk, 66: rest_holder + Vector((0.0, 0.0, 0.01)), 69: rest_holder})

    hidden = Vector((HIDDEN,) * 3)
    flash.scale = hidden
    charge.scale = hidden

    # ---- 5. Dome lamps placed on upper tier clear of blade horn (Build housings, Idle lights)
    lights = []
    for k, ang_deg in enumerate((270.0 + 38.0, 270.0 - 34.0)):
        ang = math.radians(ang_deg)
        p, n = _raycast_surface(
            dome_body,
            (C.x + 0.65 * math.cos(ang), C.y + 0.65 * math.sin(ang), DOME_TOP + 0.14),
            (-0.45 * math.cos(ang), -0.45 * math.sin(ang), -0.85),
        )
        lights.append((nb.lamp(m, dome_body, f'DomeLamp{k}', tuple(p + n * 0.004), 'red', 44 + 4 * k), kit.flashes((k * 30, 8))))

    # ---- 6. BandGlow pulses in Idle around the SocketBand perimeter
    turn = LEAN_TO - math.pi / 2
    band = kit.parent(
        kit.merge(
            'BandGlow',
            [
                _hollow_collar(
                    'BandHalo',
                    m['glow_red'],
                    C,
                    outer_bot=0.625,
                    outer_top=0.605,
                    inner_bot=0.585,
                    inner_top=0.570,
                    z0=DOME_TOP - 0.022,
                    z1=DOME_TOP + 0.030,
                    angle=turn,
                    bevel=0,
                    chamfer=0.24,
                ),
            ],
            Vector((C.x, C.y, DOME_TOP - 0.022)),
        ),
        dome_body,
    )

    def throb(obj):
        frames = {}
        for f in range(0, kit.IDLE_END + 1, 3):
            t = (math.sin(2 * math.pi * f / kit.IDLE_END) + 1) / 2
            frames[f] = Vector((1.0, 1.0, 0.35 + 0.65 * t))
        frames[kit.IDLE_END] = frames[0]
        kit.keys(obj, 'scale', frames, 'LINEAR')

    nb.clips(lights, [(band, throb)])

    # ---- 7. Fire clip (ChargeGlow hugs & sweeps up full rail -> CrystalGlow swells moderately -> Flash -> rest)
    keys(
        charge,
        'scale',
        {
            0: hidden,
            1: Vector((1.0, 1.0, 0.04)),
            20: Vector((1.0, 1.0, 1.0)),
            24: Vector((1.0, 1.0, 1.02)),
            26: hidden,
            FIRE_FRAMES: hidden,
        },
        'LINEAR',
    )
    kit.to_track(charge, 'Fire')

    s_halo = Vector(halo.scale)
    keys(halo, 'scale', {0: s_halo, 22: s_halo * 1.40, 26: s_halo * 1.55, 30: s_halo * 0.78, FIRE_FRAMES: s_halo}, 'LINEAR')
    kit.to_track(halo, 'Fire')

    keys(
        flash,
        'scale',
        {
            0: hidden,
            25: hidden,
            26: Vector((1.0, 1.0, 1.0)),
            28: Vector((1.5, 1.5, 1.5)),
            32: Vector((0.8, 0.8, 0.8)),
            33: hidden,
            FIRE_FRAMES: hidden,
        },
        'CONSTANT',
    )
    kit.to_track(flash, 'Fire')

    # Guarantee exact finished BUILD_END rest pose
    bpy.context.scene.frame_set(BUILD_END)
    charge.scale = hidden
    halo.scale = s_halo
    flash.scale = hidden

    return len(kit.collection().objects), {
        'charge': charge,
        'halo': halo,
        'halo_rest': s_halo,
        'flash': flash,
    }


def export_rest_glb(refs, path=OUT):
    """Exports ``OUT`` in the verified finished ``BUILD_END`` rest pose."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tracks = [t for obj in bpy.data.objects if obj.animation_data for t in obj.animation_data.nla_tracks]
    for track in tracks:
        track.mute = True
    try:
        bpy.context.scene.frame_set(BUILD_END)
        hidden = Vector((HIDDEN,) * 3)
        refs['charge'].scale = hidden
        refs['flash'].scale = hidden
        refs['halo'].scale = refs['halo_rest']
        bpy.context.view_layer.update()

        bpy.ops.object.select_all(action='DESELECT')
        for obj in kit.collection().objects:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=path,
            export_format='GLB',
            use_selection=True,
            export_apply=True,
            export_lights=False,
            export_cameras=False,
            export_extras=True,
            export_animations=True,
            export_animation_mode='ACTIONS',
            export_merge_animation='NLA_TRACK',
            export_force_sampling=True,
            export_optimize_animation_size=False,
            export_morph=True,
            export_morph_normal=True,
            export_morph_animation=True,
            export_current_frame=True,
            export_image_format='WEBP',
        )
        return {'path': path, 'bytes': os.path.getsize(path)}
    finally:
        for track in tracks:
            track.mute = False


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    count, refs = build()
    print('objects', count, flush=True)
    rest = nb._rest_pose()
    bpy.context.scene.frame_set(BUILD_END)
    nb.bake(512)
    bpy.context.scene.render.engine = 'BLENDER_EEVEE'
    bpy.context.scene.frame_set(BUILD_END)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    export_info = export_rest_glb(refs, OUT)
    budget = hybrid.check_glb_budget(OUT, MAX_BYTES, MAX_TRIS)
    print('export', export_info, flush=True)
    print('budget', budget, flush=True)

    if '--preview' in args:
        out_dir = args[args.index('--preview') + 1]
        nb.previews(
            out_dir,
            {'Build': [16, 30, 44, 60, BUILD_END], 'Idle': [0, 15], 'Fire': [12, 24, 28]},
            scale=3.2,
            target=(0.0, 0.1, 0.75),
            rest=rest,
        )


if __name__ == '__main__' and bpy.app.background:
    main()
