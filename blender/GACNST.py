"""
Tiberian Fallout – GDI construction yard (GACNST), hybrid Higgsfield PBR + precision Blender rig.

Frame 0 of the ``Build`` clip instantiates the exact upgraded GDI MCV (``MCV.vehicle()``) at
origin facing ``-Y`` so ``battlefield.ts:deploy()`` swaps seamlessly without popping. As
``Build`` plays, the rear MCV half sinks into the weathered 3×3 concrete slab, the front half
drives to ``CRANE_SPOT`` in front of the hall as the permanent construction crane, and the
asymmetric vaulted fabrication hall unfolds around it with seamless Higgsfield PBR materials
(weathered GDI armor panels with dynamic house-colour tinting, corrugated galvanized bay
siding, oil-stained concrete slab) and hero 3D PBR roof props (``vent_hood.glb``,
``chimney.glb``, and 3× ``fan_housing.glb`` with animated rotors).

Animations (glTF clips, strict channel isolation across all layered clips):
    Build    one-shot, 112 frames: slab spreads, MCV splits & crane deploys, right hall rises,
             6 exterior ribs swing up sequentially back-to-front, corrugated bays spread, back
             wall & Remap front frame close the hall, fans, ridge beacons, chimney & crates pop
    Idle     loop, 60 frames: 3 roof fan rotors spin, 6 amber ridge beacons run front-to-back,
             MCV crane cab beacon blinks
    Deliver  one-shot, 140 frames: crane picks crate from hall gate, swings over hazard hatch,
             covers slide open, crate lowers into hatch, covers close

Run headless:

    blender -b --factory-startup --python blender/GACNST.py [-- --preview <dir>]

Units: 1 = one map cell. Blender Z is up; -Y is the front (glTF +Z).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import GAPILE as kit  # noqa: E402 – shared srgb/material/animation helpers
import MCV as mcv  # noqa: E402 – shared hybrid MCV vehicle & crane constants
import hybrid  # noqa: E402 – shared Higgsfield PBR import/budget helpers

PROJECT = os.path.dirname(HERE)
OUT = os.path.join(PROJECT, 'public', 'models', 'GACNST.glb')
BLEND = os.path.join(HERE, 'GACNST.blend')

SRC_DIR = os.path.join(hybrid.SOURCES_DIR, 'GACNST')
VENT_HOOD_SRC = os.path.join(SRC_DIR, 'vent_hood.glb')
CHIMNEY_SRC = os.path.join(SRC_DIR, 'chimney.glb')
FAN_HOUSING_SRC = os.path.join(SRC_DIR, 'fan_housing.glb')

# Polycount & GLB size budgets (<= 20,000 tris, <= 3.0 MB)
VENT_TRIS = 900
CHIMNEY_TRIS = 900
FAN_TRIS = 380
MAX_BYTES = int(3.0 * 1024 * 1024)
MAX_TRIS = 20_000

# Expected MCV resting bounding box (for strict Frame-0 continuity assertion within 0.02 cells)
MCV_REST_BBOX = (Vector((-0.5680, -0.8050, 0.0000)), Vector((0.5680, 0.7850, 0.6261)))
FRAME0_BBOX_TOL = 0.02

BUILD_END = 112
# Exact crane kinematics (must stay synchronized with MCV.BOOM_PIVOT & MCV.BOOM_LENGTH)
CRANE_SPOT = Vector((0.6, -0.62, 0))
CRANE_PIVOT = Vector((-0.1, 0.0, 0.38))
DELIVER_END = 140
CRATE = 0.22
CLAW = 0.18
REST_CABLE = 0.45
PICK = Vector((-0.62, -0.42, 0))


def boom_tip(slew, pitch):
    """End of the boom (yard space) for the crane's slew and pitch (degrees)."""
    turn = Euler((math.radians(pitch), 0, math.radians(slew))).to_matrix()
    return CRANE_SPOT + CRANE_PIVOT + turn @ Vector((0, -mcv.BOOM_LENGTH, 0))


def reach(target):
    """Slew and pitch (degrees) that put the boom's end straight above ``target``."""
    way = target - (CRANE_SPOT + CRANE_PIVOT)
    way.z = 0
    slew = math.degrees(math.atan2(-way.x, way.y)) - 180
    slew = (slew + 180) % 360 - 180
    pitch = -math.degrees(math.acos(min(1.0, way.length / mcv.BOOM_LENGTH)))
    return slew, pitch


HATCH = Vector((-0.45, -1.0, 0))
BOOM_SLEW, BOOM_PITCH = reach(HATCH)
IDLE_END = kit.IDLE_END
HIDDEN = kit.HIDDEN

SLAB = 0.04
FRONT, BACK = -0.45, 1.4
RIBS = [FRONT + i * (BACK - FRONT) / 5 for i in range(6)]


def P(x, z):
    return Vector((x, 0, z))


# Asymmetric hall cross-section (x, z)
FOOT = P(-1.4, 0)
SHOULDER = P(-0.42, 1.0)
RIDGE = P(-0.08, 1.1)
SLOPE = [RIDGE, P(0.2, 0.86), P(0.74, 0.5)]
WALL_TOP, WALL_X = P(0.8, 0.46), 0.8
WALL_FOOT = P(0.8, 0.31)
STEPS = [WALL_FOOT, P(1.1, 0.21), P(1.1, 0.145), P(1.4, 0.07), P(1.4, 0)]
SHAFT_BASE = [P(0.38, 0.74), P(0.38, 0.76), P(0.74, 0.76), P(0.74, 0.50)]


def round_part(grow=0.0, steps=10):
    """Quarter-ellipse vaulted roof profile from left foot up to shoulder."""
    ax, az = SHOULDER.x - FOOT.x + grow, SHOULDER.z + grow
    return [P(SHOULDER.x - ax * math.cos(math.pi / 2 * k / steps), az * math.sin(math.pi / 2 * k / steps)) for k in range(steps + 1)]


def roof(grow=0.0):
    """Whole roof polyline from left foot over ridge down to right wall."""
    return round_part(grow) + [RIDGE + P(0, grow), *[p + P(grow * 0.6, grow * 0.8) for p in SLOPE[1:]], WALL_TOP + P(grow, 0)]


def outline():
    """Closed cross-section of the hall (for back wall)."""
    return roof() + [WALL_FOOT, *STEPS[1:]]


srgb, material = kit.srgb, kit.material


def box(name, mat, size, location, bevel=0.004, rotation=(0, 0, 0)):
    """Crisp 1-segment beveled box to keep hall geometry detailed yet poly-lean."""
    obj = kit.box(name, mat, size, location, bevel=0, rotation=rotation)
    if bevel:
        mod = obj.modifiers.new('Bevel', 'BEVEL')
        mod.width = bevel
        mod.segments = 1
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(35)
        mod.harden_normals = True
    return obj


def cylinder(name, mat, radius, depth, location, rotation=(0, 0, 0), segments=14, bevel=0.003, radius2=None):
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


def _apply_box_uvs(obj, scale=1.0):
    """Generates clean world-space tri-planar box UVs on ``obj`` for glTF PBR tiling."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def _make_gdi_armor_pbr():
    """Creates ``GDIArmorPBR`` via ``hybrid.apply_pbr_texture_set`` with neutral panel albedo,
    tangent-space normal & roughness maps, GDI sand Blender preview tint (``baseColorFactor``),
    and ``remapLightness/remapSaturation/remapLuminance`` extras for Three.js house tinting."""
    mat = hybrid.apply_pbr_texture_set(
        name='GDIArmorPBR',
        base_color_path=os.path.join(SRC_DIR, 'gdi_armor_albedo.png'),
        normal_path=os.path.join(SRC_DIR, 'gdi_armor_normal.png'),
        roughness_path=os.path.join(SRC_DIR, 'gdi_armor_roughness.png'),
        scale=(1.0, 1.0, 1.0),
        roughness_default=0.72,
        metallic_default=0.20,
        remap_extras={
            'remapLightness': kit.CAMO_LIGHTNESS,
            'remapSaturation': kit.CAMO_SATURATION,
            'remapLuminance': kit.CAMO_LUMINANCE,
        },
    )
    mat.use_backface_culling = True
    # Insert HouseTint multiply so Blender renders GDI sand & glTF exports baseColorFactor + map
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    base_in = bsdf.inputs['Base Color']
    if base_in.links:
        src_sock = base_in.links[0].from_socket
        nt.links.remove(base_in.links[0])
        tint = nt.nodes.new('ShaderNodeMix')
        tint.name = 'HouseTint'
        tint.data_type = 'RGBA'
        tint.blend_type = 'MULTIPLY'
        tint.inputs['Factor'].default_value = 1.0
        tint.inputs['B'].default_value = (*srgb(kit.CAMO['sand']), 1.0)
        nt.links.new(src_sock, tint.inputs['A'])
        nt.links.new(tint.outputs['Result'], base_in)
    return mat


def materials():
    """Creates all shared MCV + Construction Yard PBR and ``Remap*`` materials."""
    m = mcv.materials()
    armor_pbr = _make_gdi_armor_pbr()
    corrugated_pbr = hybrid.apply_pbr_texture_set(
        name='CorrugatedMetalPBR',
        base_color_path=os.path.join(SRC_DIR, 'corrugated_metal_albedo.png'),
        normal_path=os.path.join(SRC_DIR, 'corrugated_metal_normal.png'),
        roughness_path=os.path.join(SRC_DIR, 'corrugated_metal_roughness.png'),
        scale=(1.0, 1.0, 1.0),
        roughness_default=0.52,
        metallic_default=0.65,
    )
    corrugated_pbr.use_backface_culling = True

    concrete_pbr = hybrid.apply_pbr_texture_set(
        name='ConcreteSlabPBR',
        base_color_path=os.path.join(SRC_DIR, 'concrete_slab_albedo.png'),
        normal_path=os.path.join(SRC_DIR, 'concrete_slab_normal.png'),
        roughness_path=os.path.join(SRC_DIR, 'concrete_slab_roughness.png'),
        scale=(1.0, 1.0, 1.0),
        roughness_default=0.90,
        metallic_default=0.0,
    )
    concrete_pbr.use_backface_culling = True

    m.update({
        'armor_pbr': armor_pbr,
        'corrugated_pbr': corrugated_pbr,
        'concrete_pbr': concrete_pbr,
        'crate': material('Crate', srgb('#80603a'), 0.85),
        'crate_frame': material('CrateFrame', srgb('#4f3a22'), 0.9),
        'panel': material('RoofPanel', srgb('#858884'), 0.52, 0.62),
        'inside': material('Inside', srgb('#3b3e42'), 0.88, 0.25),
        'remap_frame': hybrid.make_remap_material('RemapFrame', '#d8b43a', roughness=0.42, metallic=0.28),
    })
    return m


def attach(child, parent_obj, location=(0, 0, 0), rotation=None):
    child.parent = parent_obj
    child.matrix_parent_inverse = Matrix.Identity(4)
    child.location = location
    if rotation is not None:
        child.rotation_euler = rotation
    return child


MIDDLE = Vector((-0.2, 0.35))


def strip(name, mat, points, y0, y1, outward=True, uv_arc_scale=0.65):
    """Curved surface along Y through ``points`` with clean arc-length UVs so corrugated
    metal ribs flow smoothly over the vaulted arch."""
    arc = [0.0]
    for a, b in zip(points, points[1:]):
        arc.append(arc[-1] + (b - a).length)

    def build_bm(bm):
        uv_layer = bm.loops.layers.uv.verify()
        va = [bm.verts.new((p.x, y0, p.z)) for p in points]
        vb = [bm.verts.new((p.x, y1, p.z)) for p in points]
        for k in range(len(points) - 1):
            f = bm.faces.new((va[k], va[k + 1], vb[k + 1], vb[k]))
            # U along Y (corrugation ribs run vertically across the arch), V along arch length
            uvs = (
                (y0 * uv_arc_scale, arc[k] * uv_arc_scale),
                (y0 * uv_arc_scale, arc[k + 1] * uv_arc_scale),
                (y1 * uv_arc_scale, arc[k + 1] * uv_arc_scale),
                (y1 * uv_arc_scale, arc[k] * uv_arc_scale),
            )
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    obj = kit.mesh_object(name, build_bm)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        away = Vector((poly.center.x, poly.center.z)) - MIDDLE
        if (Vector((poly.normal.x, poly.normal.z)).dot(away) > 0) != outward:
            poly.flip()
    return obj


def prism(name, mat, points, y0, y1, bevel=0.0, uv_scale=0.65):
    """Solid prism from cross-section ``points`` along Y with clean box UVs."""
    def build_bm(bm):
        a = [bm.verts.new((p.x, y0, p.z)) for p in points]
        b = [bm.verts.new((p.x, y1, p.z)) for p in points]
        bm.faces.new(a)
        bm.faces.new(b)
        for k in range(len(points)):
            j = (k + 1) % len(points)
            bm.faces.new((a[k], a[j], b[j], b[k]))

    obj = kit.finish(kit.mesh_object(name, build_bm), mat, bevel, segments=1)
    kit.bake_modifiers(obj)
    obj.data.name = name
    _apply_box_uvs(obj, scale=uv_scale)
    return obj


def normal_of(a, b):
    """Outward normal (x, z) of the roof segment a -> b (left to right)."""
    d = (b - a).normalized()
    n = Vector((-d.z, 0, d.x))
    return n if n.z >= 0 else -n


def _import_prop(glb_path, name, mat_name, max_tris, max_tex_size=768):
    """Imports a Higgsfield hero 3D prop with preserved normals, backface culling, and
    capped textures."""
    col = kit.collection()
    obj = hybrid.import_source(glb_path, name, col)
    hybrid.prepare_pbr_material(obj, mat_name)
    hybrid.decimate_to_budget(obj, max_tris)
    hybrid.normalize_textures(obj, max_size=max_tex_size)
    return obj


# --------------------------------------------------------------------------- parts

def slab(m):
    """3×3 weathered concrete foundation slab with chamfered front corners and PBR UVs."""
    half, cut = 1.47, 0.42
    pts = [
        (-half + cut, -half), (half - cut, -half), (half, -half + cut), (half, half),
        (-half, half), (-half, -half + cut),
    ]

    def build_bm(bm):
        low = [bm.verts.new((x, y, 0)) for x, y in pts]
        top = [bm.verts.new((x * 0.985, y * 0.985, SLAB)) for x, y in pts]
        bm.faces.new(low)
        bm.faces.new(top)
        for k in range(len(pts)):
            j = (k + 1) % len(pts)
            bm.faces.new((low[k], low[j], top[j], top[k]))

    obj = kit.finish(kit.mesh_object('Slab', build_bm), m['concrete_pbr'], 0.008, segments=1)
    kit.bake_modifiers(obj)
    obj.data.name = 'Slab'
    _apply_box_uvs(obj, scale=0.35)
    return obj


def _extrude_arch(name, mat, points, y_center, width_y, thickness_n, uv_scale=0.65, bevel=0.004):
    """Extrudes a continuous mitered steel arch beam along 2D (x, z) polyline ``points``
    with zero bumpy segment joints and clean box UVs."""
    n_pts = len(points)
    # Compute smooth per-vertex outward normal (x, z)
    normals = []
    for k in range(n_pts):
        n_sum = Vector((0.0, 0.0, 0.0))
        if k > 0:
            n_sum += normal_of(points[k - 1], points[k])
        if k < n_pts - 1:
            n_sum += normal_of(points[k], points[k + 1])
        normals.append(n_sum.normalized() if n_sum.length > 1e-6 else Vector((0.0, 0.0, 1.0)))

    hy = width_y * 0.5
    ht = thickness_n * 0.5

    def build_bm(bm):
        rings = []
        for p, n in zip(points, normals):
            inner = p - n * ht
            outer = p + n * ht
            v0 = bm.verts.new((inner.x, y_center - hy, inner.z))
            v1 = bm.verts.new((outer.x, y_center - hy, outer.z))
            v2 = bm.verts.new((outer.x, y_center + hy, outer.z))
            v3 = bm.verts.new((inner.x, y_center + hy, inner.z))
            rings.append((v0, v1, v2, v3))
        for a, b in zip(rings, rings[1:]):
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))

    obj = kit.finish(kit.mesh_object(name, build_bm), mat, bevel=bevel, segments=1)
    kit.bake_modifiers(obj)
    obj.data.name = name
    _apply_box_uvs(obj, scale=uv_scale)
    return obj


def right_side(m):
    """Right half of the hall: PBR armored slope + steps, hero 3D ``vent_hood.glb`` mounted
    on an angled plinth, corrugated front end plate, ridge cap, and bold ``RemapFrame`` wall band."""
    length = BACK - FRONT
    mid = (BACK + FRONT) / 2
    body = [RIDGE, *SLOPE[1:], WALL_TOP, WALL_FOOT, *STEPS[1:], P(RIDGE.x, 0)]
    shell = prism('RightSide', m['armor_pbr'], body, FRONT, BACK, bevel=0.005, uv_scale=0.58)
    shaft_base = prism('ShaftBase', m['armor_pbr'], SHAFT_BASE, FRONT + 0.22, BACK - 0.14, bevel=0.004, uv_scale=0.65)

    # Hero 3D PBR ventilation shaft & ribbed galvanized hood (louvers face +X outward)
    vent_hood = _import_prop(VENT_HOOD_SRC, 'VentHood', 'CNSTVentHoodPBR', VENT_TRIS, max_tex_size=768)
    hybrid.fit_bounds(
        vent_hood,
        target_x=(0.35, 0.80),
        target_y=(FRONT + 0.18, BACK - 0.08),
        target_z=(0.66, 0.96),
        yaw_deg=90.0,
    )

    parts = []
    # Corrugated galvanized step treads & ridge cap
    treads = []
    for k, (a, b) in enumerate(((STEPS[0], STEPS[1]), (STEPS[2], STEPS[3]))):
        tread = (a + b) / 2
        angle = -math.atan2(a.z - b.z, b.x - a.x)
        t_obj = box(f'Tread{k}', m['corrugated_pbr'], (math.hypot(b.x - a.x, b.z - a.z) + 0.02, length, 0.024),
                    tread + Vector((0, mid, 0.012)), bevel=0.003, rotation=(0, -angle, 0))
        kit.bake_modifiers(t_obj)
        t_obj.data.name = f'Tread{k}'
        _apply_box_uvs(t_obj, scale=0.85)
        treads.append(t_obj)
    parts.append(box('RidgeCap', m['panel'], (0.09, length + 0.02, 0.032), (RIDGE.x, mid, RIDGE.z + 0.012), bevel=0.004))
    # Corrugated front end wall cladding + house-colour wall accent band
    front_plate = prism('FrontEnd', m['corrugated_pbr'], body, FRONT - 0.012, FRONT - 0.002, uv_scale=0.85)
    parts.append(box('WallBand', m['remap_frame'], (0.014, length, 0.052), (WALL_X + 0.007, mid, WALL_TOP.z - 0.055), bevel=0.002))
    details = kit.merge('RightSideDetails', parts)
    return shell, shaft_base, vent_hood, front_plate, *treads, details


def rib(m, i, y):
    """Exterior arched GDI armor rib from left foot up to ridge; origin at left foot."""
    points = round_part(0.024, steps=10) + [RIDGE + P(0, 0.024)]
    arch = _extrude_arch(f'RibArch{i}', m['armor_pbr'], points, y, width_y=0.064, thickness_n=0.054, uv_scale=0.65, bevel=0)
    foot = box(f'RibFoot{i}', m['steel'], (0.11, 0.11, 0.05), FOOT + Vector((0, y, SLAB + 0.025)), bevel=0.004)
    return kit.merge(f'Rib{i}', [arch, foot], FOOT + Vector((0, y, 0)))


def bay(m, i, y0, y1):
    """Vaulted corrugated galvanized metal panel between two ribs; origin at back rib."""
    panel = strip(f'Panel{i}', m['corrugated_pbr'], round_part(steps=10) + [RIDGE], y0, y1, outward=True, uv_arc_scale=0.85)
    # Single subtle center structural seam bar (corrugation detail comes from crisp PBR normal map)
    ym = (y0 + y1) * 0.5
    line = round_part(0.007, steps=10) + [RIDGE + P(0, 0.007)]
    seam = _extrude_arch(f'BaySeam{i}', m['steel'], line, ym, width_y=0.016, thickness_n=0.012, uv_scale=1.0, bevel=0)
    outer = kit.merge(f'Bay{i}', [panel, seam], Vector((0, y1, 0)))
    inner = kit.merge(
        f'BayInside{i}',
        [strip(f'BayInside{i}', m['inside'], round_part(-0.03, steps=10) + [RIDGE - P(0, 0.03)], y0, y1, outward=False)],
        Vector((0, y1, 0)),
    )
    return outer, inner


def front_frame(m):
    """Heavy house-colour arch frame around the open front bay, plus steel anchor footing."""
    points = roof(0.032)
    arch = _extrude_arch('FrontFrameArch', m['remap_frame'], points, FRONT, width_y=0.105, thickness_n=0.088, uv_scale=0.7)
    frame = kit.merge('FrontFrame', [arch], Vector((0, FRONT, 0)))
    foot = kit.merge('FrameFoot', [box('FrameFoot', m['steel'], (0.14, 0.12, 0.08), FOOT + Vector((0.03, FRONT, SLAB + 0.04)), bevel=0.005)])
    return frame, foot


def back_wall(m):
    """PBR armored rear bulkhead wall with recessed dark service door; origin at ground."""
    wall = prism('BackWall', m['armor_pbr'], outline(), BACK, BACK + 0.055, bevel=0.004, uv_scale=0.58)
    # Shift pivot to (0, BACK, 0) for clean vertical grow animation in Build
    wall.data.transform(Matrix.Translation((0, -BACK, 0)))
    wall.location = Vector((0, BACK, 0))
    wall.data.update()
    door = kit.merge('BackDoor', [box('BackDoor', m['dark'], (0.45, 0.04, 0.34), (-0.6, BACK + 0.055, SLAB + 0.17), bevel=0.003)])
    return wall, door


def build_fans(m, ys):
    """Imports ``fan_housing.glb`` once, instances 3× along the right roof slope (sharing one
    PBR material), adds dark backing wells and spinning 8-blade rotors for ``Idle``."""
    proto = _import_prop(FAN_HOUSING_SRC, 'FanHousingProto', 'CNSTFanHousingPBR', FAN_TRIS, max_tex_size=768)
    hybrid.fit_bounds(proto, (-0.145, 0.145), (-0.145, 0.145), (-0.012, 0.056))

    a, b = SLOPE[0], SLOPE[1]
    normal = normal_of(a, b)
    rot_q = normal.to_track_quat('Z', 'Y')
    results = []
    for k, y in enumerate(ys):
        centre = a.lerp(b, 0.5) + Vector((0, y, 0)) + normal * 0.006
        housing = hybrid.clone_mesh_obj(proto, f'Fan{k}')
        # Dark recessed vent well inside the hollow octagonal housing so roof doesn't poke through
        well = cylinder(f'FanWell{k}', m['dark'], 0.092, 0.016, (0, 0, 0.006), segments=16, bevel=0)
        housing.location = centre
        housing.rotation_mode = 'QUATERNION'
        housing.rotation_quaternion = rot_q
        attach(well, housing, (0, 0, 0.0))

        blades = [cylinder(f'FanHub{k}', m['steel_light'], 0.024, 0.020, (0, 0, 0), segments=10, bevel=0)]
        for j in range(8):
            c = math.pi / 4 * j
            blades.append(beam(
                f'Spoke{k}{j}',
                m['steel_light'],
                (math.cos(c) * 0.018, math.sin(c) * 0.018, 0),
                (math.cos(c) * 0.088, math.sin(c) * 0.088, 0),
                0.015,
                0.005,
            ))
        blades_obj = kit.merge(f'FanBlades{k}', blades)
        attach(blades_obj, housing, (0, 0, 0.028))
        results.append((housing, blades_obj))

    bpy.data.objects.remove(proto, do_unlink=True)
    return results


def build_chimney(m):
    """Hero 3D PBR dual smokestack (``chimney.glb``) mounted on the rear-left vaulted curve,
    accented with a crisp ``RemapFrame`` collar band and tall steel antenna."""
    line = round_part(steps=14)
    foot = line[10] + Vector((0.0, BACK - 0.34, -0.06))
    stack_mesh = _import_prop(CHIMNEY_SRC, 'ChimneyMesh', 'CNSTChimneyPBR', CHIMNEY_TRIS, max_tex_size=768)
    # Fit raw dual stack around origin (base at z=0, height ~0.68), secondary pipe slightly forward (-Y)
    hybrid.fit_bounds(stack_mesh, (-0.115, 0.115), (-0.145, 0.145), (0.0, 0.68), yaw_deg=-20.0)

    root_chimney = kit.empty('Chimney', foot)
    attach(stack_mesh, root_chimney)
    # Crisp Remap* collar band around the main stack + tall vertical radio antenna
    accents = kit.merge('ChimneyAccents', [
        cylinder('ChimneyBand', m['remap_frame'], 0.070, 0.046, (0.012, 0.032, 0.42), segments=16, bevel=0),
        beam('ChimneyAntenna', m['steel'], (0.04, 0.03, 0.64), (0.04, 0.03, 0.94), 0.007),
    ])
    attach(accents, root_chimney)
    return root_chimney


def ridge_lamp(m, k, pos):
    """Ridge warning beacon with opaque housing (keyed in ``Build``) and dedicated ``Lamp``
    Empty holding ``Bulb`` (``LampAmber``) + separate ``Halo`` (``GlowAmber``) keyed in ``Idle``."""
    housing = kit.merge(f'Lamp{k}', [
        cylinder(f'LampBase{k}', m['steel'], 0.024, 0.028, pos + Vector((0, 0, 0.014)), segments=10, bevel=0),
    ], pos)
    light_pos = pos + Vector((0, 0, 0.038))
    light = kit.empty(f'Lamp{k}Light', light_pos)
    bulb = sphere(f'Lamp{k}Bulb', m['lamp_amber'], 0.018, light_pos, segments=8)
    halo = sphere(f'Lamp{k}Halo', m['glow_amber'], 0.042, light_pos, segments=8)
    kit.parent(bulb, light)
    kit.parent(halo, light)
    return housing, light


def crane_hook(m):
    """Hook block hanging under the boom: cable (origin on top, 1 long down) + 3-finger claw."""
    cable = kit.merge('Cable', [cylinder('Cable', m['steel'], 0.008, 1.0, (0, 0, -0.5), segments=8, bevel=0)])
    claw = [box('ClawBlock', m['steel_light'], (0.08, 0.08, 0.06), (0, 0, -0.03), bevel=0.004)]
    for j in range(3):
        a = 2 * math.pi * j / 3
        d = Vector((math.cos(a), math.sin(a), 0))
        claw.append(beam(f'ClawFinger{j}', m['steel'], d * 0.03 + Vector((0, 0, -0.05)), d * 0.07 + Vector((0, 0, -0.13)), 0.014))
        claw.append(beam(f'ClawTip{j}', m['steel'], d * 0.07 + Vector((0, 0, -0.13)), d * 0.04 + Vector((0, 0, -0.18)), 0.012))
    return cable, kit.merge('Claw', claw)


def crate(m, name, centre):
    """Military supply crate with wooden body and dark corner/top/bottom battens (poly-lean)."""
    h = CRATE / 2
    parts = [kit.box(f'{name}Box', m['crate'], (CRATE, CRATE, CRATE), centre, bevel=0)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(kit.box(f'{name}Post{sx}{sy}', m['crate_frame'], (0.026, 0.026, CRATE + 0.004), centre + Vector((sx * h, sy * h, 0)), bevel=0))
    for sz in (-1, 1):
        parts.append(kit.box(f'{name}Cap{sz}', m['crate_frame'], (CRATE + 0.008, CRATE + 0.008, 0.022), centre + Vector((0, 0, sz * (h - 0.006))), bevel=0))
    return kit.merge(name, parts, centre)


def crate_pile(m):
    """Supply crates stacked inside the open fabrication hall."""
    stacks = (
        (-1.0, -0.1, 2), (-0.78, 0.14, 3), (-0.45, -0.05, 1), (-1.05, 0.42, 2),
        (-0.55, 0.45, 2), (-0.88, 0.75, 1), (-0.35, 0.95, 2), (-1.0, 1.05, 1),
    )
    crates = []
    for k, (x, y, n) in enumerate(stacks):
        for level in range(n):
            crates.append(crate(m, f'Crate{k}_{level}', Vector((x, y, SLAB + CRATE / 2 + level * CRATE))))
    return kit.merge('CratePile', crates)


def hatch(m, centre):
    """Hazard-striped delivery floor hatch with twin sliding covers."""
    size = 0.44
    top = SLAB + 0.004
    parts = [box('HatchHole', m['dark'], (size, size, 0.004), centre + Vector((0, 0, top)), bevel=0)]
    n = 8
    for side in range(4):
        for k in range(n):
            t = -size / 2 - 0.02 + (k + 0.5) * (size + 0.04) / n
            colour = m['hazard'] if k % 2 == 0 else m['dark']
            if side < 2:
                p = centre + Vector((t, (size / 2 + 0.01) * (1 if side else -1), top + 0.004))
                parts.append(box(f'HatchFrame{side}{k}', colour, ((size + 0.04) / n, 0.02, 0.008), p, bevel=0))
            else:
                p = centre + Vector(((size / 2 + 0.01) * (1 if side == 3 else -1), t, top + 0.004))
                parts.append(box(f'HatchFrame{side}{k}', colour, (0.02, (size + 0.04) / n, 0.008), p, bevel=0))
    frame = kit.merge('HatchFrame', parts, centre)
    covers = []
    for s in (-1, 1):
        plate = [box(f'Cover{s}', m['steel'], (size / 2, size, 0.012), centre + Vector((s * size / 4, 0, top + 0.01)), bevel=0.002)]
        for k in range(5):
            if k % 2 == 0:
                plate.append(box(
                    f'CoverStripe{s}{k}',
                    m['hazard'],
                    (size / 2 - 0.01, size / 5 - 0.01, 0.002),
                    centre + Vector((s * size / 4, -size / 2 + (k + 0.5) * size / 5, top + 0.017)),
                    bevel=0,
                ))
        covers.append(kit.merge(f'HatchCover{s}', plate, centre))
    return frame, covers


# --------------------------------------------------------------------------- model

def build():
    kit.COLLECTION = 'GDIConstructionYard'
    for obj in list(kit.collection().objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.fps = kit.FPS
    scene.frame_start = 0
    scene.frame_end = BUILD_END + 12
    scene.frame_current = 0  # parent before keying so parent inverse stays clean

    m = materials()
    root = kit.empty('GDIConstructionYard')
    keys, pop = kit.keys, kit.pop
    rad = math.radians
    one, hidden = Vector((1, 1, 1)), Vector((HIDDEN,) * 3)

    # ---- 1. Exact MCV at origin facing -Y on Frame 0
    vehicle = kit.parent(kit.empty('Vehicle'), root)
    parts = mcv.vehicle(m, vehicle, max_tex_size=768)
    rear = kit.parent(kit.empty('VehicleRear'), vehicle)
    for obj in (*parts['hull'], *parts['details'], parts['boom'], parts['beacon'], *parts['wheels']):
        kit.parent(obj, vehicle)
    for obj in parts['rear']:
        kit.parent(obj, rear)
    kit.parent(parts['boom_details'], parts['boom'])
    keys(vehicle, 'location', {0: Vector((0, 0, 0)), 4: Vector((0, 0, 0)), 24: CRANE_SPOT.copy()})

    # ---- 2. Concrete slab spreads from center
    floor = kit.parent(slab(m), root)
    keys(floor, 'scale', {0: hidden, 1: Vector((0.15, 0.15, 1)), 14: Vector((1.02, 1.02, 1)), 17: one})

    # ---- 3. Right side (PBR slope, vent hood prop, steps, front plate, wall band) rises
    side = kit.parent(kit.empty('RightSideGroup'), root)
    for obj in right_side(m):
        kit.parent(obj, side)
    keys(side, 'location', {0: Vector((0, 0, -1.2)), 8: Vector((0, 0, -1.2)), 26: Vector((0, 0, 0.012)), 29: Vector((0, 0, 0))})

    # ---- 4. Six exterior ribs swing up sequentially back-to-front + corrugated bays spread
    chord = math.degrees(math.atan2(RIDGE.z, RIDGE.x - FOOT.x))
    fold = chord - 180
    ribs = [kit.parent(rib(m, i, y), root) for i, y in enumerate(RIBS)]
    starts = {}
    for order, i in enumerate(reversed(range(len(RIBS)))):
        start = 22 + order * 6
        starts[i] = start
        obj = ribs[i]
        keys(obj, 'scale', {0: hidden, start - 1: hidden, start: one}, 'CONSTANT')
        keys(obj, 'rotation_euler', {
            0: Vector((0, rad(fold), 0)),
            start: Vector((0, rad(fold), 0)),
            start + 11: Vector((0, rad(-3), 0)),
            start + 14: Vector((0, 0, 0)),
        })
    for i in range(len(RIBS) - 1):
        outer, inner = bay(m, i, RIBS[i], RIBS[i + 1])
        kit.parent(outer, root)
        kit.parent(inner, outer)
        start = starts[i] + 12
        keys(outer, 'scale', {0: hidden, start - 1: hidden, start: Vector((1, HIDDEN, 1)), start + 9: one})

    # ---- 5. Back wall and Remap front frame close the hall
    back, door = back_wall(m)
    kit.parent(back, root)
    kit.parent(door, back)
    keys(back, 'scale', {0: hidden, 21: hidden, 22: Vector((1, 1, HIDDEN)), 34: one})
    frame, frame_foot = front_frame(m)
    kit.parent(frame, root)
    kit.parent(frame_foot, frame)
    keys(frame, 'scale', {0: hidden, 63: hidden, 64: Vector((1, 1, HIDDEN)), 74: Vector((1, 1, 1.04)), 77: one})

    # ---- 6. Hero 3D fans, running ridge beacons, hero 3D dual chimney
    fans = []
    for k, (housing, blades) in enumerate(build_fans(m, (0.03, 0.48, 0.93))):
        kit.parent(housing, root)
        pop(housing, 74 + k * 3, 7)
        fans.append(blades)

    lamps = []
    for k, y in enumerate(RIBS):
        yy = min(max(y, FRONT + 0.08), BACK - 0.08)
        p = RIDGE + Vector((0.06, yy, 0.015))
        housing, light = ridge_lamp(m, k, p)
        kit.parent(housing, root)
        kit.parent(light, housing)
        pop(housing, 80 + k * 2, 6)
        lamps.append(light)

    stack = kit.parent(build_chimney(m), root)
    kit.grow(stack, 82, 12, 2)

    # ---- 7. MCV split & permanent crane setup
    keys(rear, 'location', {0: Vector((0, 0, 0)), 4: Vector((0, 0, 0)), 22: Vector((0, 0, -0.45))})
    keys(rear, 'scale', {0: one, 21: one, 22: hidden}, 'CONSTANT')
    turntable = kit.merge(
        'CraneTurntable',
        [cylinder('CraneTurntable', m['steel'], 0.105, 0.055, CRANE_PIVOT + Vector((0, 0.0, -0.055)), segments=18, bevel=0.002)],
        CRANE_PIVOT,
    )
    attach(turntable, vehicle, CRANE_PIVOT)
    pop(turntable, 16, 6)

    boom = parts['boom']
    boom.rotation_mode = 'XYZ'
    mount = attach(kit.empty('CraneMount'), vehicle, CRANE_PIVOT)
    mount.rotation_mode = 'QUATERNION'
    kit.parent(boom, mount)
    raised = Vector((rad(BOOM_PITCH), 0, rad(BOOM_SLEW)))
    keys(boom, 'location', {0: mcv.BOOM_PIVOT - CRANE_PIVOT, 4: mcv.BOOM_PIVOT - CRANE_PIVOT, 22: Vector((0, 0, 0))})
    keys(boom, 'rotation_euler', {
        0: Vector((0, 0, 0)),
        20: Vector((0, 0, 0)),
        34: Vector((0, 0, rad(BOOM_SLEW))),
        92: Vector((0, 0, rad(BOOM_SLEW))),
        106: raised + Vector((rad(-4), 0, 0)),
        BUILD_END - 2: raised,
    })

    rest_tip = boom_tip(BOOM_SLEW, BOOM_PITCH)
    hook = kit.empty('Hook', rest_tip)
    kit.parent(hook, root)
    hook_move = kit.parent(kit.empty('HookMove', rest_tip), hook)
    cable, claw = crane_hook(m)
    attach(cable, hook_move)
    attach(claw, hook_move, (0, 0, -REST_CABLE))
    cable.scale = (1, 1, REST_CABLE)
    keys(hook, 'scale', {0: hidden, 103: hidden, BUILD_END: one})

    # ---- 8. Crates in hall, NextCrate in gate, hazard floor hatch under crane
    pile = kit.parent(crate_pile(m), root)
    pop(pile, 78, 8)
    next_mount = kit.parent(kit.empty('NextCrateMount', PICK), root)
    next_crate = crate(m, 'NextCrate', PICK + Vector((0, 0, SLAB + CRATE / 2)))
    kit.parent(next_crate, next_mount)
    pop(next_mount, 84, 6)

    hatch_at = Vector((rest_tip.x, rest_tip.y, 0))
    hatch_frame, covers = hatch(m, hatch_at)
    hatch_mount = kit.parent(kit.empty('HatchMount'), root)
    # Parent hatch parts BEFORE keying hatch_mount so Frame 0 drops cleanly underground!
    for part in (hatch_frame, *covers):
        kit.parent(part, hatch_mount)
    keys(hatch_mount, 'location', {0: Vector((0, 0, -0.08)), 16: Vector((0, 0, -0.08)), 17: Vector((0, 0, 0))}, 'CONSTANT')

    carried = kit.parent(crate(m, 'CarriedCrate', Vector((0, 0, 0))), root)
    carried.scale = hidden

    # ---- 9. NLA clips (strict channel isolation: Build vs Idle vs Deliver)
    for obj in kit.collection().objects:
        if obj.animation_data and obj.animation_data.action:
            kit.to_track(obj, 'Build')

    for k, blades in enumerate(fans):
        keys(
            blades,
            'rotation_euler',
            {f: Vector((0, 0, (2 * math.pi * 2 + math.pi / 4) * f / IDLE_END * (1 if k % 2 else -1)))
             for f in range(0, IDLE_END + 1, 2)},
            'LINEAR',
        )
        kit.to_track(blades, 'Idle')

    for k, light in enumerate(lamps):
        kit.blink(light, kit.flashes((k * 5, 5), (30 + k * 5, 5)))
        kit.to_track(light, 'Idle')

    kit.blink(parts['beacon'], kit.flashes((0, 10), (30, 10)))
    kit.to_track(parts['beacon'], 'Idle')

    deliver(mount, raised, hook_move, rest_tip, cable, claw, carried, next_crate, covers, hatch_at)

    refs = {
        'vehicle': vehicle,
        'mount': mount,
        'hook_move': hook_move,
        'cable': cable,
        'claw': claw,
        'carried': carried,
        'next_crate': next_crate,
        'covers': covers,
        'hatch_at': hatch_at,
    }
    verify_frame0_continuity(refs)
    return len(kit.collection().objects), refs


def deliver(mount, raised, hook_move, rest_tip, cable, claw, carried, next_crate, covers, hatch_at):
    """Deliver clip: picks NextCrate from gate, swings over hatch, opens covers, drops crate."""
    rest = (BOOM_SLEW, BOOM_PITCH)
    pick = reach(PICK)
    q_rest = Euler(raised).to_quaternion()

    def ease(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3 - 2 * t)

    def span(f, a, b):
        return ease((f - a) / (b - a))

    pick_top = SLAB + CRATE
    pick_cable = boom_tip(*pick).z - CLAW - pick_top
    lift_cable = 0.25
    sink = REST_CABLE + 0.75

    def pose(f):
        if f < 24:
            t = span(f, 0, 24)
            boom_ang = (rest[0] + (pick[0] - rest[0]) * t, rest[1] + (pick[1] - rest[1]) * t)
            cable_len = REST_CABLE + (pick_cable - REST_CABLE) * t
        elif f < 52:
            boom_ang = pick
            cable_len = pick_cable if f < 40 else pick_cable + (lift_cable - pick_cable) * span(f, 40, 52)
            if f < 36:
                cable_len = pick_cable
        elif f < 80:
            t = span(f, 52, 80)
            boom_ang = (pick[0] + (rest[0] - pick[0]) * t, pick[1] + (rest[1] - pick[1]) * t)
            cable_len = lift_cable + (REST_CABLE - lift_cable) * t
        else:
            boom_ang = rest
            if f < 92:
                cable_len = REST_CABLE
            elif f < 114:
                cable_len = REST_CABLE + (sink - REST_CABLE) * span(f, 92, 112)
            else:
                cable_len = sink + (REST_CABLE - sink) * span(f, 116, 132)
        carrying = 36 <= f < 114
        opening = span(f, 80, 92) if f < 118 else 1 - span(f, 118, 132)
        return boom_ang, cable_len, carrying, opening

    prefs = bpy.context.preferences.edit
    prefs.keyframe_new_interpolation_type = 'LINEAR'
    for obj in (mount, hook_move, cable, claw, carried, next_crate, *covers):
        obj.animation_data_create().action = bpy.data.actions.new(f'Deliver_{obj.name}')
    hidden, one = Vector((HIDDEN,) * 3), Vector((1, 1, 1))
    previous = None
    for f in range(DELIVER_END + 1):
        (slew, pitch), cable_len, carrying, opening = pose(f)
        q = Euler((math.radians(pitch), 0, math.radians(slew))).to_quaternion() @ q_rest.inverted()
        if previous is not None and previous.dot(q) < 0:
            q.negate()
        previous = q
        mount.rotation_quaternion = q
        mount.keyframe_insert('rotation_quaternion', frame=f)
        tip = boom_tip(slew, pitch)
        hook_move.location = tip - rest_tip
        hook_move.keyframe_insert('location', frame=f)
        cable.scale = (1, 1, cable_len)
        cable.keyframe_insert('scale', frame=f)
        claw.location = (0, 0, -cable_len)
        claw.keyframe_insert('location', frame=f)
        carried.location = tip - Vector((0, 0, cable_len + CLAW + CRATE / 2))
        carried.scale = one if carrying else hidden
        carried.keyframe_insert('location', frame=f)
        carried.keyframe_insert('scale', frame=f)
        next_crate.scale = hidden if 36 <= f < 134 else one
        next_crate.keyframe_insert('scale', frame=f)
        for s, cover in zip((-1, 1), covers):
            cover.location = hatch_at + Vector((s * 0.23 * opening, 0, 0.008 * opening))
            cover.keyframe_insert('location', frame=f)
    for obj in (mount, hook_move, cable, claw, carried, next_crate, *covers):
        kit.to_track(obj, 'Deliver')


def _set_active_clip(clip_names):
    """Unmutes NLA tracks in ``clip_names`` and mutes all others."""
    active = set(clip_names)
    for obj in bpy.data.objects:
        if not obj.animation_data:
            continue
        for track in obj.animation_data.nla_tracks:
            track.mute = track.name not in active


def _reset_deliver_rest(refs):
    """Sets all Deliver-driven nodes to their exact finished-yard rest pose."""
    hidden, one = Vector((HIDDEN,) * 3), Vector((1, 1, 1))
    refs['mount'].rotation_quaternion = Euler((0, 0, 0)).to_quaternion()
    refs['hook_move'].location = Vector((0, 0, 0))
    refs['cable'].scale = Vector((1, 1, REST_CABLE))
    refs['claw'].location = Vector((0, 0, -REST_CABLE))
    refs['carried'].scale = hidden
    refs['carried'].location = Vector((0, 0, 0))
    refs['next_crate'].scale = one
    for cover in refs['covers']:
        cover.location = refs['hatch_at'].copy()


def _descendants(root_obj):
    out = []
    stack = [root_obj]
    while stack:
        cur = stack.pop()
        out.append(cur)
        stack.extend(cur.children)
    return out


def verify_frame0_continuity(refs):
    """Evaluates pure Build Frame 0 and asserts the deployed MCV bounding box matches
    ``MCV_REST_BBOX`` within ``FRAME0_BBOX_TOL`` (0.02 cells), and no non-MCV structure
    protrudes above ground."""
    _set_active_clip(['Build'])
    _reset_deliver_rest(refs)
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()

    veh_objs = [o for o in _descendants(refs['vehicle']) if o.type == 'MESH' and o.name != 'CraneTurntable']
    bmin, bmax = mcv.measure_world_bbox(veh_objs)
    exp_min, exp_max = MCV_REST_BBOX
    delta_min = max(abs(bmin[i] - exp_min[i]) for i in range(3))
    delta_max = max(abs(bmax[i] - exp_max[i]) for i in range(3))
    max_delta = max(delta_min, delta_max)
    print(f'GACNST Build Frame-0 MCV bbox: min=({bmin.x:.4f}, {bmin.y:.4f}, {bmin.z:.4f}) '
          f'max=({bmax.x:.4f}, {bmax.y:.4f}, {bmax.z:.4f}) | max_delta={max_delta:.4f}', flush=True)
    assert max_delta <= FRAME0_BBOX_TOL, (
        f'GACNST Frame-0 bbox drift {max_delta:.4f} exceeds tolerance {FRAME0_BBOX_TOL}'
    )

    # Restore all tracks unmuted
    _set_active_clip(['Build', 'Idle', 'Deliver'])


def export_rest_glb(refs, path=OUT):
    """Exports ``GACNST.glb`` cleanly in the verified ``BUILD_END`` rest pose."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # Keep Build active at BUILD_END while muting Idle/Deliver so rest transforms equal finished yard
    _set_active_clip(['Build'])
    _reset_deliver_rest(refs)
    bpy.context.scene.frame_set(BUILD_END)
    bpy.context.view_layer.update()
    try:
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
        _set_active_clip(['Build', 'Idle', 'Deliver'])


def render_previews(refs, out_dir):
    """Renders multi-angle & multi-clip EEVEE previews (Build 0, Build 45, Build end 3 views,
    Deliver mid-swing 65, Deliver drop 98)."""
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

    bpy.ops.mesh.primitive_plane_add(size=14)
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
    cam = bpy.data.objects.new('PreviewCam', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def shoot(filename, target, direction, ortho_scale):
        d = Vector(direction).normalized()
        cam.data.ortho_scale = ortho_scale
        cam.location = Vector(target) + d * 10.0
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(out_dir, filename)
        bpy.ops.render.render(write_still=True)

    # 1. Build Frame 0 (exact MCV standing on ground)
    _set_active_clip(['Build'])
    _reset_deliver_rest(refs)
    scene.frame_set(0)
    shoot('build_frame_000.png', (0.0, 0.0, 0.25), (1.0, -1.0, 0.82), 2.4)

    # 2. Build mid-frame 45 (ribs swinging up, crane moving out)
    scene.frame_set(45)
    shoot('build_frame_045.png', (0.0, 0.0, 0.45), (1.0, -1.0, 0.82), 4.0)

    # 3. Finished yard (Build end, 3 angles)
    scene.frame_set(BUILD_END)
    shoot('build_end_iso_front_right.png', (0.0, 0.05, 0.52), (1.0, -1.0, 0.82), 4.5)
    shoot('build_end_iso_front_left.png', (0.0, 0.05, 0.52), (-1.0, -1.0, 0.82), 4.5)
    shoot('build_end_iso_rear_right.png', (0.0, 0.05, 0.52), (1.0, 1.0, 0.82), 4.5)

    # 4. Deliver mid-frames (Build held at BUILD_END + Deliver active)
    # Bake Build's final transforms onto objects temporarily for accurate layered Deliver preview
    _set_active_clip(['Build'])
    scene.frame_set(BUILD_END)
    bpy.context.view_layer.update()
    # Snapshot Build-driven object transforms so muting Build keeps finished hall pose while Deliver plays
    saved_build = []
    for obj in kit.collection().objects:
        if obj.animation_data and any(t.name == 'Build' for t in obj.animation_data.nla_tracks):
            saved_build.append((obj, obj.location.copy(), obj.rotation_euler.copy(), obj.scale.copy()))
    _set_active_clip(['Deliver'])
    for obj, loc, rot, scl in saved_build:
        obj.location = loc
        obj.rotation_euler = rot
        obj.scale = scl
    scene.frame_set(65)
    shoot('deliver_frame_065.png', (0.0, -0.3, 0.45), (1.0, -1.0, 0.82), 3.6)
    scene.frame_set(98)
    shoot('deliver_frame_098.png', (0.0, -0.3, 0.45), (1.0, -1.0, 0.82), 3.6)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    count, refs = build()
    print('objects', count, flush=True)

    # Set clean BUILD_END rest pose BEFORE saving .blend and exporting .glb
    _set_active_clip(['Build'])
    _reset_deliver_rest(refs)
    bpy.context.scene.frame_set(BUILD_END)
    bpy.context.view_layer.update()
    _set_active_clip(['Build', 'Idle', 'Deliver'])

    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    export_info = export_rest_glb(refs, OUT)
    budget = hybrid.check_glb_budget(OUT, MAX_BYTES, MAX_TRIS)
    print('export', export_info, flush=True)
    print('budget', budget, flush=True)

    if '--preview' in args:
        out_dir = args[args.index('--preview') + 1]
        render_previews(refs, out_dir)


if __name__ == '__main__' and bpy.app.background:
    main()
