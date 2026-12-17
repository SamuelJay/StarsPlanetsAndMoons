"""Vegetation and boundary models for the Storybook Earth local world.

Trees come in a near and a far version (the far one is for a LOD group), groves are merged clumps of simple trees
for the distance, and shrubs, a hedge and a fence fill the verges. Origins are at ground level.
"""
import math

from mathutils import Vector

import build_local_models as local
import kit
import palette


def trunk(builder, height, base_radius, top_radius, sides, lean=(0.0, 0.0)):
    points = [(0, 0, -0.2), (lean[0] * 0.3, lean[1] * 0.3, height * 0.4), (lean[0], lean[1], height)]
    radii = [base_radius, (base_radius + top_radius) * 0.5, top_radius]
    builder.tube("Bark", points, radii, sides=sides)


def oak(lod):
    builder = kit.MeshBuilder("Oak_LOD1" if lod else "Oak")
    rng = kit.seeded(41)
    sub_big = 2 if lod else 3
    sub_small = 1 if lod else 2
    trunk(builder, 3.4, 0.42, 0.2, 6 if lod else 9, (0.1, 0.0))
    centre = (0.0, 0.0, 5.6)
    if not lod:
        for index in range(3):
            angle = index / 3.0 * math.tau + 0.4
            dx, dy = math.cos(angle), math.sin(angle)
            builder.tube("Bark", [(dx * 0.15, dy * 0.15, 0.5), (dx * 0.5, dy * 0.5, 0.15), (dx * 0.9, dy * 0.9, -0.1)], [0.16, 0.11, 0.06], sides=6)
        for angle in (0.5, 2.4, 4.3):
            builder.tube("Bark", [(0.05, 0.0, 3.0), (math.cos(angle) * 0.7, math.sin(angle) * 0.7, 3.7), (math.cos(angle) * 1.3, math.sin(angle) * 1.3, 4.5)], [0.13, 0.09, 0.06], sides=6)
    big = [(0.0, 0.0, 6.0, 2.1, "LeavesLight"), (1.5, 0.5, 5.2, 1.7, "Leaves"), (-1.4, 0.6, 5.3, 1.7, "Leaves"), (0.2, -1.5, 5.1, 1.6, "Leaves"), (0.2, 1.5, 5.3, 1.6, "LeavesDark")]
    if lod:
        big = big[:4]
    for index, (x, y, z, radius, material) in enumerate(big):
        builder.sphere(material, (radius, radius, radius * 0.88), (x, y, z), subdivisions=sub_big, bump=0.1, frequency=2.0, seed=index * 1.7, radial=centre)
    small = 4 if lod else 9
    for index in range(small):
        angle = index / small * math.tau + rng.random() * 0.4
        distance = 2.3 + rng.random() * 0.4
        z = 4.4 + rng.random() * 1.8
        radius = 0.8 + rng.random() * 0.3
        material = "LeavesDark" if z < 4.9 else ("LeavesLight" if z > 5.8 else "Leaves")
        builder.sphere(material, (radius, radius, radius * 0.85), (math.cos(angle) * distance, math.sin(angle) * distance, z), subdivisions=sub_small, bump=0.12, frequency=2.0, seed=index * 2.3 + 1.0, radial=True)
    return builder


def poplar(lod):
    builder = kit.MeshBuilder("Poplar_LOD1" if lod else "Poplar")
    rng = kit.seeded(52)
    trunk(builder, 2.6, 0.3, 0.16, 6 if lod else 8)
    count = 3 if lod else 6
    centre = (0.0, 0.0, 6.5)
    for index in range(count):
        t = index / (count - 1)
        z = 3.6 + t * 7.2
        width = 1.35 - abs(t - 0.4) * 0.95 if t > 0.4 else 1.0 + t * 0.9
        height = 2.3 if not lod else 3.4
        material = "LeavesDark" if index == 0 else ("LeavesLight" if index >= count - 2 else "Leaves")
        builder.sphere(material, (width, width, height), (rng.random() * 0.2 - 0.1, rng.random() * 0.2 - 0.1, z), subdivisions=2 if lod else 3, bump=0.1, frequency=2.0, seed=index * 3.1, radial=(0.0, 0.0, z))
    return builder


def fir(lod):
    builder = kit.MeshBuilder("Fir_LOD1" if lod else "Fir")
    rng = kit.seeded(63)
    trunk(builder, 2.2, 0.32, 0.16, 6 if lod else 8)
    tiers = [(2.5, 3.0, 1.0), (2.1, 4.3, 0.95), (1.7, 5.5, 0.9), (1.25, 6.6, 0.85), (0.8, 7.6, 0.8), (0.4, 8.4, 0.7)]
    if lod:
        tiers = [tiers[0], tiers[2], tiers[4]]
    for index, (radius, z, squash) in enumerate(tiers):
        material = "LeavesDark" if index % 2 == 0 else "Leaves"
        builder.sphere(material, (radius, radius, radius * squash * 0.85), (rng.random() * 0.1, rng.random() * 0.1, z), subdivisions=2 if lod else 3, bump=0.1, frequency=2.2, seed=index * 2.9, radial=(0.0, 0.0, z - 0.9))
    return builder


def grove_tree(builder, kind, x, y, scale, rng):
    if kind == "oak":
        for index in range(3):
            ox, oy = rng.random() * 1.2 - 0.6, rng.random() * 1.2 - 0.6
            radius = (1.5 + rng.random() * 0.5) * scale
            builder.sphere("Leaves" if index % 2 else "LeavesLight", (radius, radius, radius * 0.9), (x + ox * scale, y + oy * scale, (2.4 + index * 0.9 + rng.random() * 0.4) * scale), subdivisions=2, bump=0.1, frequency=2.0, seed=rng.random() * 9, radial=(x, y, 1.5 * scale))
    else:
        for index, (radius, z) in enumerate(((2.0, 1.6), (1.4, 3.2), (0.8, 4.6))):
            builder.sphere("LeavesDark" if index % 2 == 0 else "Leaves", (radius * scale, radius * scale, radius * scale * 0.9), (x, y, z * scale), subdivisions=2, bump=0.1, frequency=2.0, seed=rng.random() * 9, radial=(x, y, (z - 0.8) * scale))


def grove(name, layout, seed):
    builder = kit.MeshBuilder(name)
    rng = kit.seeded(seed)
    for kind, x, y, scale in layout(rng):
        grove_tree(builder, kind, x, y, scale, rng)
    return builder


def grove_broadleaf(rng):
    spots = [(0, 0, 1.2), (6, 3, 1.0), (-6, 2, 1.05), (2, -6, 0.95), (-3, 7, 0.9), (8, -3, 0.85), (-8, -4, 0.9), (4, 8, 0.8), (-5, -9, 0.75), (11, 5, 0.7)]
    return [("oak", x + rng.random() - 0.5, y + rng.random() - 0.5, s) for x, y, s in spots]


def grove_conifer(rng):
    spots = [(0, 0, 1.25), (5, 2, 1.1), (-5, 3, 1.0), (2, -6, 1.1), (-3, 7, 0.95), (8, -3, 0.9), (-8, -3, 1.0), (4, 8, 0.85), (-6, -8, 0.8), (11, 4, 0.75), (-11, 1, 0.8), (1, 12, 0.7)]
    return [("fir", x + rng.random() - 0.5, y + rng.random() - 0.5, s) for x, y, s in spots]


def grove_hedgerow(rng):
    return [("oak" if index % 3 else "fir", index * 4.6 - 18.0 + rng.random(), rng.random() * 2.0 - 1.0, 0.75 + rng.random() * 0.45) for index in range(9)]


def shrub_model(name, flower, seed):
    builder = kit.MeshBuilder(name)
    rng = kit.seeded(seed)
    for index in range(5):
        angle = index / 5.0 * math.tau
        radius = 0.55 * (0.75 + rng.random() * 0.3)
        builder.sphere("Leaves" if index % 2 else "LeavesLight", (radius, radius, radius * 0.85), (math.cos(angle) * 0.4, math.sin(angle) * 0.4, radius * 0.8), subdivisions=2, bump=0.15, frequency=2.0, seed=rng.random() * 9, radial=(0.0, 0.0, -0.2))
    builder.sphere("Leaves", (0.7, 0.7, 0.6), (0.0, 0.0, 0.7), subdivisions=2, bump=0.15, frequency=2.0, seed=rng.random() * 9, radial=(0.0, 0.0, -0.2))
    if flower:
        for index in range(16):
            direction = Vector((rng.random() * 2 - 1, rng.random() * 2 - 1, rng.random() * 0.9 + 0.1)).normalized()
            builder.sphere(flower, (0.06, 0.06, 0.06), (direction.x * 0.85, direction.y * 0.85, 0.7 + direction.z * 0.65), subdivisions=1)
    return builder


def hedge_model():
    builder = kit.MeshBuilder("Hedge")
    rng = kit.seeded(71)
    for index in range(3):
        cx = (index - 1) * 2.0
        builder.sphere("Hedge", (1.12, 0.52, 0.6), (cx, 0.0, 0.55), subdivisions=2, bump=0.1, frequency=2.0, seed=rng.random() * 9, radial=(cx, 0.0, 0.05))
    for index in range(10):
        builder.sphere(["BlossomWhite", "BlossomPink", "BlossomYellow"][index % 3], (0.05, 0.05, 0.05), (rng.random() * 5.2 - 2.6, -0.5 - rng.random() * 0.05, 0.4 + rng.random() * 0.5), subdivisions=1)
    return builder


def fence_model():
    builder = kit.MeshBuilder("Fence")
    for x in (-2.0, 2.0):
        builder.box("Wood", (0.16, 0.16, 1.1), (x, 0.0, 0.55), bevel=0.03, segments=1)
    for z in (0.4, 0.8):
        builder.box("Wood", (4.0, 0.07, 0.1), (0.0, 0.0, z))
    return builder


def export_group(builders, output_dir, file_name, far=False):
    objects = [builder.finish(far=far) for builder in builders]
    local.export(objects, output_dir, file_name)
    return objects


def export_tree(name, near, far, output_dir):
    tint = palette.TINTS.get(name)
    tinted = far.copy() if tint else None
    objects = [near.finish(), far.finish(far=True)]
    if tinted is not None:
        objects.append(tinted.finish(far.name + "_Alt", far=True, remap=tint))
    local.export(objects, output_dir, "Storybook%s.fbx" % name)
    return objects


def build_trees(output_dir):
    built = []
    for name, maker in (("Oak", oak), ("Poplar", poplar), ("Fir", fir)):
        built.extend(export_tree(name, maker(False), maker(True), output_dir))
    return built


def build_groves(output_dir):
    builders = [grove("GroveBroadleaf", grove_broadleaf, 81), grove("GroveConifer", grove_conifer, 82), grove("GroveHedgerow", grove_hedgerow, 83)]
    return export_group(builders, output_dir, "StorybookGroves.fbx", far=True)


def build_shrubs(output_dir):
    builders = [shrub_model("ShrubGreen", None, 91), shrub_model("ShrubPink", "BlossomPink", 92), shrub_model("ShrubYellow", "BlossomYellow", 93), shrub_model("ShrubWhite", "BlossomWhite", 94)]
    return export_group(builders, output_dir, "StorybookShrubs.fbx")


def build_boundaries(output_dir):
    return export_group([hedge_model()], output_dir, "StorybookHedge.fbx") + export_group([fence_model()], output_dir, "StorybookFence.fbx")
