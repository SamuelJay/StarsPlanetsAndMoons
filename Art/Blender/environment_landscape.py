"""Terrain, roads and bridge for the Storybook Earth local world.

Everything follows world_layout, so the mesh, the roads, the bridge and the macro texture agree. Builder
coordinates are Unity world coordinates with Unity z written as Blender y and height as Blender z.
"""
import math

import numpy
from mathutils import Vector

import build_local_models as local
import kit
import world_layout as world

TERRAIN_RADIUS = 5000.0
TERRAIN_RINGS = 80
TERRAIN_SEGMENTS = 176
TERRAIN_POWER = 1.6
TERRAIN_INNER = 3.0

VILLAGE_HALF_LENGTH = 125.0
CROSS_VILLAGE_END = 125.0
ROAD_WIDTH = 6.5
LANE_WIDTH = 5.6
LANE_EXTENT_MAIN = 2300.0
LANE_EXTENT_CROSS = 1350.0

ASPHALT_TOP = 0.03
KERB_TOP = 0.17
PAVING_TOP = 0.10
PAINT_TOP = 0.05
KERB_WIDTH = 0.22
PAVING_WIDTH = 1.28

BRIDGE_HALF_LENGTH = 20.0
BRIDGE_HUMP = 1.1
BRIDGE_HALF_WIDTH = 2.9


def bridge_site():
    z_values = numpy.arange(300.0, 1200.0, 0.5)
    distances = world.river_distance(world.lane_x(z_values), z_values)
    z = float(z_values[int(numpy.argmin(distances))])
    x = float(world.lane_x(z))
    ahead = float(world.lane_x(z + 1.0)) - x
    return x, z, math.atan2(ahead, 1.0)


def hump(distance_along):
    t = numpy.clip(numpy.abs(distance_along) / BRIDGE_HALF_LENGTH, 0.0, 1.0)
    return BRIDGE_HUMP * (1.0 - t * t) ** 2


def lane_lift(x, z):
    return 0.08 + 0.32 * float(world.smoothstep(300.0, 1000.0, math.hypot(x, z)))


def surface_base(x, z, bridge):
    base = max(float(world.height(x, z)), 0.0)
    bridge_x, bridge_z, heading = bridge
    along = (z - bridge_z) / math.cos(heading) if math.cos(heading) else 0.0
    weight = 1.0 - float(world.smoothstep(14.0, 60.0, abs(along)))
    base = base * (1.0 - weight)
    return base + float(hump(along)) * weight


def sample_values(start, stop, step, dense_centre=None, dense_half=20.0, dense_step=2.0):
    values = list(numpy.arange(start, stop, step))
    if dense_centre is not None:
        values = [value for value in values if abs(value - dense_centre) > dense_half]
        values += list(numpy.arange(dense_centre - dense_half, dense_centre + dense_half + 0.01, dense_step))
    values.append(stop)
    return sorted(set(round(float(value), 3) for value in values))


def path_points(kind, values):
    if kind == "main":
        return [(float(value), float(world.road_z(value))) for value in values]
    return [(float(world.lane_x(value)), float(value)) for value in values]


def left_normals(points):
    normals = []
    for index in range(len(points)):
        before = points[max(index - 1, 0)]
        after = points[min(index + 1, len(points) - 1)]
        tangent = Vector((after[0] - before[0], after[1] - before[1]))
        tangent.normalize()
        normals.append(Vector((-tangent.y, tangent.x)))
    return normals


def strip(builder, material, points, width_a, width_b, top_a, top_b, bridge, flip=None):
    normals = left_normals(points)
    grid = []
    for index, (x, z) in enumerate(points):
        normal = normals[index]
        base = surface_base(x, z, bridge)
        grid.append([(x + normal.x * width_a, z + normal.y * width_a, base + top_a), (x + normal.x * width_b, z + normal.y * width_b, base + top_b)])
    faces = builder.surface(material, grid)
    for face in faces:
        if (flip is None and face.normal.z < 0) or flip:
            face.normal_flip()
    return faces


def road_surface(builder, kind, start, stop, material, bridge, step, taper_from=None, dense_centre=None):
    values = sample_values(start, stop, step, dense_centre=dense_centre)
    points = path_points(kind, values)
    half = ROAD_WIDTH / 2.0 if material == "Asphalt" else LANE_WIDTH / 2.0
    normals = left_normals(points)
    grid = []
    for index, (x, z) in enumerate(points):
        scale = 1.0
        if taper_from is not None:
            t = float(world.smoothstep(taper_from, taper_from + 15.0, abs(values[index]) if kind == "main" else values[index]))
            scale = (1.0 - t) + t * LANE_WIDTH / ROAD_WIDTH
        normal = normals[index]
        base = surface_base(x, z, bridge) + (0.0 if material == "Asphalt" else lane_lift(x, z))
        grid.append([(x - normal.x * half * scale, z - normal.y * half * scale, base + ASPHALT_TOP), (x + normal.x * half * scale, z + normal.y * half * scale, base + ASPHALT_TOP)])
    for face in builder.surface(material, grid):
        if face.normal.z < 0:
            face.normal_flip()


def village_edges(builder, kind, start, stop, bridge, north_gap=None):
    half = ROAD_WIDTH / 2.0
    for side in (1, -1):
        spans = [(start, stop)]
        if north_gap is not None and side > 0:
            spans = [(start, north_gap[0]), (north_gap[1], stop)]
        for a, b in spans:
            points = path_points(kind, sample_values(a, b, 13.0))
            inner, kerb_out, paving_out = side * half, side * (half + KERB_WIDTH), side * (half + KERB_WIDTH + PAVING_WIDTH)
            strip(builder, "Kerb", points, min(inner, kerb_out), max(inner, kerb_out), KERB_TOP, KERB_TOP, bridge)
            strip(builder, "Kerb", points, inner, inner, ASPHALT_TOP, KERB_TOP, bridge, flip=side < 0)
            strip(builder, "Paving", points, min(kerb_out, paving_out), max(kerb_out, paving_out), PAVING_TOP, PAVING_TOP, bridge)


def road_paint(builder, bridge):
    for x in numpy.arange(-112.0, 113.0, 8.0):
        builder.box("RoadPaint", (3.5, 0.18, 0.02), (float(x), world.ROAD_CENTRE, PAINT_TOP), bevel=0.0)
    for x in (-14.0, 10.0, 48.0):
        builder.box("Metal", (0.7, 0.38, 0.03), (x, world.ROAD_NORTH_EDGE - 0.3, 0.06), bevel=0.01)
    builder.cylinder("Kerb", 0.5, 0.03, (-5.0, world.ROAD_CENTRE + 0.9, 0.05), segments=24, bevel=0.01)
    builder.cylinder("Metal", 0.4, 0.035, (-5.0, world.ROAD_CENTRE + 0.9, 0.06), segments=24)


def build_roads(output_dir):
    bridge = bridge_site()
    builder = kit.MeshBuilder("VillageRoads")
    road_surface(builder, "main", -VILLAGE_HALF_LENGTH, VILLAGE_HALF_LENGTH, "Asphalt", bridge, 13.0, taper_from=110.0)
    road_surface(builder, "main", VILLAGE_HALF_LENGTH, LANE_EXTENT_MAIN, "Lane", bridge, 12.0)
    road_surface(builder, "main", -LANE_EXTENT_MAIN, -VILLAGE_HALF_LENGTH, "Lane", bridge, 12.0)
    road_surface(builder, "cross", world.ROAD_NORTH_EDGE, CROSS_VILLAGE_END, "Asphalt", bridge, 13.0, taper_from=110.0)
    road_surface(builder, "cross", CROSS_VILLAGE_END, LANE_EXTENT_CROSS, "Lane", bridge, 14.0, dense_centre=bridge[1])
    reach = world.CROSS_ROAD_X
    gap = (reach - ROAD_WIDTH / 2 - KERB_WIDTH - PAVING_WIDTH, reach + ROAD_WIDTH / 2 + KERB_WIDTH + PAVING_WIDTH)
    village_edges(builder, "main", -VILLAGE_HALF_LENGTH + 15.0, VILLAGE_HALF_LENGTH - 15.0, bridge, north_gap=gap)
    village_edges(builder, "cross", world.ROAD_NORTH_EDGE, 110.0, bridge)
    road_paint(builder, bridge)
    objects = [builder.finish()]
    local.export(objects, output_dir, "StorybookRoads.fbx")
    return objects


def build_terrain(output_dir):
    builder = kit.MeshBuilder("Landscape")
    radii = TERRAIN_INNER + (TERRAIN_RADIUS - TERRAIN_INNER) * numpy.linspace(0.0, 1.0, TERRAIN_RINGS) ** TERRAIN_POWER
    angles = numpy.arange(TERRAIN_SEGMENTS) / TERRAIN_SEGMENTS * math.tau
    before = set(builder.bm.faces)
    rows = []
    for radius in radii:
        xs = radius * numpy.cos(angles)
        zs = radius * numpy.sin(angles)
        heights = world.height(xs, zs)
        rows.append([builder.bm.verts.new((float(x), float(z), float(h))) for x, z, h in zip(xs, zs, heights)])
    for ring in range(len(rows) - 1):
        for segment in range(TERRAIN_SEGMENTS):
            following = (segment + 1) % TERRAIN_SEGMENTS
            builder.bm.faces.new((rows[ring][segment], rows[ring + 1][segment], rows[ring + 1][following], rows[ring][following]))
    builder.place(before, "Landscape", (0, 0, 0), (0, 0, 0))
    objects = [builder.finish()]
    local.export(objects, output_dir, "StorybookLandscape.fbx")
    return objects


def bridge_profile():
    outline = []
    ys = numpy.linspace(-BRIDGE_HALF_LENGTH, BRIDGE_HALF_LENGTH, 31)
    top = [(float(y), 0.12 + float(hump(y))) for y in ys]
    span = 11.0
    arch = []
    for y in numpy.linspace(-span, span, 13):
        arch.append((float(y), 0.1 + 0.7 * (1.0 - (float(y) / span) ** 2)))
    outline.append((-BRIDGE_HALF_LENGTH, -1.4))
    outline.append((-span, -1.4))
    outline.append((-span, arch[0][1]))
    outline.extend(arch[1:-1])
    outline.append((span, arch[-1][1]))
    outline.append((span, -1.4))
    outline.append((BRIDGE_HALF_LENGTH, -1.4))
    outline.extend(reversed(top))
    return outline, top


def build_bridge(output_dir):
    builder = kit.MeshBuilder("Bridge")
    outline, top = bridge_profile()
    builder.prism("Stone", outline, -BRIDGE_HALF_WIDTH, BRIDGE_HALF_WIDTH, rotation=(0.0, 0.0, math.pi / 2))
    for side in (1, -1):
        for index in range(len(top) - 1):
            (y0, z0), (y1, z1) = top[index], top[index + 1]
            builder.beam("Stone", (side * (BRIDGE_HALF_WIDTH - 0.25), y0, z0 + 0.55), (side * (BRIDGE_HALF_WIDTH - 0.25), y1, z1 + 0.55), 1.0, 0.5)
        for y, z in (top[0], top[-1], top[len(top) // 2]):
            builder.box("Stone", (0.7, 0.7, 1.35), (side * (BRIDGE_HALF_WIDTH - 0.25), y, z + 0.4), bevel=0.06, segments=1)
    objects = [builder.finish()]
    local.export(objects, output_dir, "StorybookBridge.fbx")
    return objects
