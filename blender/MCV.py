"""
Tiberian Fallout – GDI mobile construction vehicle (MCV), hybrid Higgsfield PBR + precision Blender rig.

Combines neutral-lit Higgsfield PBR sub-assemblies (``blender/sources/MCV/front.glb``,
``rear.glb``, ``pod.glb``, and ``boom.glb``) with crisp precision Blender parts (12 rotating
spoked road wheels, yellow-black hazard front bumper, ``RemapStripe`` flank/cab/boom/rear
house-colour bands, emissive headlights/tail lights, cab whip antenna, turntable collar,
and blinking amber roof beacon with dedicated ``GlowAmber`` halo).

Exported interface consumed by ``blender/GACNST.py``:
    BOOM_PIVOT, BOOM_LENGTH, materials(), vehicle(m, root, prefix='')
    Frame 0 of ``GACNST``'s ``Build`` clip instantiates ``MCV.vehicle()`` identically at
    origin facing ``-Y`` so ``battlefield.ts:deploy()`` swaps seamlessly; the front half
    becomes the permanent construction crane while the rear half sinks into the slab.

Animations (glTF clips, merged from the NLA tracks of the same name)
    Idle     loop, 2 s: the beacon on the cab blinks
    Walk     loop: driving, the 12 road wheels turn (one turn per loop), the hull rocks
             gently; the root's custom property ``walkSpeed`` (glTF extras) is the ground
             speed in cells per second at which the wheels do not slip

Run headless:

    blender -b --factory-startup --python blender/MCV.py [-- --preview <dir>]

Units: 1 = one map cell. Blender Z is up; -Y is the front (glTF +Z). The origin is on
the ground under the middle of the vehicle.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import GAPILE as kit  # noqa: E402 – shared srgb/material/export helpers
import detail  # noqa: E402
import hybrid  # noqa: E402

PROJECT = os.path.dirname(HERE)
OUT = os.path.join(PROJECT, 'public', 'models', 'MCV.glb')
BLEND = os.path.join(HERE, 'MCV.blend')

FRONT_SRC = os.path.join(hybrid.SOURCES_DIR, 'MCV', 'front.glb')
REAR_SRC = os.path.join(hybrid.SOURCES_DIR, 'MCV', 'rear.glb')
POD_SRC = os.path.join(hybrid.SOURCES_DIR, 'MCV', 'pod.glb')
BOOM_SRC = os.path.join(hybrid.SOURCES_DIR, 'MCV', 'boom.glb')

# Exported kinematic constants (consumed directly by GACNST.py — keep exact!)
WHEEL_RADIUS = 0.055
WALK_FRAMES = 26        # one turn of the wheels
WALK_SPEED = 2 * math.pi * WHEEL_RADIUS / (WALK_FRAMES / kit.FPS)
BOOM_PIVOT = Vector((-0.19, 0.58, 0.4))
BOOM_LENGTH = 1.2
POD_Y = (-0.52, 0.5)    # the track pods' centres (y)
POD_X = (0.335, 0.55)   # their inner and outer sides
DECK = 0.3              # the hull's deck (and the pods' tops)
HULL = (-0.74, 0.74)    # the hull's front and back
CAB = (0.02, 0.3)       # the cab's sides (x)
CANOPY_X = 0.165        # the crew compartment's glass roof: its middle (x)
SPLIT = 0.04            # where the front half (the crane in the yard) ends

# Polycount & GLB size budgets (target 6,000-14,000 tris, <= 2.5 MB; also leaves room in GACNST <= 20k)
FRONT_TRIS = 1_800
REAR_TRIS = 1_350
POD_TRIS = 550
BOOM_TRIS = 1_100
MAX_BYTES = int(2.5 * 1024 * 1024)
MAX_TRIS = 14_000

srgb, material = kit.srgb, kit.material


def box(name, mat, size, location, bevel=0.003, rotation=(0, 0, 0)):
    """Creates a crisp 1-segment beveled box without unnecessary tessellation."""
    obj = kit.box(name, mat, size, location, bevel=0, rotation=rotation)
    if bevel:
        mod = obj.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(35)
        mod.harden_normals = True
    return obj


def cylinder(name, mat, radius, depth, location, rotation=(0, 0, 0), segments=12, bevel=0.002, radius2=None):
    """Creates a clean mechanical cylinder with optional 1-segment bevel."""
    obj = kit.cylinder(name, mat, radius, depth, location, rotation=rotation, segments=segments, bevel=0, radius2=radius2)
    if bevel:
        mod = obj.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(35)
        mod.harden_normals = True
    return obj


def sphere(name, mat, radius, location, segments=10):
    return kit.sphere(name, mat, radius, location, segments=segments)


def beam(name, mat, a, b, width, height=None):
    return kit.beam(name, mat, a, b, width, height)


def materials():
    """Creates GDI MCV PBR, steel, glazing, hazard, and ``Remap*`` materials."""
    m = kit.materials()
    m.update({
        'track': material('Track', srgb('#25231f'), 0.85, 0.2),
        'glass': material('Windscreen', srgb('#1a2632'), 0.1, 0.6, emission=srgb('#22384a'), strength=0.45),
        'hazard': material('HazardYellow', srgb('#e0b21c'), 0.6, 0.1),
        'crane': material('CraneGrey', srgb('#8e918c'), 0.55, 0.35),
        'seam': material('Seam', srgb('#3a3a34'), 0.8),
        'remap': hybrid.make_remap_material('RemapStripe', '#d8b43a', roughness=0.45, metallic=0.25),
    })
    return m


def _decimate_preserve_normals(obj, max_tris):
    """Collapse-decimates ``obj`` to ``max_tris`` while preserving original outward face
    winding on Rodin PBR sub-assemblies (avoids ``recalc_face_normals`` culling holes)."""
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


def _raycast_surface(target_obj, origin, direction):
    """Casts a ray onto ``target_obj`` in its local/world space; falls back to closest point."""
    ok, loc, norm, _ = target_obj.ray_cast(Vector(origin), Vector(direction).normalized())
    if ok:
        return loc, norm.normalized()
    ok2, loc2, norm2, _ = target_obj.closest_point_on_mesh(Vector(origin))
    return (loc2, norm2.normalized()) if ok2 else (Vector(origin), Vector((0, 0, 1)))


def _prepare_pbr_material(obj, name):
    """Renames primary imported PBR material, ensures opaque rendering & backface culling."""
    if not obj.data.materials or obj.data.materials[0] is None:
        return
    mat = obj.data.materials[0]
    mat.name = name
    mat.use_backface_culling = True
    mat.surface_render_method = 'DITHERED'
    if mat.node_tree:
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            alpha = bsdf.inputs.get('Alpha')
            if alpha:
                for link in list(alpha.links):
                    mat.node_tree.links.remove(link)
                alpha.default_value = 1.0


def _bisect_box(obj, y_min=None, y_max=None, z_min=None, z_max=None, cap_mat=None):
    """Crops ``obj`` along clean axis-aligned planes and caps open cuts with ``cap_mat``
    without disturbing existing outward face winding."""
    mesh = obj.data
    cap_idx = 0
    if cap_mat is not None:
        if cap_mat not in list(mesh.materials):
            mesh.materials.append(cap_mat)
        cap_idx = list(mesh.materials).index(cap_mat)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    planes = [
        (y_min, (0, 1, 0), True, False),
        (y_max, (0, 1, 0), False, True),
        (z_min, (0, 0, 1), True, False),
        (z_max, (0, 0, 1), False, True),
    ]
    for coord, normal, clear_inner, clear_outer in planes:
        if coord is None:
            continue
        plane_co = (0, coord, 0) if normal[1] else (0, 0, coord)
        res = bmesh.ops.bisect_plane(
            bm,
            geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
            plane_co=plane_co,
            plane_no=normal,
            clear_inner=clear_inner,
            clear_outer=clear_outer,
        )
        cut_edges = [g for g in res.get('geom_cut', []) if isinstance(g, bmesh.types.BMEdge)]
        if cut_edges:
            filled = bmesh.ops.triangle_fill(bm, edges=cut_edges, use_beauty=True)
            want_n = Vector(normal) if clear_outer else -Vector(normal)
            for face in filled.get('geom', []):
                if isinstance(face, bmesh.types.BMFace):
                    face.material_index = cap_idx
                    face.normal_update()
                    if face.normal.dot(want_n) < 0:
                        face.normal_flip()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def _fit_bounds(obj, target_x, target_y, target_z, mirror_x=False, mirror_y=False, yaw_deg=0.0):
    """Applies optional yaw/mirroring and maps mesh bounds onto target (min, max) ranges."""
    mesh = obj.data
    if yaw_deg:
        mesh.transform(Matrix.Rotation(math.radians(yaw_deg), 4, 'Z'))
    if mirror_x or mirror_y:
        sx = -1.0 if mirror_x else 1.0
        sy = -1.0 if mirror_y else 1.0
        mesh.transform(Matrix.Diagonal((sx, sy, 1.0, 1.0)))
        if mirror_x ^ mirror_y:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()

    vs = mesh.vertices
    xs = [v.co.x for v in vs]
    ys = [v.co.y for v in vs]
    zs = [v.co.z for v in vs]
    cur = ((min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs)))
    tgt = (target_x, target_y, target_z)

    scale = [
        (t1 - t0) / max(c1 - c0, 1e-6)
        for (c0, c1), (t0, t1) in zip(cur, tgt)
    ]
    shift = [
        t0 - c0 * s
        for (c0, _c1), (t0, _t1), s in zip(cur, tgt, scale)
    ]
    mat = Matrix.Translation(shift) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    mesh.transform(mat)
    mesh.update()
    return obj


def _clone_mesh_obj(src_obj, name, mirror_x=False, mirror_y=False, translate=(0, 0, 0)):
    """Clones ``src_obj`` sharing its PBR material, with optional mirroring & translation."""
    col = kit.collection()
    mesh = src_obj.data.copy()
    mesh.name = name
    sx = -1.0 if mirror_x else 1.0
    sy = -1.0 if mirror_y else 1.0
    if mirror_x or mirror_y:
        mesh.transform(Matrix.Diagonal((sx, sy, 1.0, 1.0)))
        if mirror_x ^ mirror_y:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
    if any(translate):
        mesh.transform(Matrix.Translation(translate))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def wheel(m, name, centre):
    """A spoked road wheel turning about X, protruding cleanly under the track pod skirt."""
    s = 1 if centre.x > 0 else -1
    parts = [
        cylinder(f'{name}Tyre', m['track'], WHEEL_RADIUS, 0.036, centre, rotation=(0, math.pi / 2, 0), segments=10, bevel=0),
        cylinder(f'{name}Hub', m['steel_light'], WHEEL_RADIUS * 0.58, 0.042, centre, rotation=(0, math.pi / 2, 0), segments=8, bevel=0),
        cylinder(f'{name}Cap', m['steel'], WHEEL_RADIUS * 0.24, 0.050, centre, rotation=(0, math.pi / 2, 0), segments=6, bevel=0),
    ]
    for k in range(3):
        a = math.pi * k / 3
        parts.append(kit.box(
            f'{name}Spoke{k}',
            m['steel'],
            (0.008, WHEEL_RADIUS * 0.96, 0.011),
            centre + Vector((0.022 * s, 0, 0)),
            bevel=0,
            rotation=(a, 0, 0),
        ))
    return kit.merge(name, parts, centre)


def _build_pods(m, p, max_tex_size=1024):
    """Imports ``pod.glb`` once, decimates, normalizes textures, and instantiates all 4
    mirrored corner track pods sharing one PBR material."""
    col = kit.collection()
    proto = hybrid.import_source(POD_SRC, f'{p}PodProto', col)
    _prepare_pbr_material(proto, 'MCVPodPBR')
    _decimate_preserve_normals(proto, POD_TRIS)
    hybrid.normalize_textures(proto, max_size=max_tex_size)
    # Normalize prototype centered at origin in X/Y, ground at Z=0, front nose along -Y
    _fit_bounds(proto, (-0.122, 0.122), (-0.285, 0.285), (0.0, 0.295))

    pods_front, pods_rear = [], []
    pod_center_x = 0.445
    for yc in POD_Y:
        is_rear = yc > 0
        for s in (-1, 1):
            tag = ('Rear' if is_rear else 'Front') + ('R' if s > 0 else 'L')
            obj = _clone_mesh_obj(
                proto,
                f'{p}Pod{tag}',
                mirror_x=(s < 0),
                mirror_y=is_rear,
                translate=(s * pod_center_x, yc, 0.0),
            )
            (pods_rear if is_rear else pods_front).append(obj)

    bpy.data.objects.remove(proto, do_unlink=True)
    return pods_front, pods_rear


def _build_front_hull(m, p, max_tex_size=1024):
    """Imports ``front.glb``, trims stray rear extension & under-belly axles, normalizes to
    exact front chassis footprint ``y in [-0.75, SPLIT]``, and decimates."""
    col = kit.collection()
    front = hybrid.import_source(FRONT_SRC, f'{p}HullFront', col)
    # Trim extra rear flat section (y > 0.45) and low dangling hubs (z < -0.27)
    _bisect_box(front, y_max=0.45, z_min=-0.27, cap_mat=m['steel'])
    _prepare_pbr_material(front, 'MCVFrontPBR')
    _decimate_preserve_normals(front, FRONT_TRIS)
    hybrid.normalize_textures(front, max_size=max_tex_size)
    _fit_bounds(front, (-0.365, 0.365), (-0.755, SPLIT + 0.005), (0.065, 0.495))
    return front


def _build_rear_hull(m, p, max_tex_size=1024):
    """Imports ``rear.glb``, removes front bulkhead lip, mirrors Y so engine deck faces +Y
    while turntable stays on -X and canopy stays on +X, and fits ``y in [SPLIT, 0.75]``."""
    col = kit.collection()
    rear = hybrid.import_source(REAR_SRC, f'{p}HullRear', col)
    # Trim tall bulkhead wall at raw y > 0.44 before Y-mirroring
    _bisect_box(rear, y_max=0.44, cap_mat=m['steel'])
    _prepare_pbr_material(rear, 'MCVRearPBR')
    _decimate_preserve_normals(rear, REAR_TRIS)
    hybrid.normalize_textures(rear, max_size=max_tex_size)
    # Mirror Y: raw engine deck (-Y) moves to rear (+Y), turntable stays on -X, canopy stays on +X
    _fit_bounds(rear, (-0.365, 0.365), (SPLIT - 0.005, 0.755), (0.065, 0.505), mirror_y=True)
    return rear


def _build_boom(m, p, max_tex_size=1024):
    """Imports ``boom.glb``, aligns rear pivot pin exactly to local ``(0, 0, 0)`` and pulley
    tip to ``(0, -BOOM_LENGTH, 0)``, places object origin at ``BOOM_PIVOT``."""
    col = kit.collection()
    boom_obj = hybrid.import_source(BOOM_SRC, f'{p}Boom', col)
    _prepare_pbr_material(boom_obj, 'MCVBoomPBR')
    _decimate_preserve_normals(boom_obj, BOOM_TRIS)
    hybrid.normalize_textures(boom_obj, max_size=max_tex_size)

    # Raw boom: pivot pin is at y_raw ~= -0.84 (heel -0.95), pulley tip at y_raw ~= +0.88 (front +0.95).
    # Rotate 180 deg around Z so pivot pin is at +0.84 and pulley tip points forward along -Y at -0.88.
    mesh = boom_obj.data
    mesh.transform(Matrix.Rotation(math.pi, 4, 'Z'))

    # Compute exact scaling so pivot pin (+0.84) -> pulley tip (-0.88) = BOOM_LENGTH (1.20)
    sy = BOOM_LENGTH / (0.84 + 0.88)
    sx = 0.72
    sz = 0.52
    # Shift so pivot pin (+0.84, 0, 0) maps to local (0, 0, 0)
    mat = Matrix.Translation((0.0, -0.84 * sy, 0.025)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    mesh.transform(mat)
    mesh.update()
    boom_obj.rotation_mode = 'XYZ'
    boom_obj.location = BOOM_PIVOT.copy()

    # Precision fittings parented to boom (origin at BOOM_PIVOT): tight Remap collar band + pivot pin caps
    fittings = [
        box(f'{p}BoomBand', m['remap'], (0.168, 0.058, 0.098), BOOM_PIVOT + Vector((0, -0.20, 0.038)), bevel=0.002),
        cylinder(f'{p}BoomPin', m['steel_light'], 0.020, 0.215, BOOM_PIVOT + Vector((0, 0.0, 0.0)), rotation=(0, math.pi / 2, 0), segments=10, bevel=0),
    ]
    boom_details = kit.merge(f'{p}BoomDetails', fittings, BOOM_PIVOT)
    return boom_obj, boom_details


def vehicle(m, root, prefix='', max_tex_size=1024):
    """Builds the hybrid GDI MCV; returns parts by role (all unparented, in world pose):
    ``hull``, ``details``, ``wheels``, ``rear``, ``boom``, ``boom_details``, ``beacon``.

    Compatible 1:1 with ``GACNST.py``: front half stays as the yard crane, rear half sinks
    into the concrete slab during ``Build``, and ``boom`` pivots from ``BOOM_PIVOT`` with
    exact ``BOOM_LENGTH`` reach.
    """
    p = prefix
    front_hull = _build_front_hull(m, p, max_tex_size=max_tex_size)
    rear_hull = _build_rear_hull(m, p, max_tex_size=max_tex_size)
    pods_front, pods_rear = _build_pods(m, p, max_tex_size=max_tex_size)
    boom_obj, boom_details = _build_boom(m, p, max_tex_size=max_tex_size)

    f, b = HULL
    # Raycast cab roof & nose so beacon, antenna, and headlights sit 100% flush on front.glb
    beacon_hit, _ = _raycast_surface(front_hull, (0.095, -0.52, 0.70), (0, 0, -1))
    ant_hit, _ = _raycast_surface(front_hull, (0.11, -0.45, 0.70), (0, 0, -1))
    cab_l_hit, cab_l_n = _raycast_surface(front_hull, (-0.07, -0.90, 0.285), (0, 1, 0))
    cab_r_hit, cab_r_n = _raycast_surface(front_hull, (0.12, -0.90, 0.285), (0, 1, 0))

    # ---- Front precision details (bumper, lights, Remap* pod/cab stripes, antenna, turntable base)
    details_front = [
        # Heavy yellow-black hazard-striped front bumper bar
        box(f'{p}Bumper', m['dark'], (0.64, 0.044, 0.070), (0, f - 0.025, 0.135), bevel=0.004),
        *[
            box(f'{p}Hazard{k}', m['hazard'] if k % 2 == 0 else m['dark'], (0.076, 0.010, 0.056),
                (-0.266 + k * 0.076, f - 0.048, 0.135), bevel=0)
            for k in range(8)
        ],
        *[
            box(f'{p}BumperHorn{s}', m['steel'], (0.036, 0.054, 0.086), (s * 0.315, f - 0.024, 0.135), bevel=0.003)
            for s in (-1, 1)
        ],
        # Under-chassis tie frame linking front pods solidly to front hull
        box(f'{p}AxleBeamFront', m['steel'], (0.86, 0.18, 0.055), (0, POD_Y[0], 0.115), bevel=0),
        # Crisp Remap* house-colour stripes hugging the flat outer flanks of front track pods
        *[
            box(f'{p}PodStripeF{s}', m['remap'], (0.012, 0.25, 0.034), (s * 0.562, POD_Y[0], 0.172), bevel=0.002)
            for s in (-1, 1)
        ],
        # Front pod headlights & amber corner markers
        *[
            part
            for s in (-1, 1)
            for part in (
                *detail.lamp(f'{p}PodLight{s}', m['dark'], m['lamp_white'], (s * 0.48, POD_Y[0] - 0.252, 0.175), (0, -1, 0.35), 0.013),
                *detail.lamp(f'{p}PodMarker{s}', m['dark'], m['lamp_amber'], (s * 0.40, POD_Y[0] - 0.252, 0.175), (0, -1, 0.35), 0.009),
            )
        ],
        # Cab emissive headlights (flush on nose), Remap* side panel accent, and whip antenna
        *detail.lamp(f'{p}CabLightL', m['dark'], m['lamp_white'], cab_l_hit + cab_l_n * 0.005, cab_l_n, 0.012),
        *detail.lamp(f'{p}CabLightR', m['dark'], m['lamp_white'], cab_r_hit + cab_r_n * 0.005, cab_r_n, 0.012),
        box(f'{p}CabRemapBand', m['remap'], (0.014, 0.24, 0.032), (0.362, -0.11, 0.235), bevel=0.002),
        beam(f'{p}Antenna', m['steel'], ant_hit, ant_hit + Vector((0.006, 0.015, 0.20)), 0.005),
    ]

    # ---- Rear precision details (axle tie beam, turntable mount ring, tail lights, Remap* bands)
    details_rear = [
        box(f'{p}AxleBeamRear', m['steel'], (0.86, 0.18, 0.055), (0, POD_Y[1], 0.115), bevel=0),
        cylinder(f'{p}Turntable', m['steel'], 0.112, 0.065, BOOM_PIVOT + Vector((0, 0.0, -0.070)), segments=16, bevel=0.002),
        cylinder(f'{p}TurntableRing', m['dark'], 0.124, 0.016, BOOM_PIVOT + Vector((0, 0.0, -0.095)), segments=16, bevel=0),
        # Remap* stripes on rear track pods + flush rear hull band
        *[
            box(f'{p}PodStripeR{s}', m['remap'], (0.012, 0.25, 0.034), (s * 0.562, POD_Y[1], 0.172), bevel=0.002)
            for s in (-1, 1)
        ],
        box(f'{p}RearBand', m['remap'], (0.46, 0.014, 0.032), (0.0, b + 0.004, 0.245), bevel=0.002),
        # Rear pod red tail lights
        *[
            part
            for s in (-1, 1)
            for part in detail.lamp(f'{p}PodTail{s}', m['dark'], m['lamp_red'], (s * 0.48, POD_Y[1] + 0.252, 0.175), (0, 1, 0.35), 0.012)
        ],
    ]

    details_front_obj = kit.merge(f'{p}Details', details_front)
    details_rear_obj = kit.merge(f'{p}DetailsRear', details_rear)

    # ---- 12 rotating spoked road wheels under the 4 corner pods (6 front, 6 rear)
    wheels_front, wheels_rear = [], []
    for s in (-1, 1):
        for yc in POD_Y:
            for k in (-1, 0, 1):
                w_obj = wheel(m, f'{p}Wheel{s}{yc}{k}', Vector((s * 0.532, yc + k * 0.145, WHEEL_RADIUS)))
                (wheels_front if yc < 0 else wheels_rear).append(w_obj)

    # ---- Cab roof amber beacon (flush on cab roof; dedicated GlowAmber halo mesh)
    beacon_pos = beacon_hit + Vector((0, 0, 0.032))
    beacon = kit.empty(f'{p}Beacon', beacon_pos)
    beacon_bulb = sphere(f'{p}BeaconBulb', m['lamp_amber'], 0.018, beacon_pos, segments=10)
    beacon_halo = sphere(f'{p}BeaconHalo', m['glow_amber'], 0.042, beacon_pos, segments=10)
    kit.parent(beacon_bulb, beacon)
    kit.parent(beacon_halo, beacon)
    beacon_base = cylinder(f'{p}BeaconBase', m['steel'], 0.017, 0.032, beacon_hit + Vector((0, 0, 0.014)), segments=10, bevel=0)

    return {
        'hull': [front_hull, *pods_front],
        'details': [details_front_obj, beacon_base],
        'wheels': wheels_front,
        'rear': [rear_hull, *pods_rear, details_rear_obj, *wheels_rear],
        'boom': boom_obj,
        'boom_details': boom_details,
        'beacon': beacon,
    }


def measure_world_bbox(objects):
    """Computes world-space axis-aligned bounding box ``(min_vec, max_vec)`` across mesh objects."""
    bpy.context.view_layer.update()
    mins = Vector((float('inf'), float('inf'), float('inf')))
    maxs = Vector((float('-inf'), float('-inf'), float('-inf')))
    for obj in objects:
        if obj.type != 'MESH' or not obj.data.vertices:
            continue
        mw = obj.matrix_world
        for corner in obj.bound_box:
            p = mw @ Vector(corner)
            mins.x, mins.y, mins.z = min(mins.x, p.x), min(mins.y, p.y), min(mins.z, p.z)
            maxs.x, maxs.y, maxs.z = max(maxs.x, p.x), max(maxs.y, p.y), max(maxs.z, p.z)
    return mins, maxs


def build():
    kit.COLLECTION = 'GDIMCV'
    for obj in list(kit.collection().objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.fps = kit.FPS
    scene.frame_start = 0
    scene.frame_end = kit.IDLE_END
    scene.frame_current = 0

    m = materials()
    root = kit.empty('MCV')
    root['walkSpeed'] = round(WALK_SPEED, 4)
    body = kit.parent(kit.empty('Body'), root)   # rocks gently while driving
    parts = vehicle(m, root)
    for obj in (*parts['hull'], *parts['details'], *[o for o in parts['rear'] if 'Wheel' not in o.name], parts['boom'], parts['beacon']):
        kit.parent(obj, body)
    kit.parent(parts['boom_details'], parts['boom'])
    all_wheels = parts['wheels'] + [o for o in parts['rear'] if 'Wheel' in o.name]
    for w in all_wheels:
        kit.parent(w, root)

    keys = kit.keys
    kit.blink(parts['beacon'], kit.flashes((0, 10), (30, 10)))
    kit.to_track(parts['beacon'], 'Idle')
    for w in all_wheels:
        # positive about X: the top of the wheel moves forward (-Y)
        keys(
            w,
            'rotation_euler',
            {f: Vector((2 * math.pi * f / WALK_FRAMES, 0, 0)) for f in range(0, WALK_FRAMES + 1, 2)}
            | {WALK_FRAMES: Vector((2 * math.pi, 0, 0))},
            'LINEAR',
        )
        kit.to_track(w, 'Walk')
    keys(
        body,
        'location',
        {f: Vector((0, 0, 0.005 * math.sin(4 * math.pi * f / WALK_FRAMES))) for f in range(WALK_FRAMES + 1)},
        'LINEAR',
    )
    kit.to_track(body, 'Walk')

    scene.frame_set(0)
    bmin, bmax = measure_world_bbox(kit.collection().objects)
    print(f'MCV rest bbox: min=({bmin.x:.4f}, {bmin.y:.4f}, {bmin.z:.4f}) '
          f'max=({bmax.x:.4f}, {bmax.y:.4f}, {bmax.z:.4f})', flush=True)
    return len(kit.collection().objects)


def render_previews(out_dir):
    """Renders multi-angle EEVEE previews of the MCV in rest pose."""
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'

    world = scene.world or bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.34, 0.36, 0.40, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.85

    bpy.ops.mesh.primitive_plane_add(size=10)
    ground = bpy.context.active_object
    ground.name = 'PreviewGround'
    ground.data.materials.append(material('PreviewGround', srgb('#6b5a42'), 0.95))

    sun_data = bpy.data.lights.new('PreviewSun', 'SUN')
    sun_data.energy = 3.8
    sun_data.angle = math.radians(3)
    sun = bpy.data.objects.new('PreviewSun', sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((-5, -3, 8)).to_track_quat('Z', 'Y').to_euler()

    cam_data = bpy.data.cameras.new('PreviewCam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 2.05
    cam = bpy.data.objects.new('PreviewCam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    target = Vector((0.0, 0.0, 0.24))
    views = (
        ('iso_front_right', Vector((1.0, -1.0, 0.82))),
        ('iso_front_left', Vector((-1.0, -1.0, 0.82))),
        ('iso_rear_right', Vector((1.0, 1.0, 0.82))),
        ('side_right', Vector((1.0, 0.0, 0.22))),
        ('top', Vector((0.0, -0.02, 1.0))),
    )
    scene.frame_set(0)
    for tag, vec in views:
        d = vec.normalized()
        cam.location = target + d * 8.0
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(out_dir, f'mcv_{tag}.png')
        bpy.ops.render.render(write_still=True)


def export_rest_glb(path=OUT):
    """Exports ``MCV.glb`` cleanly in rest pose (frame 0, NLA muted during static snapshot)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tracks = [t for obj in bpy.data.objects if obj.animation_data for t in obj.animation_data.nla_tracks]
    for track in tracks:
        track.mute = True
    try:
        bpy.context.scene.frame_set(0)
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
    print('objects', build(), flush=True)
    bpy.context.scene.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    export_info = export_rest_glb(OUT)
    budget = hybrid.check_glb_budget(OUT, MAX_BYTES, MAX_TRIS)
    print('export', export_info, flush=True)
    print('budget', budget, flush=True)

    if '--preview' in args:
        out_dir = args[args.index('--preview') + 1]
        render_previews(out_dir)


if __name__ == '__main__' and bpy.app.background:
    main()
