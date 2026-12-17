"""
Tiberian Fallout – GDI Titan (MMCH), hybrid Higgsfield PBR + precision Blender rig.

Combines neutral-lit Higgsfield PBR sub-assemblies (``blender/sources/MMCH/torso.glb``
and ``leg.glb``) with crisp precision Blender parts (120mm cannon barrel & muzzle brake,
muzzle flash, whip antennas, roof beacon + additive glow, vision blocks, rear vents,
and clean ``RemapPlate`` house-colour panels), bound to the ``walker.py`` joint rig.

Rig: empties, no armature (see walker.py): Body → torso and gun, Hip → Knee → Ankle.

Nodes the game uses: "Cannon" (the barrel, tipped towards the target; its origin is
the breech), "Flash" (the muzzle).

Animations (glTF clips, merged from the NLA tracks of the same name)
    Idle    loop, 2 s: the body breathes
    Walk    loop, 1.6 s (two heavy steps); the root's walkSpeed (glTF extras) is the
            ground speed in cells per second at which the feet do not slide
    Fire    once, 1 s: the cannon fires, its barrel recoils and runs out again

Run headless:

    blender -b --factory-startup --python blender/MMCH.py [-- --preview <dir>]

Units: 1 = one map cell. Blender Z is up; the walker looks along -Y (glTF +Z). The
origin is on the ground between its feet.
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
import walker  # noqa: E402

PROJECT = os.path.dirname(HERE)
OUT = os.path.join(PROJECT, 'public', 'models', 'MMCH.glb')
BLEND = os.path.join(HERE, 'MMCH.blend')
TORSO_SRC = os.path.join(hybrid.SOURCES_DIR, 'MMCH', 'torso.glb')
LEG_SRC = os.path.join(hybrid.SOURCES_DIR, 'MMCH', 'leg.glb')

HIP_Z = 0.60
HIP_X = 0.165
KNEE_Z = 0.345
ANKLE_Z = 0.085
THIGH = HIP_Z - KNEE_Z
SHIN = KNEE_Z - ANKLE_Z

WALK_FRAMES = 48
SWING = 0.27
BEND = 0.65
FIRE_FRAMES = 30

TORSO_SCALE = 0.39
TORSO_Y_SHIFT = -0.02
TORSO_Z_SHIFT = HIP_Z - (-0.552 * TORSO_SCALE)
LEG_RAW_Z_MIN = -0.9510
LEG_RAW_HIP_Z = 0.7212

CANNON = Vector((-0.290, -0.108, 0.855))
BARREL = 0.56
SCALE = 0.86

TORSO_TRIS = 4_400
LEG_TRIS = 2_250
MAX_BYTES = 2_500_000
MAX_TRIS = 14_000

srgb, material = kit.srgb, kit.material


def box(name, mat, size, location, bevel=0.003, rotation=(0, 0, 0)):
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


def materials():
    m = kit.materials()
    m.update({
        'pod_dark': material('PodDark', srgb('#2b3036'), 0.55, 0.65),
        'vision': material('VisionBlock', srgb('#6d91a8'), 0.12, 0.25, emission=srgb('#7ec2e4'), strength=1.4),
        'flash': material('GlowFlash', (0, 0, 0), 1.0, emission=srgb('#ffd27a'), strength=6, alpha=0.7),
        'remap': hybrid.make_remap_material('RemapPlate', '#d8b43a', roughness=0.45, metallic=0.25),
    })
    return m


def _rename_primary_material(obj, name):
    if obj.data.materials and obj.data.materials[0] is not None:
        obj.data.materials[0].name = name


def _merge_to_world(name, objects, pivot=(0, 0, 0)):
    return kit.merge(name, objects, pivot)


# --------------------------------------------------------------------------- torso

def build_torso(m, body):
    """Imports, normalizes, and decimates the Higgsfield torso mesh and adds crisp
    precision Blender details (visor, beacon, antennas, rear vents, Remap* plates)."""
    col = kit.collection()
    torso = hybrid.import_source(TORSO_SRC, 'Torso', col)
    torso.data.transform(Matrix.Translation((0, TORSO_Y_SHIFT, TORSO_Z_SHIFT)) @ Matrix.Scale(TORSO_SCALE, 4))
    torso.data.update()
    _rename_primary_material(torso, 'TitanTorsoPBR')
    hybrid.decimate_to_budget(torso, TORSO_TRIS)
    hybrid.normalize_textures(torso, max_size=1024)
    kit.parent(torso, body)

    mast_top = Vector((-0.052, 0.044, 1.112))
    ant_l_base = Vector((-0.125, 0.165, 1.022))
    ant_r_base = Vector((0.125, 0.165, 1.022))

    details = [
        # lit cockpit visor recessed under the overhanging hood + green status indicator
        box('FrontVisorFrame', m['pod_dark'], (0.145, 0.016, 0.022), (0, -0.211, 0.916), bevel=0.002),
        box('FrontVisorGlass', m['vision'], (0.130, 0.012, 0.013), (0, -0.216, 0.916), bevel=0.002),
        *detail.lamp('ChestLight', m['dark'], m['lamp_green'], (0.090, -0.222, 0.896), (0, -1, 0), 0.006),

        # left shoulder pod: recessed vision slit, white searchlight
        box('ShoulderVisorFrame', m['pod_dark'], (0.064, 0.016, 0.022), (0.295, -0.114, 0.892), bevel=0.002,
            rotation=(math.radians(15), 0, 0)),
        box('ShoulderVisorGlass', m['vision'], (0.052, 0.012, 0.013), (0.295, -0.119, 0.892), bevel=0.002,
            rotation=(math.radians(15), 0, 0)),
        cylinder('SearchlightRim', m['pod_dark'], 0.025, 0.018, (0.295, -0.050, 0.824),
                 rotation=(math.pi / 2, 0, 0), segments=14, bevel=0.002),
        cylinder('SearchlightGlass', m['lamp_white'], 0.018, 0.008, (0.295, -0.058, 0.824),
                 rotation=(math.pi / 2, 0, 0), segments=14, bevel=0),

        # roof mast warning beacon + additive halo
        cylinder('BeaconBase', m['steel'], 0.018, 0.012, mast_top + Vector((0, 0, 0.005)), segments=12, bevel=0.002),
        sphere('Beacon', m['lamp_red'], 0.014, mast_top + Vector((0, 0, 0.018)), 10),
        sphere('BeaconHalo', m['glow_red'], 0.028, mast_top + Vector((0, 0, 0.018)), 8),

        # twin asymmetric whip antennas on rear roof
        box('AntennaBaseL', m['pod_dark'], (0.026, 0.026, 0.018), ant_l_base, bevel=0.003),
        box('AntennaBaseR', m['pod_dark'], (0.026, 0.026, 0.018), ant_r_base, bevel=0.003),
        cylinder('AntennaL', m['steel'], 0.0045, 0.38, ant_l_base + Vector((-0.003, 0.008, 0.19)),
                 radius2=0.0018, segments=8, bevel=0),
        cylinder('AntennaR', m['steel'], 0.0045, 0.32, ant_r_base + Vector((0.003, 0.008, 0.16)),
                 radius2=0.0018, segments=8, bevel=0),

        # twin rear radiator grilles + tail lamp
        *detail.grille('BackVentL', m['steel'], m['dark'], (-0.062, 0.198, 0.895), 0.088, 0.095, 'Y', 4, 0.008),
        *detail.grille('BackVentR', m['steel'], m['dark'], (0.062, 0.198, 0.895), 0.088, 0.095, 'Y', 4, 0.008),
        *detail.lamp('TailLight', m['dark'], m['lamp_red'], (0.125, 0.198, 0.962), (0, 1, 0), 0.008),

        # crisp house-colour RemapPlate accents flush on chest, shoulder pod, cannon mount, and hood
        box('ChestBand', m['remap'], (0.145, 0.008, 0.042), (0, -0.233, 0.868), bevel=0.002),
        box('ShoulderPanel', m['remap'], (0.008, 0.095, 0.050), (0.365, 0.050, 0.855), bevel=0.002),
        box('MountPanel', m['remap'], (0.008, 0.095, 0.050), (-0.364, 0.042, 0.848), bevel=0.002),
        box('HoodPlate', m['remap'], (0.090, 0.068, 0.008), (0, -0.135, 0.995), bevel=0.002,
            rotation=(math.radians(28.5), 0, 0)),
    ]
    kit.parent(_merge_to_world('TorsoDetails', details), body)
    return torso


# --------------------------------------------------------------------------- cannon

def cannon(m, body):
    """Mounts the breech collar and sight lens on the torso cannon housing, builds the
    120mm cannon barrel on the ``Cannon`` pivot (origin at breech), and attaches ``Flash``."""
    mount_details = [
        cylinder('BreechCollar', m['pod_dark'], 0.048, 0.026, CANNON + Vector((0, -0.006, 0)),
                 rotation=(math.pi / 2, 0, 0), segments=16, bevel=0.003),
        box('SightFrame', m['pod_dark'], (0.044, 0.014, 0.036), (-0.290, -0.036, 0.975), bevel=0.003),
        box('SightLens', m['vision'], (0.032, 0.010, 0.024), (-0.290, -0.041, 0.975), bevel=0.002),
    ]
    kit.parent(_merge_to_world('CannonMount', mount_details, CANNON), body)

    group = walker.joint('Cannon', body, CANNON)
    tip = CANNON - Vector((0, BARREL, 0))
    barrel = [
        cylinder('Barrel', m['steel_light'], 0.025, BARREL, CANNON - Vector((0, BARREL / 2, 0)),
                 rotation=(math.pi / 2, 0, 0), segments=14),
        cylinder('BarrelSleeve', m['steel'], 0.039, 0.15, CANNON - Vector((0, 0.075, 0)),
                 rotation=(math.pi / 2, 0, 0), segments=14),
        cylinder('Evacuator', m['steel'], 0.036, 0.075, CANNON - Vector((0, BARREL * 0.54, 0)),
                 rotation=(math.pi / 2, 0, 0), segments=14),
        box('MuzzleBrake', m['steel'], (0.072, 0.068, 0.048), tip + Vector((0, 0.018, 0)), bevel=0.007),
        box('MuzzleSlot', m['dark'], (0.074, 0.020, 0.024), tip + Vector((0, 0.018, 0)), bevel=0),
    ]
    barrel += [
        cylinder(f'CoolRing{k}', m['steel'], 0.032, 0.012, CANNON - Vector((0, 0.19 + 0.034 * k, 0)),
                 rotation=(math.pi / 2, 0, 0), segments=14, bevel=0)
        for k in range(4)
    ]
    kit.parent(_merge_to_world('Barrel', barrel, CANNON), group)

    muzzle = tip - Vector((0, 0.05, 0))
    flash = _merge_to_world(
        'Flash',
        [sphere(f'Flash{k}', m['flash'], 0.058 - 0.014 * k, muzzle - Vector((0, 0.048 * k, 0)), 10) for k in range(3)],
        muzzle,
    )
    kit.parent(flash, group)
    flash.scale = (kit.HIDDEN,) * 3
    return group, flash


# --------------------------------------------------------------------------- legs

def _bisect_leg_segment(src_obj, name, z_low, z_high, cap_mat):
    """Extracts a clean Z-band from ``src_obj`` and caps cut planes with ``cap_mat``."""
    col = kit.collection()
    mesh = src_obj.data.copy()
    mesh.name = name
    if cap_mat not in list(mesh.materials):
        mesh.materials.append(cap_mat)
    cap_idx = list(mesh.materials).index(cap_mat)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    for plane_z, clear_inner, clear_outer in (
        (z_low, True, False),
        (z_high, False, True),
    ):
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

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _mirror_x(src_obj, name):
    """Mirrors ``src_obj`` across X = 0 while reversing winding to keep outward normals."""
    col = kit.collection()
    mesh = src_obj.data.copy()
    mesh.name = name
    mesh.transform(Matrix.Diagonal((-1, 1, 1, 1)))
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def prepare_leg_segments(m):
    """Imports ``leg.glb`` once, normalizes it to right-leg world coordinates, decimates
    and caps textures to 1024px, splits into Thigh/Shin/Foot, and mirrors cleanly for left."""
    col = kit.collection()
    src = hybrid.import_source(LEG_SRC, 'LegSource', col)
    scale_leg = HIP_Z / (LEG_RAW_HIP_Z - LEG_RAW_Z_MIN)
    src.data.transform(
        Matrix.Translation((-HIP_X, -0.02 * scale_leg, -LEG_RAW_Z_MIN * scale_leg))
        @ Matrix.Diagonal((scale_leg * 0.92, scale_leg, scale_leg, 1.0))
    )
    src.data.update()
    _rename_primary_material(src, 'TitanLegPBR')
    hybrid.decimate_to_budget(src, LEG_TRIS)
    hybrid.normalize_textures(src, max_size=1024)

    right = {
        'thigh': _bisect_leg_segment(src, 'Thigh-1', KNEE_Z, None, m['pod_dark']),
        'shin': _bisect_leg_segment(src, 'Shin-1', ANKLE_Z, KNEE_Z, m['pod_dark']),
        'foot': _bisect_leg_segment(src, 'Foot-1', None, ANKLE_Z, m['pod_dark']),
    }
    left = {
        'thigh': _mirror_x(right['thigh'], 'Thigh1'),
        'shin': _mirror_x(right['shin'], 'Shin1'),
        'foot': _mirror_x(right['foot'], 'Foot1'),
    }
    bpy.data.objects.remove(src, do_unlink=True)
    return {-1: right, 1: left}


def leg(m, s, body, segments):
    """Binds one leg's segments and joint machinery onto ``walker.Leg`` (Hip → Knee → Ankle)."""
    hip = Vector((s * HIP_X, 0, HIP_Z))
    knee = hip - Vector((0, 0, THIGH))
    ankle = knee - Vector((0, 0, SHIN))
    joints = walker.Leg(f'Leg{s}', body, hip, THIGH, SHIN)

    kit.parent(segments['thigh'], joints.hip)
    kit.parent(segments['shin'], joints.knee)
    kit.parent(segments['foot'], joints.ankle)

    # Hip bridge drum + outer RemapPlate hub cap + front thigh & knee plates
    hip_parts = [
        cylinder(f'HipJoint{s}', m['pod_dark'], 0.056, 0.14, hip - Vector((s * 0.045, 0, 0)),
                 rotation=(0, math.pi / 2, 0), segments=14),
        cylinder(f'HipCap{s}', m['remap'], 0.036, 0.010, hip + Vector((s * 0.097, 0.008, 0)),
                 rotation=(0, math.pi / 2, 0), segments=14, bevel=0.002),
        box(f'ThighFront{s}', m['remap'], (0.054, 0.008, 0.042),
            (s * HIP_X, -0.109, 0.525), bevel=0.002,
            rotation=(math.radians(-15), 0, 0)),
        box(f'KneeStripe{s}', m['remap'], (0.058, 0.008, 0.022),
            (s * HIP_X, -0.151, 0.392), bevel=0.002,
            rotation=(math.radians(-15), 0, 0)),
    ]
    kit.parent(_merge_to_world(f'HipDetails{s}', hip_parts, hip), joints.hip)

    # Internal knee joint drum (seals bending gap) + flush front shin RemapPlate
    knee_parts = [
        cylinder(f'KneeJoint{s}', m['pod_dark'], 0.046, 0.096, knee,
                 rotation=(0, math.pi / 2, 0), segments=14),
        box(f'ShinPlate{s}', m['remap'], (0.050, 0.008, 0.066),
            (s * HIP_X, -0.050, 0.205), bevel=0.002,
            rotation=(math.radians(-28), 0, 0)),
    ]
    kit.parent(_merge_to_world(f'KneeDetails{s}', knee_parts, knee), joints.knee)

    # Internal ankle joint drum (seals foot tilt)
    ankle_parts = [
        cylinder(f'AnkleJoint{s}', m['pod_dark'], 0.034, 0.105, ankle,
                 rotation=(0, math.pi / 2, 0), segments=12),
    ]
    kit.parent(_merge_to_world(f'AnkleDetails{s}', ankle_parts, ankle), joints.ankle)
    return joints


# --------------------------------------------------------------------------- model

def fire(group, flash):
    """The Fire clip: the shot, the barrel recoils and runs out again."""
    kit.keys(
        group,
        'location',
        {0: CANNON, 2: CANNON + Vector((0, 0.07, 0)), 6: CANNON + Vector((0, 0.07, 0)), 20: CANNON, FIRE_FRAMES: CANNON},
    )
    kit.to_track(group, 'Fire')
    kit.keys(
        flash,
        'scale',
        {0: Vector((1, 1, 1)), 2: Vector((1.3, 1.6, 1.3)), 4: Vector((kit.HIDDEN,) * 3), FIRE_FRAMES: Vector((kit.HIDDEN,) * 3)},
        'CONSTANT',
    )
    kit.to_track(flash, 'Fire')


def build():
    kit.COLLECTION = 'GDITitan'
    for obj in list(kit.collection().objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.fps = kit.FPS
    scene.frame_start = 0
    scene.frame_end = kit.IDLE_END

    m = materials()
    root = kit.empty('Titan')
    body = walker.joint('Body', root, (0, 0, 0))
    build_torso(m, body)
    group, flash = cannon(m, body)

    leg_segments = prepare_leg_segments(m)
    legs = [leg(m, s, body, leg_segments[s]) for s in (-1, 1)]

    speed = walker.walk(legs, body, [], WALK_FRAMES, SWING, BEND, hidden=[flash])
    walker.idle(body, [], legs, sway=0.008, hidden=[flash])
    walker.hold(group, 'location', CANNON, WALK_FRAMES, 'Walk')
    walker.hold(group, 'location', CANNON, kit.IDLE_END, 'Idle')
    fire(group, flash)
    walker.rest(body, [j for g in legs for j in (g.hip, g.knee, g.ankle)])
    group.location = CANNON
    flash.scale = (kit.HIDDEN,) * 3

    root.scale = (SCALE,) * 3
    root['walkSpeed'] = round(speed * SCALE, 4)
    print('walk speed', root['walkSpeed'], 'cells/s', flush=True)
    return len(kit.collection().objects), body, legs, group, flash


def export_rest_glb(body, legs, cannon_group, flash, path=OUT):
    """Exports ``OUT`` in the exact rest pose (NLA tracks muted before resetting transforms,
    with ``export_current_frame=True``) so ``Fire``/``Idle`` never leak into rest transforms."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tracks = [t for obj in bpy.data.objects if obj.animation_data for t in obj.animation_data.nla_tracks]
    for track in tracks:
        track.mute = True
    try:
        walker.rest(body, [j for g in legs for j in (g.hip, g.knee, g.ankle)])
        cannon_group.location = CANNON
        flash.scale = (kit.HIDDEN,) * 3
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
    count, body, legs, cannon_group, flash = build()
    print('objects', count, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    export_info = export_rest_glb(body, legs, cannon_group, flash, OUT)
    budget = hybrid.check_glb_budget(OUT, MAX_BYTES, MAX_TRIS)
    print('export', export_info, flush=True)
    print('budget', budget, flush=True)
    if '--preview' in args:
        # Rebuild a clean scene so export_scene.gltf side-effects cannot alter preview poses
        for obj in list(bpy.data.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        build()
        walker.previews(
            args[args.index('--preview') + 1],
            {'Idle': [0], 'Walk': [0, 12], 'Fire': [1]},
            scale=1.9,
            target=(0, 0, 0.55),
        )


if __name__ == '__main__' and bpy.app.background:
    main()
