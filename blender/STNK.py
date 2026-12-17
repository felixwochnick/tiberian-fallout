"""
Tiberian Fallout – Nod stealth tank (STNK), hybrid Higgsfield PBR + precision Blender rig.

Combines neutral-lit Higgsfield PBR sub-assemblies (``blender/sources/STNK/hull.glb``,
``pod.glb``, and ``launcher.glb``) with precision Blender components (4-corner mirrored
track pods with 16 rotating road wheels, twin recoiling 3-tube missile banks with
``RemapMissile`` warheads, ``FlashL``/``FlashR`` muzzle flashes, ``RemapEmblem`` /
``RemapPod`` / ``RemapLauncherTop`` house-colour plates, glowing ``GlowOrange`` shoulder
conduits, ``LampRed`` stealth sensor/tail strips, and ``Turret`` -> ``Cannon`` hierarchy).

Nodes the game uses: "Turret" (turntable, un-keyed), "Cannon" (elevating launcher yoke,
un-keyed), "FlashL"/"FlashR" (muzzle flashes, scaled to 0.001 outside Fire). Clips (see
nodvehicle.py):
    Idle    loop, 2 s: the engine runs, the hull shivers
    Walk    loop: driving, the 16 road wheels turn; walkSpeed on the root
    Fire    once, 0.6 s: the left tubes fire, then the right ones; each bank kicks back

Run headless:

    blender -b --factory-startup --python blender/STNK.py [-- --preview <dir>]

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
import nodvehicle as nod  # noqa: E402
import walker  # noqa: E402

PROJECT = os.path.dirname(HERE)
OUT = os.path.join(PROJECT, 'public', 'models', 'STNK.glb')
BLEND = os.path.join(HERE, 'STNK.blend')
HULL_SRC = os.path.join(hybrid.SOURCES_DIR, 'STNK', 'hull.glb')
POD_SRC = os.path.join(hybrid.SOURCES_DIR, 'STNK', 'pod.glb')
LAUNCHER_SRC = os.path.join(hybrid.SOURCES_DIR, 'STNK', 'launcher.glb')

# Footprint & pod placement (1.0 unit = 1 map cell; total width ~0.66, length ~0.89)
HULL_SCALE = 0.47
HULL_RAW_Z_MIN = -0.2675
HULL_BELLY_Z = 0.055
HULL_Z_SHIFT = HULL_BELLY_Z - HULL_RAW_Z_MIN * HULL_SCALE

POD_X = 0.264
POD_Y = (-0.240, 0.285)
POD_SCALE = 0.172
POD_RAW_BODY_X = 0.115
POD_RAW_BODY_Y = 0.0034
POD_RAW_Z_MIN = -0.3621

WHEEL = 0.025
WHEEL_RAW_Y = (-0.51, -0.17, 0.17, 0.51)
WHEEL_RAW_Z = -0.21
WHEEL_OFFSET_X = 0.032

WALK_FRAMES = 20
WALK_SPEED = 2 * math.pi * WHEEL / (WALK_FRAMES / kit.FPS)
FIRE_FRAMES = 18

TURRET_POS = Vector((0.0, 0.169, 0.268))
MOUNT = Vector((0.0, 0.169, 0.328))
LAUNCHER_SCALE = 0.135
LAUNCHER_RAW_TURNTABLE_Y = -0.178
LAUNCHER_RAW_Z_MIN = -0.4283
LAUNCHER_Z_SPLIT = TURRET_POS.z + (-0.09 - LAUNCHER_RAW_Z_MIN) * LAUNCHER_SCALE
TUBES_X = (0.050, 0.077, 0.104)
TUBE_Y = 0.080
TUBE_Z = 0.353
SCALE = 1.0

# Polycount & GLB size budgets (target 6,000-14,000 tris, <= 2.5 MB)
HULL_TRIS = 3_300
POD_TRIS = 920
LAUNCHER_TRIS = 1_150
MAX_BYTES = 2_500_000
MAX_TRIS = 14_000


def box(name, mat, size, location, bevel=0.003, rotation=(0, 0, 0)):
    """Creates a crisp beveled box without extra smoothing bloat."""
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
    """Creates a low-segment mechanical cylinder with crisp bevels."""
    obj = kit.cylinder(name, mat, radius, depth, location, rotation=rotation, segments=segments, bevel=0, radius2=radius2)
    if bevel:
        mod = obj.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(35)
        mod.harden_normals = True
    return obj


def sphere(name, mat, radius, location, segments=8):
    return kit.sphere(name, mat, radius, location, segments=segments)


def prepare_pbr_material(obj, name):
    """Renames primary imported PBR material, enforces opaque cloak-safe rendering,
    enables backface culling, and pins ``nodColour`` so house tints stay dark graphite."""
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


def materials():
    """Creates opaque Nod stealth PBR & Remap* accent materials (cloak-safe)."""
    m = nod.materials()
    m.update({
        'glow_orange': kit.material('GlowOrange', kit.srgb('#ff6a20'), 0.3, emission=kit.srgb('#ff5212'), strength=4.5),
        'remap_emblem': hybrid.make_remap_material('RemapEmblem', '#c42a1c', roughness=0.40, metallic=0.30, nod_accent=True),
        'remap_pod': hybrid.make_remap_material('RemapPod', '#c42a1c', roughness=0.45, metallic=0.35, nod_accent=True),
        'remap_launcher': hybrid.make_remap_material('RemapLauncherTop', '#c42a1c', roughness=0.42, metallic=0.35, nod_accent=True),
        'remap_missile': hybrid.make_remap_material('RemapMissile', '#c42a1c', roughness=0.35, metallic=0.25, nod_accent=True),
    })
    return m


def _raycast_surface(target_obj, origin, direction):
    """Casts a ray onto ``target_obj`` in world space; falls back to closest point."""
    ok, loc, norm, _ = target_obj.ray_cast(Vector(origin), Vector(direction).normalized())
    if ok:
        return loc, norm.normalized()
    ok2, loc2, norm2, _ = target_obj.closest_point_on_mesh(Vector(origin))
    return (loc2, norm2.normalized()) if ok2 else (Vector(origin), Vector((0, 0, 1)))


def _mirror_copy(src_obj, name, mirror_x=False, mirror_y=False):
    """Clones ``src_obj`` and applies optional X/Y mirroring with corrected face winding."""
    col = kit.collection()
    mesh = src_obj.data.copy()
    mesh.name = name
    sx = -1.0 if mirror_x else 1.0
    sy = -1.0 if mirror_y else 1.0
    mesh.transform(Matrix.Diagonal((sx, sy, 1.0, 1.0)))
    if mirror_x ^ mirror_y:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _bisect_z_band(src_obj, name, z_low, z_high, cap_mat):
    """Extracts a clean Z-band from ``src_obj`` and caps cut planes with ``cap_mat``."""
    col = kit.collection()
    mesh = src_obj.data.copy()
    mesh.name = name
    if cap_mat not in list(mesh.materials):
        mesh.materials.append(cap_mat)
    cap_idx = list(mesh.materials).index(cap_mat)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    for plane_z, clear_inner, clear_outer in ((z_low, True, False), (z_high, False, True)):
        if plane_z is None:
            continue
        res = bmesh.ops.bisect_plane(
            bm,
            geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
            plane_co=(0, 0, plane_z),
            plane_no=(0, 0, 1),
            clear_inner=clear_inner,
            clear_outer=clear_outer,
        )
        cut_edges = [g for g in res.get('geom_cut', []) if isinstance(g, bmesh.types.BMEdge)]
        if cut_edges:
            filled = bmesh.ops.triangle_fill(bm, edges=cut_edges, use_beauty=True)
            for face in filled.get('geom', []):
                if isinstance(face, bmesh.types.BMFace):
                    face.material_index = cap_idx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _orient_plate(name, mat, center, normal, size, bevel=0.002):
    """Places a beveled plate aligned flush to ``normal`` with its local Z pointing out."""
    obj = box(name, mat, size, center, bevel=bevel)
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = normal.to_track_quat('Z', 'Y')
    return obj


def build_hull(m, body):
    """Imports, normalizes, and decimates the Higgsfield hull mesh and attaches flush
    stealth conduits, flank ``RemapEmblem`` delta plates, sensor slits, and tail lights."""
    col = kit.collection()
    hull = hybrid.import_source(HULL_SRC, 'Hull', col)
    hull.data.transform(Matrix.Translation((0, 0, HULL_Z_SHIFT)) @ Matrix.Scale(HULL_SCALE, 4))
    hull.data.update()
    prepare_pbr_material(hull, 'NodHullPBR')
    hybrid.decimate_to_budget(hull, HULL_TRIS)
    hybrid.normalize_textures(hull, max_size=1024)
    kit.parent(hull, body)

    details = []
    # Twin rear tail lights & front nose stealth sensor slits, raycast flush onto hull facets
    for s in (-1, 1):
        tail_loc, tail_n = _raycast_surface(hull, (s * 0.105, 0.55, 0.175), (0, -1, 0))
        details += [
            _orient_plate(f'TailRim{s}', m['armour_dark'], tail_loc + tail_n * 0.001, tail_n, (0.034, 0.014, 0.005), bevel=0.001),
            _orient_plate(f'TailLight{s}', m['lamp_red'], tail_loc + tail_n * 0.003, tail_n, (0.026, 0.009, 0.005), bevel=0.001),
        ]
        nose_loc, nose_n = _raycast_surface(hull, (s * 0.068, -0.55, 0.135), (0, 1, 0))
        details.append(_orient_plate(f'NoseSlit{s}', m['lamp_red'], nose_loc + nose_n * 0.001, nose_n, (0.022, 0.006, 0.004), bevel=0.001))

        # Segmented orange stealth conduit hugging the outer shoulder channel (raycast straight down)
        conduit_pts = []
        for t in (0.0, 0.33, 0.66, 1.0):
            cx = s * (0.124 + 0.016 * t)
            cy = -0.220 + 0.175 * t
            pt, pn = _raycast_surface(hull, (cx, cy, 0.45), (0, 0, -1))
            conduit_pts.append((pt + pn * 0.0015, pn))
        for k, ((p0, n0), (p1, n1)) in enumerate(zip(conduit_pts, conduit_pts[1:])):
            mid_n = (n0 + n1).normalized()
            seg = kit.cylinder(f'Conduit{s}{k}', m['glow_orange'], 0.0038, (p1 - p0).length + 0.002, (p0 + p1) / 2, segments=8, bevel=0)
            seg.rotation_mode = 'QUATERNION'
            seg.rotation_quaternion = (p1 - p0).to_track_quat('Z', 'Y')
            details += [
                kit.beam(f'ConduitRail{s}{k}', m['armour_dark'], p0 - mid_n * 0.002, p1 - mid_n * 0.002, 0.010, 0.005),
                seg,
            ]
        for k, (pt, _) in enumerate((conduit_pts[0], conduit_pts[-1])):
            details.append(sphere(f'ConduitEnd{s}{k}', m['steel'], 0.005, pt, 8))

        # Crisp Nod house-colour flank plate + dark trim flush on the middle sloped flank panel
        # Note: to_track_quat('Z', 'Y') maps local Y -> world +Z, so size=(along_Y, vertical_Z, thickness)
        flank_loc, flank_n = _raycast_surface(hull, (s * 0.35, 0.085, 0.195), (-s, 0, 0))
        details += [
            _orient_plate(f'EmblemRim{s}', m['armour_dark'], flank_loc + flank_n * 0.001, flank_n, (0.078, 0.040, 0.004), bevel=0.0015),
            _orient_plate(f'Emblem{s}', m['remap_emblem'], flank_loc + flank_n * 0.003, flank_n, (0.064, 0.030, 0.004), bevel=0.0015),
        ]

        # Narrow horizontal red stealth lamp strip along the lower side skirt between pods
        skirt_loc, skirt_n = _raycast_surface(hull, (s * 0.35, 0.025, 0.115), (-s, 0, 0))
        details.append(_orient_plate(f'SkirtLamp{s}', m['lamp_red'], skirt_loc + skirt_n * 0.0015, skirt_n, (0.056, 0.007, 0.004), bevel=0.001))

    kit.parent(kit.merge('HullDetails', details), body)
    return hull


def _build_road_wheel(m, name, centre, radius, width):
    """Creates a low-poly rotating outer road wheel hub with 4 crisp steel drive lugs."""
    centre = Vector(centre)
    s = 1 if centre.x >= 0 else -1
    turn = (0, math.pi / 2, 0)
    parts = [
        cylinder(f'{name}Rim', m['steel'], radius, width, centre, rotation=turn, segments=10, bevel=0),
        cylinder(f'{name}Hub', m['armour_dark'], radius * 0.50, width + 0.004, centre, rotation=turn, segments=8, bevel=0),
    ]
    for k in range(4):
        a = 2 * math.pi * k / 4
        d = Vector((0, math.cos(a), math.sin(a)))
        parts.append(
            box(f'{name}Lug{k}', m['steel_light'], (0.003, radius * 0.24, radius * 0.24),
                centre + Vector((s * (width * 0.52), 0, 0)) + d * radius * 0.68, bevel=0, rotation=(a, 0, 0)),
        )
    return kit.merge(name, parts, centre)


def build_pods(m, body):
    """Imports ``pod.glb`` once, normalizes and decimates it, mirrors cleanly across all 4
    corners, attaches strut bridges, ``RemapPod`` top plates, lamps, and 16 spinning wheels."""
    col = kit.collection()
    proto = hybrid.import_source(POD_SRC, 'PodProto', col)
    proto.data.transform(
        Matrix.Scale(POD_SCALE, 4)
        @ Matrix.Translation((-POD_RAW_BODY_X, -POD_RAW_BODY_Y, -POD_RAW_Z_MIN))
    )
    proto.data.update()
    prepare_pbr_material(proto, 'NodPodPBR')
    hybrid.decimate_to_budget(proto, POD_TRIS)
    hybrid.normalize_textures(proto, max_size=1024)

    wheels = []
    pod_details = []
    wheel_z = (WHEEL_RAW_Z - POD_RAW_Z_MIN) * POD_SCALE

    for s in (-1, 1):
        side = 'L' if s < 0 else 'R'
        for end, py in zip(('Front', 'Rear'), POD_Y):
            d = 1 if py < 0 else -1
            name = f'Bogie{end}{side}'
            pod_obj = _mirror_copy(proto, name, mirror_x=(s < 0), mirror_y=(py > 0))
            pod_obj.data.transform(Matrix.Translation((s * POD_X, py, 0.0)))
            pod_obj.data.update()
            kit.parent(pod_obj, body)

            # Solid steel hydraulic bridge sleeves anchoring pod strut brackets into the hull core
            for k, dy in enumerate((-0.064, 0.0, 0.064)):
                p_in = Vector((s * 0.105, py + dy * 0.55, 0.104))
                p_out = Vector((s * (POD_X - 0.050), py + dy, 0.108))
                bridge = kit.cylinder(f'{name}StrutBridge{k}', m['steel'], 0.009, (p_out - p_in).length,
                                      (p_in + p_out) / 2, segments=6, bevel=0)
                bridge.rotation_mode = 'QUATERNION'
                bridge.rotation_quaternion = (p_out - p_in).to_track_quat('Z', 'Y')
                pod_details.append(bridge)

            # Top RemapPod house-colour plate seated flush on the flat roof facet
            pod_details += [
                box(f'{name}Panel', m['remap_pod'], (0.044, 0.088, 0.005),
                    (s * POD_X, py + d * 0.012, 0.118), bevel=0.0015),
                cylinder(f'{name}Lens', m['lamp_red'], 0.0085, 0.005,
                         (s * (POD_X - 0.046), py, 0.072), rotation=(0, math.pi / 2, 0), segments=8, bevel=0),
                *detail.lamp(f'{name}Marker', m['dark'], m['lamp_red'],
                             (s * POD_X, py - d * 0.146, 0.090), (0, -d, 0.4), 0.0065),
            ]

            for wk, wy_raw in enumerate(WHEEL_RAW_Y):
                wy = py + d * (wy_raw - POD_RAW_BODY_Y) * POD_SCALE
                w = _build_road_wheel(m, f'{name}Wheel{wk}', (s * (POD_X + WHEEL_OFFSET_X), wy, wheel_z), WHEEL, 0.012)
                wheels.append(kit.parent(w, body))

    bpy.data.objects.remove(proto, do_unlink=True)
    kit.parent(kit.merge('PodDetails', pod_details), body)
    return wheels


def build_launcher(m, body):
    """Imports ``launcher.glb``, splits turntable (``Turret``) from elevating twin pods
    (``Cannon``), seals tube bores, adds recoiling ``PodL``/``PodR`` banks and ``FlashL``/``FlashR``."""
    col = kit.collection()
    src = hybrid.import_source(LAUNCHER_SRC, 'LauncherSrc', col)
    src.data.transform(
        Matrix.Translation((TURRET_POS.x, TURRET_POS.y, TURRET_POS.z))
        @ Matrix.Scale(LAUNCHER_SCALE, 4)
        @ Matrix.Translation((0.0, -LAUNCHER_RAW_TURNTABLE_Y, -LAUNCHER_RAW_Z_MIN))
    )
    src.data.update()
    prepare_pbr_material(src, 'NodLauncherPBR')
    hybrid.decimate_to_budget(src, LAUNCHER_TRIS)
    hybrid.normalize_textures(src, max_size=1024)

    turret = kit.parent(kit.empty('Turret', TURRET_POS), body)
    cannon = kit.parent(kit.empty('Cannon', MOUNT), turret)

    turntable = _bisect_z_band(src, 'LauncherTurntable', None, LAUNCHER_Z_SPLIT, m['armour_dark'])
    kit.parent(turntable, turret)

    pods_housing = _bisect_z_band(src, 'LauncherPods', LAUNCHER_Z_SPLIT, None, m['armour_dark'])
    kit.parent(pods_housing, cannon)

    bpy.data.objects.remove(src, do_unlink=True)

    # Dark bore backing plates, rear armored exhaust caps (seals through-holes), + top RemapLauncherTop
    cannon_extras = []
    for s in (-1, 1):
        cannon_extras += [
            box(f'BorePlug{s}', m['dark'], (0.090, 0.018, 0.048), (s * 0.077, TUBE_Y + 0.024, TUBE_Z), bevel=0),
            box(f'RearCap{s}', m['armour_dark'], (0.094, 0.014, 0.054), (s * 0.077, 0.278, TUBE_Z), bevel=0.002),
            *detail.grille(f'RearVent{s}', m['steel'], m['dark'], (s * 0.077, 0.285, TUBE_Z), 0.068, 0.032, 'Y', 3, 0.005),
            box(f'LauncherTop{s}', m['remap_launcher'], (0.054, 0.106, 0.005), (s * 0.077, 0.174, 0.384), bevel=0.0015),
        ]
    kit.parent(kit.merge('LauncherExtras', cannon_extras, MOUNT), cannon)

    # Recoiling twin 3-tube missile banks (PodL / PodR) + FlashL / FlashR
    banks = []
    for s, side in ((-1, 'L'), (1, 'R')):
        parts = []
        for k, tx in enumerate(TUBES_X):
            p = Vector((s * tx, TUBE_Y, TUBE_Z))
            turn = (math.pi / 2, 0, 0)
            parts += [
                cylinder(f'TubeSleeve{s}{k}', m['steel'], 0.0112, 0.020, p + Vector((0, 0.002, 0)),
                         rotation=turn, segments=10, bevel=0),
                cylinder(f'TubeBore{s}{k}', m['dark'], 0.0080, 0.006, p - Vector((0, 0.006, 0)),
                         rotation=turn, segments=8, bevel=0),
                cylinder(f'Nose{s}{k}', m['remap_missile'], 0.0068, 0.014, p - Vector((0, 0.006, 0)),
                         rotation=(-math.pi / 2, 0, 0), segments=8, bevel=0, radius2=0.0016),
            ]
        bank = kit.parent(kit.merge(f'Pod{side}', parts, (s * 0.077, TUBE_Y, TUBE_Z)), cannon)
        flash = kit.parent(nod.flash(m, f'Flash{side}', (s * TUBES_X[1], TUBE_Y - 0.036, TUBE_Z), 0.042), cannon)
        banks.append((bank, flash))
    return turret, cannon, banks


def build():
    """Assembles the complete hybrid STNK rig, sets up Idle/Walk/Fire clips, and restores rest pose."""
    root, body = nod.start('NodStealthTank', 'StealthTank', WALK_SPEED)
    m = materials()

    build_hull(m, body)
    wheels = build_pods(m, body)
    _turret, _cannon, banks = build_launcher(m, body)

    nod.drive(body, wheels, WALK_FRAMES, rock=0.0025)

    # Fire: left 3-tube bank kicks back + FlashL, then right 3-tube bank kicks back + FlashR
    hidden = Vector((kit.HIDDEN,) * 3)
    for k, (obj, flash) in enumerate(banks):
        start = k * 6
        kit.keys(flash, 'scale', {0: hidden, start: Vector((1, 1, 1)), start + 2: Vector((1.3, 1.5, 1.3)), start + 4: hidden,
                                  FIRE_FRAMES: hidden}, 'CONSTANT')
        kit.to_track(flash, 'Fire')
        rest = obj.location.copy()
        kick = rest + Vector((0, 0.016, 0))
        kit.keys(obj, 'location', {0: rest, start: rest, start + 2: kick, start + 4: kick, start + 11: rest, FIRE_FRAMES: rest})
        kit.to_track(obj, 'Fire')
        obj.location = rest
        flash.scale = hidden

    flashes = [f for _, f in banks]
    walker.hide(flashes, kit.IDLE_END, 'Idle')
    walker.hide(flashes, WALK_FRAMES, 'Walk')

    rest = {
        obj.name: (obj.location.copy(), obj.rotation_euler.copy(), obj.rotation_quaternion.copy(), obj.scale.copy())
        for obj in kit.collection().objects
    }
    nod.hold_rest(rest)
    body.location, body.rotation_euler = (0, 0, 0), (0, 0, 0)
    for w in wheels:
        w.rotation_euler = (0, 0, 0)
    for obj, flash in banks:
        flash.scale = hidden
    nod.finish(root, SCALE)
    return len(kit.collection().objects), body, wheels, banks


def export_rest_glb(body, wheels, banks, path=OUT):
    """Exports ``OUT`` in the verified rest pose (muting NLA tracks + ``export_current_frame=True``)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tracks = [t for obj in bpy.data.objects if obj.animation_data for t in obj.animation_data.nla_tracks]
    for track in tracks:
        track.mute = True
    try:
        body.location, body.rotation_euler = (0, 0, 0), (0, 0, 0)
        for w in wheels:
            w.rotation_euler = (0, 0, 0)
        hidden = Vector((kit.HIDDEN,) * 3)
        for _obj, flash in banks:
            flash.scale = hidden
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


def render_diagnostic_views(out_dir, target=Vector((0, 0, 0.16))):
    """Renders front (-Y), rear (+Y), side (+X), and isometric Idle/Walk/Fire previews."""
    walker.previews(out_dir, {'Idle': [0], 'Walk': [0, 10], 'Fire': [1, 7]}, scale=1.35, target=target)

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    world = scene.world or bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.35, 0.37, 0.42, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9

    if 'PreviewGround' not in bpy.data.objects:
        bpy.ops.mesh.primitive_plane_add(size=12)
        ground = bpy.context.active_object
        ground.name = 'PreviewGround'
        ground.data.materials.append(kit.material('PreviewGround', kit.srgb('#5c584e'), 1.0))

    if 'PreviewSun' not in bpy.data.objects:
        sun_data = bpy.data.lights.new('PreviewSun', 'SUN')
        sun_data.energy = 4.0
        sun_data.angle = math.radians(3)
        sun = bpy.data.objects.new('PreviewSun', sun_data)
        scene.collection.objects.link(sun)
        sun.rotation_euler = Vector((-5, -4, 9)).to_track_quat('Z', 'Y').to_euler()

    cam_data = bpy.data.cameras.new('OrthoViewCam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 1.25
    cam = bpy.data.objects.new('OrthoViewCam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    walker.solo('Idle')
    scene.frame_set(0)
    views = {
        'front': Vector((0, -5, 1.1)),
        'rear': Vector((0, 5, 1.1)),
        'side': Vector((5, 0, 1.0)),
    }
    os.makedirs(out_dir, exist_ok=True)
    for name, offset in views.items():
        cam.location = target + offset
        cam.rotation_euler = (-offset).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(out_dir, f'view_{name}.png')
        bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    count, body, wheels, banks = build()
    print('objects', count, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    export_info = export_rest_glb(body, wheels, banks, OUT)
    budget = hybrid.check_glb_budget(OUT, MAX_BYTES, MAX_TRIS)
    print('export', export_info, flush=True)
    print('budget', budget, flush=True)
    if '--preview' in args:
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        build()
        render_diagnostic_views(args[args.index('--preview') + 1])


if __name__ == '__main__' and bpy.app.background:
    main()
