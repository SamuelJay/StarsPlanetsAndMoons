"""Terrain and bridge for the Storybook Earth local world (the roads are built by environment_town).

Everything follows world_layout, so the mesh, the roads, the bridge and the macro texture agree. Builder
coordinates are Unity world coordinates with Unity z written as Blender y and height as Blender z. Terrain faces
inside town_layout.GROUND_RADIUS use the high-resolution TownGround material; the rest use the Landscape macro.
"""
import math

import numpy

import build_local_models as local
import kit
import town_layout as town
import world_layout as world

TERRAIN_RADIUS = 5000.0
TERRAIN_RINGS = 80
TERRAIN_SEGMENTS = 176
TERRAIN_POWER = 1.6
TERRAIN_INNER = 3.0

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
    created = builder.place(before, "Landscape", (0, 0, 0), (0, 0, 0))
    town_index = builder.material_index("TownGround")
    for face in created:
        if max(math.hypot(vert.co.x, vert.co.y) for vert in face.verts) <= town.GROUND_RADIUS + 1.0:
            face.material_index = town_index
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
