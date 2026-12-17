"""
Shared hybrid Blender pipeline helpers for Tiberian Fallout benchmark models.

Imports Higgsfield-generated GLB sub-assemblies and PBR texture sets from
``blender/sources/<ID>/``, normalizes orientation, scale, polycount, and
texture dimensions (max 1024 px), creates glTF-ready ``Remap*`` and PBR
materials, and verifies exported GLB size and triangle budgets.

Coordinate conventions (matching ``GAPILE.py`` and Three.js game code):
    1.0 Blender unit = 1 map cell; Blender Z up; front along -Y (glTF +Z);
    origin on ground (Z = 0) at footprint center.
"""
import json
import math
import os
import struct
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import GAPILE as kit  # noqa: E402 – shared srgb/material helpers

SOURCES_DIR = os.path.join(HERE, 'sources')


def _tri_count(mesh: bpy.types.Mesh) -> int:
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def _select_only(objects, active=None) -> None:
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    if active is not None:
        bpy.context.view_layer.objects.active = active


def _link_exclusively(obj: bpy.types.Object, collection) -> None:
    target = collection or bpy.context.scene.collection
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    target.objects.link(obj)


def import_source(glb_path: str, name: str, collection) -> bpy.types.Object:
    """Imports a GLB, joins all mesh objects with world transforms applied,
    removes stray empties/lights/cameras/collections, and links to ``collection``.
    """
    if not os.path.isfile(glb_path):
        raise FileNotFoundError(f'Source GLB not found: {glb_path}')

    existing_objs = set(bpy.data.objects)
    existing_cols = set(bpy.data.collections)
    existing_actions = set(bpy.data.actions)

    bpy.ops.import_scene.gltf(filepath=glb_path)
    bpy.context.view_layer.update()

    imported_objs = [o for o in bpy.data.objects if o not in existing_objs]
    imported_cols = [c for c in bpy.data.collections if c not in existing_cols]

    meshes = [o for o in imported_objs if o.type == 'MESH' and len(o.data.polygons) > 0]
    stray = [o for o in imported_objs if o not in meshes]

    if not meshes:
        for obj in stray:
            bpy.data.objects.remove(obj, do_unlink=True)
        for col in imported_cols:
            bpy.data.collections.remove(col)
        raise ValueError(f'No non-empty mesh objects found in {glb_path}')

    for obj in meshes:
        world = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = world
        obj.animation_data_clear()
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        _link_exclusively(obj, collection)

    _select_only(meshes, active=meshes[0])
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()

    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    _link_exclusively(joined, collection)

    for obj in stray:
        obj.animation_data_clear()
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in imported_cols:
        bpy.data.collections.remove(col)
    for action in list(bpy.data.actions):
        if action not in existing_actions and action.users == 0:
            bpy.data.actions.remove(action)

    return joined


def normalize_mesh(
    obj: bpy.types.Object,
    target_size: tuple[float | None, float | None, float | None],
    align_ground: bool = True,
    yaw_deg: float = 0.0,
    center_xy: bool = True,
) -> bpy.types.Object:
    """Rotates by ``yaw_deg`` around Z, scales uniformly to fit non-None axes of
    ``target_size``, optionally centers X/Y and places lowest vertex at ``Z = 0``,
    and applies all transforms to mesh data.
    """
    if obj.type != 'MESH' or not obj.data.vertices:
        raise ValueError(f'normalize_mesh expects a non-empty mesh object, got {obj.name}')

    # Apply any existing object transform plus optional Z yaw before measuring bounds.
    pre_matrix = Matrix.Rotation(math.radians(yaw_deg), 4, 'Z') @ obj.matrix_world
    obj.data.transform(pre_matrix)
    obj.matrix_world = Matrix.Identity(4)

    verts = obj.data.vertices
    xs = [v.co.x for v in verts]
    ys = [v.co.y for v in verts]
    zs = [v.co.z for v in verts]
    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))

    ratios = [
        target / current
        for target, current in zip(target_size, dims)
        if target is not None and current > 1e-6
    ]
    scale = min(ratios) if ratios else 1.0
    if not math.isclose(scale, 1.0, rel_tol=1e-6):
        obj.data.transform(Matrix.Scale(scale, 4))

    xs = [v.co.x for v in verts]
    ys = [v.co.y for v in verts]
    zs = [v.co.z for v in verts]
    shift_x = -(min(xs) + max(xs)) * 0.5 if center_xy else 0.0
    shift_y = -(min(ys) + max(ys)) * 0.5 if center_xy else 0.0
    shift_z = -min(zs) if align_ground else 0.0
    if shift_x or shift_y or shift_z:
        obj.data.transform(Matrix.Translation((shift_x, shift_y, shift_z)))

    obj.data.update()
    return obj


def decimate_to_budget(
    obj: bpy.types.Object,
    max_tris: int,
    recalc_normals: bool = False,
) -> int:
    """Applies a collapse DECIMATE modifier when triangulated face count exceeds
    ``max_tris``, preserving UVs and original outward face winding by default.
    Pass ``recalc_normals=True`` only for closed, manifold meshes where
    ``bmesh.ops.recalc_face_normals`` cannot flip open-shell Rodin panels.
    """
    if obj.type != 'MESH':
        raise ValueError(f'decimate_to_budget expects a mesh object, got {obj.name}')

    current = _tri_count(obj.data)
    if current > max_tris:
        # Ensure object is linked to the active view layer before running operators.
        for _pass in range(3):
            current = _tri_count(obj.data)
            if current <= max_tris:
                break
            ratio = max(0.01, min(1.0, (max_tris / current) * (0.98 if _pass > 0 else 1.0)))
            mod = obj.modifiers.new('DecimateBudget', 'DECIMATE')
            mod.decimate_type = 'COLLAPSE'
            mod.use_collapse_triangulate = False
            mod.ratio = ratio
            _select_only([obj], active=obj)
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.data.validate(verbose=False)

    if recalc_normals:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()

    _select_only([obj], active=obj)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
    obj.data.validate(verbose=False)
    obj.data.update()
    return _tri_count(obj.data)


def prepare_pbr_material(
    obj: bpy.types.Object,
    name: str,
    nod_colour: str | None = None,
) -> bpy.types.Material | None:
    """Renames the primary imported PBR material, enforces opaque ``DITHERED``
    rendering and backface culling, strips stray Alpha links, and optionally sets
    ``mat['nodColour']`` so Nod house tinting preserves baked dark PBR textures.
    """
    if not obj.data.materials or obj.data.materials[0] is None:
        return None
    mat = obj.data.materials[0]
    mat.name = name
    mat.use_backface_culling = True
    mat.surface_render_method = 'DITHERED'
    if nod_colour is not None:
        mat['nodColour'] = nod_colour
    if mat.use_nodes and mat.node_tree:
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            alpha = bsdf.inputs.get('Alpha')
            if alpha:
                for link in list(alpha.links):
                    mat.node_tree.links.remove(link)
                alpha.default_value = 1.0
    return mat


def fit_bounds(
    obj: bpy.types.Object,
    target_x: tuple[float, float],
    target_y: tuple[float, float],
    target_z: tuple[float, float],
    mirror_x: bool = False,
    mirror_y: bool = False,
    yaw_deg: float = 0.0,
) -> bpy.types.Object:
    """Applies optional Z yaw and X/Y mirroring (reversing face winding on odd mirrors)
    and maps mesh vertex bounds onto target ``(min, max)`` ranges per axis.
    """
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


def clone_mesh_obj(
    src_obj: bpy.types.Object,
    name: str,
    mirror_x: bool = False,
    mirror_y: bool = False,
    translate: tuple[float, float, float] = (0.0, 0.0, 0.0),
    collection=None,
) -> bpy.types.Object:
    """Clones ``src_obj`` sharing its PBR materials, with optional mirroring (reversing
    face winding on odd mirrors) and translation, linked to ``collection`` (defaulting to
    ``kit.collection()``).
    """
    col = collection or kit.collection()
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


def normalize_textures(obj: bpy.types.Object, max_size: int = 1024) -> None:
    """Scales any image datablock used by ``obj``'s materials down to ``max_size``
    on its longest side (preserving aspect ratio and colorspace) and packs it.
    """
    seen = set()
    for mat in obj.data.materials:
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type != 'TEX_IMAGE' or node.image is None:
                continue
            img = node.image
            if img in seen:
                continue
            seen.add(img)

            colorspace = img.colorspace_settings.name
            w, h = img.size
            if w > max_size or h > max_size:
                scale = max_size / max(w, h)
                new_w = max(1, int(round(w * scale)))
                new_h = max(1, int(round(h * scale)))
                img.scale(new_w, new_h)
                if not img.file_format:
                    img.file_format = 'PNG'
                img.pack()
            elif not img.packed_file:
                if not img.file_format:
                    img.file_format = 'PNG'
                img.pack()
            if img.colorspace_settings.name != colorspace:
                img.colorspace_settings.name = colorspace


def make_remap_material(
    name: str,
    hex_colour: str,
    roughness: float = 0.45,
    metallic: float = 0.25,
    emission=None,
    strength: float = 0.0,
    nod_accent: bool = False,
) -> bpy.types.Material:
    """Creates a PBR material prefixed with ``Remap`` and ``mat['remap'] = True``
    for dynamic house colour tinting in Three.js.
    """
    mat_name = name if name.startswith('Remap') else f'Remap{name}'
    em_rgb = kit.srgb(emission) if isinstance(emission, str) else emission
    mat = kit.material(
        mat_name,
        kit.srgb(hex_colour),
        roughness=roughness,
        metallic=metallic,
        emission=em_rgb,
        strength=strength,
    )
    mat['remap'] = True
    if nod_accent:
        mat['nodAccent'] = True
    return mat


def _load_image_node(
    nodes,
    links,
    vector_socket,
    path: str,
    colorspace: str,
):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    if not img.packed_file:
        img.pack()
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = img
    links.new(vector_socket, tex.inputs['Vector'])
    return tex


def apply_pbr_texture_set(
    name: str,
    base_color_path: str,
    normal_path: str | None = None,
    roughness_path: str | None = None,
    metallic_path: str | None = None,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    roughness_default: float = 0.7,
    metallic_default: float = 0.2,
    remap_extras: dict | None = None,
) -> bpy.types.Material:
    """Builds a glTF-export-ready Principled BSDF material from PBR image files
    with UV mapping and optional ``remap*`` custom properties.
    """
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = roughness_default
    bsdf.inputs['Metallic'].default_value = metallic_default
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    coords = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = tuple(scale)
    links.new(coords.outputs['UV'], mapping.inputs['Vector'])

    if base_color_path:
        base_tex = _load_image_node(nodes, links, mapping.outputs['Vector'], base_color_path, 'sRGB')
        links.new(base_tex.outputs['Color'], bsdf.inputs['Base Color'])

    if normal_path:
        norm_tex = _load_image_node(nodes, links, mapping.outputs['Vector'], normal_path, 'Non-Color')
        norm_map = nodes.new('ShaderNodeNormalMap')
        links.new(norm_tex.outputs['Color'], norm_map.inputs['Color'])
        links.new(norm_map.outputs['Normal'], bsdf.inputs['Normal'])

    if roughness_path:
        rough_tex = _load_image_node(nodes, links, mapping.outputs['Vector'], roughness_path, 'Non-Color')
        links.new(rough_tex.outputs['Color'], bsdf.inputs['Roughness'])

    if metallic_path:
        metal_tex = _load_image_node(nodes, links, mapping.outputs['Vector'], metallic_path, 'Non-Color')
        links.new(metal_tex.outputs['Color'], bsdf.inputs['Metallic'])

    if remap_extras:
        for key, value in remap_extras.items():
            mat[key] = value
    elif name.startswith('Remap'):
        mat['remap'] = True

    return mat


def check_glb_budget(glb_path: str, max_bytes: int, max_tris: int) -> dict:
    """Verifies exported GLB byte size and total mesh triangle count by parsing
    the glTF JSON chunk directly. Raises ``AssertionError`` if over budget.
    """
    if not os.path.isfile(glb_path):
        raise AssertionError(f'Exported GLB not found: {glb_path}')

    byte_size = os.path.getsize(glb_path)
    with open(glb_path, 'rb') as fh:
        header = fh.read(20)
        if len(header) < 20 or header[:4] != b'glTF':
            raise AssertionError(f'Invalid GLB header in {glb_path}')
        _version, _total_len, chunk_len, chunk_type = struct.unpack('<IIII', header[4:20])
        if chunk_type != 0x4E4F534A:  # 'JSON'
            raise AssertionError(f'Expected JSON first chunk in {glb_path}')
        gltf = json.loads(fh.read(chunk_len).decode('utf-8'))

    accessors = gltf.get('accessors', [])
    tris = 0
    for mesh in gltf.get('meshes', []):
        for prim in mesh.get('primitives', []):
            mode = prim.get('mode', 4)
            if 'indices' in prim:
                count = accessors[prim['indices']]['count']
            elif 'POSITION' in prim.get('attributes', {}):
                count = accessors[prim['attributes']['POSITION']]['count']
            else:
                count = 0
            if mode == 4:
                tris += count // 3
            elif mode in (5, 6):
                tris += max(0, count - 2)

    if byte_size > max_bytes:
        raise AssertionError(f'{glb_path} size {byte_size} bytes exceeds max_bytes {max_bytes}')
    if tris > max_tris:
        raise AssertionError(f'{glb_path} triangles {tris} exceeds max_tris {max_tris}')

    return {'path': glb_path, 'bytes': byte_size, 'tris': tris, 'max_bytes': max_bytes, 'max_tris': max_tris}
