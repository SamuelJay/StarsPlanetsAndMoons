"""Geometry toolkit for the Storybook Earth local-environment models.

Builds rounded, smooth-shaded meshes with world-scale UVs and area-weighted custom normals so large
flat faces stay flat while bevels stay soft. Used by build_local_models.py.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

import palette

SMOOTH_ANGLE_DEGREES = 50.0

TILE_METRES = {
    "Plaster": 2.5,
    "Stone": 1.6,
    "Brick": 1.2,
    "Roof": 2.0,
    "Wood": 1.2,
    "WoodDark": 1.2,
    "Trim": 1.5,
    "ShutterGreen": 1.2,
    "Door": 1.2,
    "Paving": 2.0,
    "Kerb": 1.5,
    "Asphalt": 4.0,
    "Grass": 4.0,
    "Leaves": 2.5,
    "LeavesLight": 2.5,
    "LeavesDark": 2.5,
    "Bark": 1.5,
    "Hedge": 2.0,
    "Soil": 1.0,
    "Rope": 1.0,
    "PlasterRose": 2.5,
    "PlasterBlue": 2.5,
    "PlasterSage": 2.5,
    "RoofSlate": 2.0,
    "DoorBlue": 1.2,
    "DoorMustard": 1.2,
    "Lane": 4.0,
    "Landscape": 10000.0,
    "TownGround": 640.0,
    "Awning": 2.0,
    "AwningGreen": 2.0,
    "AwningBlue": 2.0,
    "Flint": 1.6,
    "Water": 6.0,
    "Thatch": 2.0,
}

PLANAR_MATERIALS = {"Landscape", "TownGround"}

PREVIEW_COLOURS = {
    "Plaster": (0.93, 0.82, 0.62),
    "Stone": (0.62, 0.58, 0.52),
    "Brick": (0.62, 0.30, 0.22),
    "Roof": (0.72, 0.33, 0.22),
    "Wood": (0.50, 0.33, 0.20),
    "WoodDark": (0.25, 0.16, 0.10),
    "Trim": (0.96, 0.92, 0.82),
    "ShutterGreen": (0.18, 0.42, 0.34),
    "Door": (0.55, 0.20, 0.16),
    "Glass": (0.35, 0.55, 0.65),
    "GlowWarm": (1.0, 0.78, 0.35),
    "Metal": (0.18, 0.2, 0.22),
    "Paving": (0.72, 0.68, 0.60),
    "Kerb": (0.65, 0.63, 0.60),
    "Asphalt": (0.20, 0.21, 0.24),
    "RoadPaint": (0.92, 0.9, 0.82),
    "Grass": (0.36, 0.55, 0.22),
    "Leaves": (0.28, 0.5, 0.2),
    "LeavesLight": (0.45, 0.65, 0.25),
    "LeavesDark": (0.16, 0.36, 0.18),
    "Bark": (0.35, 0.24, 0.16),
    "Hedge": (0.18, 0.40, 0.18),
    "Soil": (0.30, 0.20, 0.13),
    "BlossomPink": (0.95, 0.55, 0.65),
    "BlossomYellow": (0.98, 0.80, 0.25),
    "BlossomWhite": (0.97, 0.95, 0.9),
    "Apple": (0.8, 0.15, 0.12),
    "CarPaint": (0.78, 0.18, 0.14),
    "CarGlass": (0.15, 0.22, 0.27),
    "Tyre": (0.07, 0.07, 0.08),
    "Chrome": (0.8, 0.82, 0.85),
    "Headlight": (1.0, 0.95, 0.75),
    "MailboxRed": (0.75, 0.15, 0.12),
    "TailLight": (0.9, 0.1, 0.08),
    "Rope": (0.7, 0.6, 0.4),
    "Cloud": (0.97, 0.97, 1.0),
    "PlasterRose": (0.90, 0.68, 0.58),
    "PlasterBlue": (0.62, 0.74, 0.82),
    "PlasterSage": (0.70, 0.78, 0.62),
    "RoofSlate": (0.34, 0.38, 0.45),
    "DoorBlue": (0.22, 0.40, 0.62),
    "DoorMustard": (0.80, 0.60, 0.20),
    "Lane": (0.45, 0.42, 0.38),
    "Landscape": (0.40, 0.58, 0.28),
    "TownGround": (0.42, 0.6, 0.28),
    "Awning": (0.8, 0.24, 0.2),
    "AwningGreen": (0.24, 0.5, 0.36),
    "AwningBlue": (0.26, 0.44, 0.7),
    "Flint": (0.5, 0.5, 0.48),
    "Water": (0.3, 0.5, 0.58),
    "Thatch": (0.74, 0.6, 0.34),
    "FarPalette": (0.8, 0.8, 0.8),
}


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)


def get_material(name):
    material = bpy.data.materials.get(name)
    if material is not None:
        return material
    material = bpy.data.materials.new(name)
    colour = PREVIEW_COLOURS.get(name, (0.8, 0.8, 0.8))
    material.diffuse_color = (*colour, 1.0)
    material.use_nodes = True
    principled = material.node_tree.nodes.get("Principled BSDF")
    if principled is not None:
        principled.inputs["Base Color"].default_value = (*colour, 1.0)
    return material


class MeshBuilder:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.material_names = []
        self.radial_layer = self.bm.faces.layers.int.new("radial")
        self.radial_centres = [None]
        self.decal_layer = self.bm.faces.layers.int.new("decal")
        self.decals = [None]
        self.stack = [Matrix.Identity(4)]

    def material_index(self, name):
        if name not in self.material_names:
            self.material_names.append(name)
        return self.material_names.index(name)

    def push(self, translation=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
        local = Matrix.Translation(Vector(translation)) @ Euler(rotation).to_matrix().to_4x4()
        local = local @ Matrix.Diagonal(Vector((*scale, 1.0)))
        self.stack.append(self.stack[-1] @ local)

    def pop(self):
        self.stack.pop()

    def place(self, before, material, centre, rotation, radial_centre=None):
        new_faces = [face for face in self.bm.faces if face not in before]
        verts = list({vert for face in new_faces for vert in face.verts})
        local = Matrix.Translation(Vector(centre)) @ Euler(rotation).to_matrix().to_4x4()
        matrix = self.stack[-1] @ local
        bmesh.ops.transform(self.bm, matrix=matrix, verts=verts)
        index = self.material_index(material)
        radial_id = 0
        if radial_centre is not None:
            self.radial_centres.append(self.stack[-1] @ Vector(radial_centre))
            radial_id = len(self.radial_centres) - 1
        for face in new_faces:
            face.material_index = index
            face[self.radial_layer] = radial_id
        return new_faces

    def bevel_new(self, verts, width, segments):
        edges = list({edge for vert in verts for edge in vert.link_edges})
        bmesh.ops.bevel(self.bm, geom=edges, offset=width, offset_type="OFFSET", segments=segments, profile=0.5, affect="EDGES")

    def box(self, material, size, centre=(0, 0, 0), rotation=(0, 0, 0), bevel=0.0, segments=3):
        before = set(self.bm.faces)
        result = bmesh.ops.create_cube(self.bm, size=1.0)
        bmesh.ops.scale(self.bm, vec=Vector(size), verts=result["verts"], space=Matrix.Identity(4))
        width = min(bevel, 0.49 * min(size))
        if width > 0.001:
            self.bevel_new(result["verts"], width, segments)
        return self.place(before, material, centre, rotation)

    def prism(self, material, profile, y_start, y_end, centre=(0, 0, 0), rotation=(0, 0, 0), bevel=0.0, segments=2):
        before = set(self.bm.faces)
        verts = [self.bm.verts.new((x, y_start, z)) for x, z in profile]
        face = self.bm.faces.new(verts)
        result = bmesh.ops.extrude_face_region(self.bm, geom=[face])
        moved = [item for item in result["geom"] if isinstance(item, bmesh.types.BMVert)]
        bmesh.ops.translate(self.bm, vec=Vector((0, y_end - y_start, 0)), verts=moved)
        created = [face for face in self.bm.faces if face not in before]
        bmesh.ops.recalc_face_normals(self.bm, faces=created)
        all_verts = list({vert for face in created for vert in face.verts})
        if bevel > 0.001:
            self.bevel_new(all_verts, bevel, segments)
        return self.place(before, material, centre, rotation)

    def cylinder(self, material, radius, depth, centre=(0, 0, 0), rotation=(0, 0, 0), segments=16, bevel=0.0, radius_top=None):
        before = set(self.bm.faces)
        top = radius if radius_top is None else radius_top
        result = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius, radius2=top, depth=depth)
        if bevel > 0.001:
            half = depth * 0.5
            ring = [vert for vert in result["verts"]]
            edges = {edge for vert in ring for edge in vert.link_edges if abs(abs(edge.verts[0].co.z) - half) < 1e-4 and abs(abs(edge.verts[1].co.z) - half) < 1e-4}
            bmesh.ops.bevel(self.bm, geom=list(edges), offset=min(bevel, radius * 0.45, depth * 0.45), offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES")
        return self.place(before, material, centre, rotation)

    def sphere(self, material, radii, centre=(0, 0, 0), rotation=(0, 0, 0), subdivisions=3, bump=0.0, frequency=1.0, seed=0.0, radial=True):
        before = set(self.bm.faces)
        result = bmesh.ops.create_icosphere(self.bm, subdivisions=subdivisions, radius=1.0)
        offset = Vector((seed * 7.31, seed * 3.17, seed * 5.53))
        for vert in result["verts"]:
            direction = vert.co.normalized()
            factor = 1.0 + bump * noise.noise(direction * frequency + offset)
            vert.co = Vector((direction.x * radii[0], direction.y * radii[1], direction.z * radii[2])) * factor
        radial_centre = None
        if radial is True:
            radial_centre = tuple(centre)
        elif radial:
            radial_centre = tuple(radial)
        return self.place(before, material, centre, rotation, radial_centre=radial_centre)

    def tube(self, material, points, radii, sides=10, bevel=0.0):
        before = set(self.bm.faces)
        points = [Vector(point) for point in points]
        angles = [math.tau * index / sides for index in range(sides)]
        rings = []
        previous_normal = None
        for index, point in enumerate(points):
            if index == 0:
                tangent = points[1] - points[0]
            elif index == len(points) - 1:
                tangent = points[-1] - points[-2]
            else:
                tangent = points[index + 1] - points[index - 1]
            tangent.normalize()
            if previous_normal is None:
                helper = Vector((0, 0, 1)) if abs(tangent.z) < 0.9 else Vector((1, 0, 0))
                normal = tangent.cross(helper).normalized()
            else:
                normal = (previous_normal - tangent * previous_normal.dot(tangent)).normalized()
            binormal = tangent.cross(normal)
            previous_normal = normal
            rings.append([self.bm.verts.new(point + (normal * math.cos(angle) + binormal * math.sin(angle)) * radii[index]) for angle in angles])
        for ring_index in range(len(rings) - 1):
            for side in range(sides):
                following = (side + 1) % sides
                self.bm.faces.new((rings[ring_index][side], rings[ring_index][following], rings[ring_index + 1][following], rings[ring_index + 1][side]))
        self.bm.faces.new(rings[0])
        self.bm.faces.new(rings[-1])
        created = [face for face in self.bm.faces if face not in before]
        bmesh.ops.recalc_face_normals(self.bm, faces=created)
        return self.place(before, material, (0, 0, 0), (0, 0, 0))

    def solid(self, material, vertices, faces, bevel=0.0, segments=1):
        before = set(self.bm.faces)
        verts = [self.bm.verts.new(vertex) for vertex in vertices]
        for face in faces:
            self.bm.faces.new([verts[index] for index in face])
        created = [face for face in self.bm.faces if face not in before]
        bmesh.ops.recalc_face_normals(self.bm, faces=created)
        if bevel > 0.001:
            self.bevel_new(verts, bevel, segments)
        return self.place(before, material, (0, 0, 0), (0, 0, 0))

    def decal(self, material, centre, radius, height=0.0, segments=12):
        before = set(self.bm.faces)
        middle = self.bm.verts.new((centre[0], centre[1], height))
        ring = [self.bm.verts.new((centre[0] + math.cos(index / segments * math.tau) * radius, centre[1] + math.sin(index / segments * math.tau) * radius, height))
                for index in range(segments)]
        for index in range(segments):
            self.bm.faces.new((middle, ring[index], ring[(index + 1) % segments]))
        created = self.place(before, material, (0, 0, 0), (0, 0, 0))
        self.decals.append((self.stack[-1] @ Vector((centre[0], centre[1], height)), radius))
        for face in created:
            face[self.decal_layer] = len(self.decals) - 1
            if face.normal.z < 0:
                face.normal_flip()
        return created

    def surface(self, material, grid, radial_centre=None):
        before = set(self.bm.faces)
        rows = [[self.bm.verts.new(point) for point in row] for row in grid]
        for r in range(len(rows) - 1):
            for c in range(len(rows[r]) - 1):
                self.bm.faces.new((rows[r][c], rows[r + 1][c], rows[r + 1][c + 1], rows[r][c + 1]))
        return self.place(before, material, (0, 0, 0), (0, 0, 0), radial_centre=radial_centre)

    def beam(self, material, start, end, thickness, depth, bevel=0.0, roll=0.0):
        start = Vector(start)
        end = Vector(end)
        direction = end - start
        euler = direction.to_track_quat("X", "Z").to_euler()
        before = set(self.bm.faces)
        result = bmesh.ops.create_cube(self.bm, size=1.0)
        bmesh.ops.scale(self.bm, vec=Vector((direction.length, depth, thickness)), verts=result["verts"], space=Matrix.Identity(4))
        width = min(bevel, 0.49 * min(depth, thickness))
        if width > 0.001:
            self.bevel_new(result["verts"], width, 2)
        return self.place(before, material, (start + end) * 0.5, euler)

    def finish(self, name=None, far=False, remap=None, keep=()):
        name = name or self.name
        if remap:
            self.material_names = [remap.get(material, material) for material in self.material_names]
        self.face_unity_forward()
        self.bm.normal_update()
        self.assign_uvs()
        if far:
            self.use_palette(keep)
        normals = self.compute_normals()
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        for material_name in self.material_names:
            mesh.materials.append(get_material(material_name))
        for polygon in mesh.polygons:
            polygon.use_smooth = True
        mesh.normals_split_custom_set(normals)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        self.bm.free()
        return obj

    def use_palette(self, keep=()):
        uv_layer = self.bm.loops.layers.uv.active
        kept = [name for name in self.material_names if name in keep]
        names = [palette.MATERIAL] + kept
        for face in self.bm.faces:
            material = self.material_names[face.material_index]
            if material in kept:
                face.material_index = names.index(material)
                continue
            swatch = palette.uv(material)
            for loop in face.loops:
                loop[uv_layer].uv = swatch
            face.material_index = 0
        self.material_names = names

    def copy(self):
        twin = MeshBuilder(self.name)
        twin.bm.free()
        twin.bm = self.bm.copy()
        twin.radial_layer = twin.bm.faces.layers.int.get("radial")
        twin.decal_layer = twin.bm.faces.layers.int.get("decal")
        twin.decals = list(self.decals)
        twin.material_names = list(self.material_names)
        twin.radial_centres = list(self.radial_centres)
        return twin

    def face_unity_forward(self):
        turn = Matrix.Rotation(math.pi, 4, "Z")
        bmesh.ops.transform(self.bm, matrix=turn, verts=list(self.bm.verts))
        self.radial_centres = [None if centre is None else turn @ centre for centre in self.radial_centres]
        self.decals = [None if decal is None else (turn @ decal[0], decal[1]) for decal in self.decals]

    def assign_uvs(self):
        uv_layer = self.bm.loops.layers.uv.new("UVMap")
        up = Vector((0, 0, 1))
        for face in self.bm.faces:
            material = self.material_names[face.material_index]
            tile = TILE_METRES.get(material, 2.0)
            normal = face.normal
            if abs(normal.z) > 0.92:
                tangent = Vector((1, 0, 0))
                bitangent = Vector((0, 1, 0)) * (1 if normal.z > 0 else -1)
            else:
                tangent = up.cross(normal).normalized()
                bitangent = normal.cross(tangent).normalized()
                if bitangent.z < 0:
                    bitangent = -bitangent
            decal = self.decals[face[self.decal_layer]]
            for loop in face.loops:
                point = loop.vert.co
                if decal is not None:
                    centre, radius = decal
                    loop[uv_layer].uv = (0.5 + (point.x - centre.x) / (2 * radius), 0.5 + (point.y - centre.y) / (2 * radius))
                    continue
                if material in PLANAR_MATERIALS:
                    loop[uv_layer].uv = (0.5 - point.x / tile, 0.5 - point.y / tile)
                    continue
                loop[uv_layer].uv = (point.dot(tangent) / tile, point.dot(bitangent) / tile)

    def compute_normals(self):
        limit = math.cos(math.radians(SMOOTH_ANGLE_DEGREES))
        normals = []
        for face in self.bm.faces:
            radial_id = face[self.radial_layer]
            for loop in face.loops:
                vert = loop.vert
                if radial_id:
                    direction = vert.co - self.radial_centres[radial_id]
                    normals.append(direction.normalized() if direction.length > 1e-6 else face.normal.copy())
                    continue
                accumulated = Vector()
                for other in vert.link_faces:
                    if other[self.radial_layer] == 0 and other.normal.dot(face.normal) > limit:
                        accumulated += other.normal * other.calc_area()
                normals.append(accumulated.normalized() if accumulated.length > 1e-9 else face.normal.copy())
        return normals


def export_fbx(objects, path):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        object_types={"MESH"},
        use_mesh_modifiers=True,
        mesh_smooth_type="OFF",
        add_leaf_bones=False,
        path_mode="AUTO",
    )


def seeded(seed):
    return random.Random(seed)
