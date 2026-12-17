"""Builds the Storybook Earth local-environment models and exports them as FBX.

Usage: blender --background --python build_local_models.py -- <output_dir> [model ...]
Models: house, tree, car, street, garden, mailbox, lamp, cloud. With no model names every model is built.
Inside a live Blender session call build_all(output_dir, names).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

HALF_WIDTH = 5.0
HALF_DEPTH = 4.0
PLINTH_HEIGHT = 0.8
WALL_TOP = 4.8
APEX = 8.1
PITCH = math.atan2(APEX - WALL_TOP, HALF_WIDTH)


def roof_point(side, along_slope, lift=0.0):
    normal = Vector((side * math.sin(PITCH), 0.0, math.cos(PITCH)))
    base = Vector((side * along_slope * math.cos(PITCH), 0.0, APEX - along_slope * math.sin(PITCH)))
    return base + normal * lift


def build_roof(builder, half_length, overhang, row_width, thickness, material="Roof", tilt=0.11):
    eave_x = HALF_WIDTH + overhang
    slope_length = eave_x / math.cos(PITCH)
    rows = int(math.ceil(slope_length / row_width))
    step = slope_length / rows
    length = 2.0 * half_length
    for side in (1, -1):
        for row in range(rows):
            centre = roof_point(side, (row + 0.5) * step, 0.12)
            rotation = (0.0, side * (PITCH - tilt), 0.0)
            builder.box(material, (step * 1.7, length, thickness), tuple(centre), rotation, bevel=0.035)
    ridge = roof_point(1, 0.0, 0.2)
    builder.box(material, (0.62, length + 0.1, 0.26), (0.0, 0.0, ridge.z + 0.02), bevel=0.1)
    for side in (1, -1):
        for end in (1, -1):
            start = roof_point(side, 0.0, 0.04)
            finish = roof_point(side, slope_length, 0.04)
            start.y = finish.y = end * (half_length + 0.05)
            builder.beam("Trim", tuple(start), tuple(finish), 0.34, 0.1, bevel=0.03)
        fascia_top = roof_point(side, slope_length, 0.04)
        builder.box("Trim", (0.1, length, 0.3), (fascia_top.x, 0.0, fascia_top.z - 0.05), (0.0, side * PITCH, 0.0), bevel=0.03)


def scatter_flowers(builder, rng, width, count, base_height):
    colours = ["BlossomPink", "BlossomYellow", "BlossomWhite", "BlossomPink"]
    for index in range(7):
        x = (index / 6.0 - 0.5) * (width + 0.1)
        builder.sphere("LeavesLight", (0.17, 0.15, 0.13), (x, -0.25, base_height + 0.1 + rng.random() * 0.06), bump=0.2, frequency=2.0, seed=rng.random() * 10, subdivisions=2)
    for index in range(count):
        x = (rng.random() - 0.5) * (width + 0.1)
        y = -0.25 + (rng.random() - 0.5) * 0.14
        z = base_height + 0.18 + rng.random() * 0.12
        radius = 0.045 + rng.random() * 0.035
        builder.sphere(colours[index % len(colours)], (radius, radius, radius), (x, y, z), subdivisions=1, bump=0.0)


def build_window(builders, x, z, wall_y, yaw, width=1.5, height=1.7, shutters=True, flowers=True, seed=1):
    main, glow = builders
    rng = kit.seeded(seed)
    for builder in builders:
        builder.push((x, wall_y, 0.0), (0.0, 0.0, yaw))
    frame = 0.13
    main.box("Glass", (width, 0.05, height), (0.0, -0.02, z), bevel=0.01)
    main.box("Trim", (width + 2 * frame, 0.14, frame), (0.0, -0.07, z + height / 2 + frame / 2), bevel=0.03)
    main.box("Trim", (width + 2 * frame, 0.14, frame), (0.0, -0.07, z - height / 2 - frame / 2), bevel=0.03)
    for side in (1, -1):
        main.box("Trim", (frame, 0.14, height), (side * (width / 2 + frame / 2), -0.07, z), bevel=0.03)
    main.box("Trim", (0.06, 0.1, height), (0.0, -0.06, z), bevel=0.02)
    main.box("Trim", (width, 0.1, 0.06), (0.0, -0.06, z + 0.1), bevel=0.02)
    main.box("Stone", (width + 0.55, 0.34, 0.11), (0.0, -0.17, z - height / 2 - frame - 0.04), bevel=0.04)
    main.box("Trim", (width + 0.5, 0.18, 0.2), (0.0, -0.09, z + height / 2 + frame + 0.1), bevel=0.04)
    glow.box("GlowWarm", (width - 0.06, 0.02, height - 0.06), (0.0, -0.058, z))
    if shutters:
        for side in (1, -1):
            main.box("ShutterGreen", (0.6, 0.08, height + 0.12), (side * (width / 2 + frame + 0.34), -0.06, z), bevel=0.035)
    if flowers:
        box_z = z - height / 2 - frame - 0.5
        main.box("Wood", (width + 0.35, 0.32, 0.3), (0.0, -0.26, box_z), bevel=0.05)
        main.box("Soil", (width + 0.25, 0.24, 0.05), (0.0, -0.26, box_z + 0.15), bevel=0.0)
        scatter_flowers(main, rng, width + 0.2, 14, box_z + 0.15)
    for builder in builders:
        builder.pop()


def arch_profile(width, height, segments=10):
    radius = width / 2.0
    spring = height - radius
    points = [(-radius, 0.0), (radius, 0.0), (radius, spring)]
    for step in range(1, segments):
        angle = math.pi * step / segments
        points.append((radius * math.cos(angle), spring + radius * math.sin(angle)))
    points.append((-radius, spring))
    return points


def build_front_door(main):
    z0 = PLINTH_HEIGHT - 0.02
    wall_y = -HALF_DEPTH
    main.prism("Stone", arch_profile(1.8, 2.78), wall_y - 0.1, wall_y, centre=(0.0, 0.0, z0 + 0.02), bevel=0.04)
    main.box("Stone", (0.3, 0.2, 0.3), (0.0, wall_y - 0.1, z0 + 2.9), bevel=0.05)
    main.prism("Door", arch_profile(1.4, 2.5), wall_y - 0.2, wall_y - 0.08, centre=(0.0, 0.0, z0 + 0.08), bevel=0.03)
    for x in (-0.42, 0.0, 0.42):
        main.box("WoodDark", (0.07, 0.05, 1.7), (x, wall_y - 0.225, z0 + 1.15), bevel=0.015)
    for z in (0.55, 1.45):
        main.box("Metal", (1.28, 0.05, 0.09), (0.0, wall_y - 0.225, z0 + z), bevel=0.015)
    main.sphere("Metal", (0.06, 0.05, 0.06), (0.48, wall_y - 0.26, z0 + 1.15), subdivisions=2, radial=True)
    main.box("Stone", (2.2, 1.1, 0.26), (0.0, wall_y - 0.7, 0.13), bevel=0.06)
    main.box("Stone", (2.7, 0.6, 0.14), (0.0, wall_y - 1.4, 0.07), bevel=0.05)


def build_porch(main, glow):
    wall_y = -HALF_DEPTH
    for side in (1, -1):
        main.cylinder("Wood", 0.1, 2.35, (side * 1.35, wall_y - 1.15, PLINTH_HEIGHT + 1.2), segments=12, bevel=0.03)
        main.cylinder("Stone", 0.17, 0.22, (side * 1.35, wall_y - 1.15, 0.12), segments=12, bevel=0.04)
    pitch = math.radians(33)
    span = 1.95
    for side in (1, -1):
        centre = Vector((side * span * 0.5 * math.cos(pitch), wall_y - 0.7, PLINTH_HEIGHT + 2.55 + 0.75 - span * 0.5 * math.sin(pitch)))
        main.box("Roof", (span * 1.02, 1.75, 0.1), tuple(centre), (0.0, side * pitch, 0.0), bevel=0.035)
    main.box("Roof", (0.4, 1.8, 0.2), (0.0, wall_y - 0.7, PLINTH_HEIGHT + 2.55 + 0.82), bevel=0.07)
    main.box("Wood", (3.0, 0.14, 0.22), (0.0, wall_y - 1.6, PLINTH_HEIGHT + 2.5), bevel=0.04)
    gable = [(-1.5, 0.0), (1.5, 0.0), (0.0, 1.0)]
    main.prism("Plaster", gable, wall_y - 1.58, wall_y - 1.5, centre=(0.0, 0.0, PLINTH_HEIGHT + 2.55), bevel=0.0)
    main.box("Wood", (3.2, 0.9, 0.16), (0.0, wall_y - 1.1, PLINTH_HEIGHT + 2.42), bevel=0.03)
    main.box("Metal", (0.03, 0.03, 0.35), (0.0, wall_y - 1.1, PLINTH_HEIGHT + 2.2))
    main.box("Metal", (0.2, 0.2, 0.3), (0.0, wall_y - 1.1, PLINTH_HEIGHT + 1.88), bevel=0.04)
    glow.box("GlowWarm", (0.15, 0.15, 0.22), (0.0, wall_y - 1.1, PLINTH_HEIGHT + 1.88))


def build_gable_details(main, glow):
    wall_y = -HALF_DEPTH
    for end in (1, -1):
        face_y = end * HALF_DEPTH + (-0.06 if end > 0 else -0.0)
        outward = 1 if end > 0 else -1
        y = end * HALF_DEPTH + outward * 0.05
        main.box("WoodDark", (2 * HALF_WIDTH + 0.1, 0.1, 0.24), (0.0, y, WALL_TOP + 0.02), bevel=0.03)
        main.box("WoodDark", (0.2, 0.1, 3.1), (0.0, y, WALL_TOP + 1.55), bevel=0.03)
        for side in (1, -1):
            start = (side * 4.5, y, WALL_TOP + 0.15)
            finish = (side * 1.7, y, WALL_TOP + 2.45)
            main.beam("WoodDark", start, finish, 0.18, 0.1, bevel=0.03)
            main.beam("WoodDark", (side * 4.6, y, WALL_TOP + 0.25), (side * 0.1, y, APEX - 0.3), 0.2, 0.1, bevel=0.03)
    for end in (1, -1):
        y = end * (HALF_DEPTH + 0.02)
        centre = (0.0, y, WALL_TOP + 1.75)
        main.cylinder("Glass", 0.44, 0.05, centre, (math.pi / 2, 0, 0), segments=24)
        glow.cylinder("GlowWarm", 0.42, 0.02, (0.0, y + end * 0.03, WALL_TOP + 1.75), (math.pi / 2, 0, 0), segments=24)
        for index in range(16):
            angle = index / 16.0 * math.tau
            point = (math.cos(angle) * 0.5, y + end * 0.04, WALL_TOP + 1.75 + math.sin(angle) * 0.5)
            main.box("Trim", (0.22, 0.12, 0.1), point, (0.0, -(angle + math.pi / 2), 0.0), bevel=0.03)
        main.box("Trim", (0.9, 0.08, 0.06), (0.0, y + end * 0.04, WALL_TOP + 1.75), bevel=0.02)
        main.box("Trim", (0.06, 0.08, 0.9), (0.0, y + end * 0.04, WALL_TOP + 1.75), bevel=0.02)
    del wall_y


def build_chimney(main):
    x, y = -2.9, 1.3
    base = 5.4
    top = 9.55
    main.box("Brick", (1.0, 1.0, top - base), (x, y, (top + base) / 2), bevel=0.05)
    main.box("Stone", (1.3, 1.3, 0.2), (x, y, top + 0.1), bevel=0.05)
    main.box("Stone", (1.15, 1.15, 0.14), (x, y, top - 0.35), bevel=0.04)
    for dx in (-0.2, 0.2):
        main.cylinder("Brick", 0.16, 0.5, (x + dx, y, top + 0.45), segments=12, bevel=0.03)


def build_climbers(main):
    rng = kit.seeded(11)
    corner_x = HALF_WIDTH - 0.1
    wall_y = -HALF_DEPTH - 0.12
    for index in range(34):
        height = 0.9 + (index / 33.0) * 3.6 + rng.random() * 0.3
        spread = (1.0 - height / 5.5) * 0.9
        x = corner_x - rng.random() * (0.35 + spread)
        material = "LeavesDark" if index % 5 == 0 else ("LeavesLight" if index % 2 else "Leaves")
        radius = 0.2 + rng.random() * 0.14
        main.sphere(material, (radius * 1.1, radius * 0.38, radius * 0.9), (x, wall_y - rng.random() * 0.06, height), bump=0.3, frequency=2.0, seed=rng.random() * 10, subdivisions=3)
        if index % 3 == 0:
            main.sphere("BlossomPink", (0.07, 0.05, 0.07), (x + rng.random() * 0.2 - 0.1, wall_y - 0.14, height + rng.random() * 0.15), subdivisions=1)


def build_house(output_dir):
    main = kit.MeshBuilder("StorybookHome")
    glow = kit.MeshBuilder("StorybookHome_NightGlow")
    main.box("Stone", (2 * HALF_WIDTH + 0.45, 2 * HALF_DEPTH + 0.45, PLINTH_HEIGHT), (0.0, 0.0, PLINTH_HEIGHT / 2), bevel=0.07)
    profile = [(-HALF_WIDTH, PLINTH_HEIGHT - 0.05), (HALF_WIDTH, PLINTH_HEIGHT - 0.05), (HALF_WIDTH, WALL_TOP), (0.0, APEX), (-HALF_WIDTH, WALL_TOP)]
    main.prism("Plaster", profile, -HALF_DEPTH, HALF_DEPTH, bevel=0.07)
    build_roof(main, HALF_DEPTH + 0.7, 0.75, 0.42, 0.1)
    build_chimney(main)
    build_front_door(main)
    build_porch(main, glow)
    build_gable_details(main, glow)
    build_window((main, glow), -3.1, 2.75, -HALF_DEPTH, 0.0, seed=1)
    build_window((main, glow), 3.1, 2.75, -HALF_DEPTH, 0.0, seed=2)
    build_window((main, glow), HALF_WIDTH, 2.75, 0.0, -math.pi / 2, seed=3, shutters=True, flowers=True)
    build_window((main, glow), -HALF_WIDTH, 2.75, 0.0, math.pi / 2, seed=4, shutters=True, flowers=False)
    build_climbers(main)
    objects = [main.finish(), glow.finish()]
    export(objects[:1], output_dir, "StorybookHome.fbx")
    export(objects[1:], output_dir, "StorybookHome_NightGlow.fbx")
    return objects


def build_tree(output_dir):
    main = kit.MeshBuilder("StorybookTree")
    rng = kit.seeded(5)
    main.tube("Bark", [(0, 0, -0.2), (0.0, 0.0, 0.4), (0.1, 0.02, 1.2), (0.03, -0.05, 2.2), (-0.1, 0.0, 3.0)], [0.66, 0.4, 0.31, 0.26, 0.21], sides=14)
    for index in range(5):
        angle = index / 5.0 * math.tau + 0.3
        dx, dy = math.cos(angle), math.sin(angle)
        main.tube("Bark", [(dx * 0.2, dy * 0.2, 0.55), (dx * 0.6, dy * 0.6, 0.2), (dx * 1.1, dy * 1.1, -0.14)], [0.2, 0.14, 0.07], sides=8)
    tips = [(1.7, 0.5, 4.1), (-1.6, 0.7, 4.2), (0.3, -1.7, 4.3), (0.2, 1.6, 4.6)]
    for tip in tips:
        middle = (tip[0] * 0.5, tip[1] * 0.5, (2.8 + tip[2]) * 0.5 - 0.1)
        main.tube("Bark", [(-0.1, 0.0, 2.7), middle, tip], [0.19, 0.14, 0.08], sides=8)
    canopy_centre = (0.0, 0.0, 5.3)
    inner = [(0.0, 0.0, 5.7, 2.0), (1.6, 0.4, 5.0, 1.6), (-1.5, 0.6, 5.1, 1.6), (0.2, -1.6, 5.0, 1.5), (0.3, 1.5, 5.3, 1.5), (0.9, 0.2, 6.7, 1.4), (-1.0, -0.3, 6.6, 1.3)]
    for index, (x, y, z, radius) in enumerate(inner):
        material = "LeavesLight" if z > 6.0 else "Leaves"
        main.sphere(material, (radius, radius, radius * 0.9), (x, y, z), bump=0.1, frequency=2.0, seed=index * 1.7, radial=canopy_centre)
    for index in range(12):
        angle = index / 12.0 * math.tau + rng.random() * 0.3
        distance = 2.5 + rng.random() * 0.4
        z = 4.3 + rng.random() * 1.9
        radius = 0.8 + rng.random() * 0.35
        material = "LeavesDark" if z < 4.9 else ("LeavesLight" if z > 5.7 else "Leaves")
        main.sphere(material, (radius, radius, radius * 0.85), (math.cos(angle) * distance, math.sin(angle) * distance, z), bump=0.12, frequency=2.0, seed=index * 2.3 + 1.0, radial=True)
    for index in range(30):
        direction = Vector((rng.random() * 2 - 1, rng.random() * 2 - 1, rng.random() * 1.4 - 0.5)).normalized()
        point = (direction.x * 2.9, direction.y * 2.9, canopy_centre[2] + direction.z * 2.3)
        main.sphere("Apple", (0.1, 0.1, 0.1), point, subdivisions=2)
    main.tube("Wood", [(-1.45, 0.7, 4.0), (-1.45, 0.7, 2.6), (-1.45, 0.7, 1.15)], [0.02, 0.02, 0.02], sides=5)
    main.tube("Wood", [(-1.05, 0.7, 4.0), (-1.05, 0.7, 2.6), (-1.05, 0.7, 1.15)], [0.02, 0.02, 0.02], sides=5)
    main.box("Wood", (0.7, 0.24, 0.07), (-1.25, 0.7, 1.1), bevel=0.025)
    objects = [main.finish()]
    export(objects, output_dir, "StorybookTree.fbx")
    return objects


def build_car(output_dir):
    car = kit.MeshBuilder("StorybookCar")
    body = [(-2.05, 0.32), (2.05, 0.32), (2.1, 0.7), (1.95, 0.98), (0.9, 1.06), (-1.1, 1.06), (-1.95, 0.98), (-2.1, 0.7)]
    car.prism("CarPaint", body, -0.89, 0.89, rotation=(0, 0, math.pi / 2), bevel=0.2, segments=3)
    cabin = [(-1.15, 1.0), (1.2, 1.0), (0.62, 1.6), (-0.95, 1.6)]
    car.prism("CarGlass", cabin, -0.78, 0.78, rotation=(0, 0, math.pi / 2), bevel=0.1, segments=2)
    car.box("CarPaint", (1.62, 1.75, 0.12), (0.0, -0.18, 1.62), bevel=0.05)
    for x in (-0.78, 0.78):
        car.beam("CarPaint", (x, 1.2, 1.0), (x * 0.96, 0.62, 1.6), 0.1, 0.1, bevel=0.03)
        car.beam("CarPaint", (x, -1.15, 1.0), (x * 0.96, -0.95, 1.6), 0.12, 0.1, bevel=0.03)
        car.box("CarPaint", (0.07, 0.1, 0.6), (x, 0.1, 1.3), bevel=0.02)
    for x in (-0.84, 0.84):
        for y in (-1.3, 1.3):
            car.cylinder("CarPaint", 0.44, 0.3, (x, y, 0.38), (0, math.pi / 2, 0), segments=20, bevel=0.05)
            car.cylinder("Tyre", 0.34, 0.26, (x * 1.04, y, 0.34), (0, math.pi / 2, 0), segments=20, bevel=0.07)
            car.cylinder("Chrome", 0.19, 0.28, (x * 1.045, y, 0.34), (0, math.pi / 2, 0), segments=16, bevel=0.03)
    for x in (-0.62, 0.62):
        car.sphere("Headlight", (0.17, 0.09, 0.17), (x, 2.04, 0.74), subdivisions=2)
        car.sphere("TailLight", (0.14, 0.07, 0.12), (x, -2.07, 0.74), subdivisions=2)
        car.box("CarPaint", (0.14, 0.2, 0.1), (x * 1.5, 0.62, 1.12), bevel=0.03)
    car.box("Chrome", (1.5, 0.14, 0.14), (0.0, 2.12, 0.46), bevel=0.06)
    car.box("Chrome", (1.5, 0.14, 0.14), (0.0, -2.14, 0.46), bevel=0.06)
    car.box("Tyre", (0.7, 0.05, 0.22), (0.0, 2.12, 0.78), bevel=0.04)
    car.box("Trim", (0.5, 0.04, 0.14), (0.0, -2.17, 0.62), bevel=0.02)
    objects = [car.finish()]
    export(objects, output_dir, "StorybookCar.fbx")
    return objects


def build_street(output_dir):
    street = kit.MeshBuilder("StorybookStreet")
    road_north, road_south = -10.25, -16.75
    road_centre = (road_north + road_south) / 2
    street.box("Asphalt", (400.0, road_north - road_south, 0.1), (0.0, road_centre, -0.02))
    cross_west, cross_east = 68.75, 75.25
    cross_start, cross_end = road_north - 0.02, 195.0
    street.box("Asphalt", (cross_east - cross_west, cross_end - cross_start, 0.1), ((cross_west + cross_east) / 2, (cross_start + cross_end) / 2, -0.02))
    for x0, x1 in ((-200.0, cross_west), (cross_east, 200.0)):
        street.box("Kerb", (x1 - x0, 0.22, 0.2), ((x0 + x1) / 2, road_north + 0.11, 0.07), bevel=0.05, segments=2)
        street.box("Paving", (x1 - x0, 1.28, 0.12), ((x0 + x1) / 2, road_north + 0.22 + 0.64, 0.04), bevel=0.02, segments=2)
    street.box("Kerb", (400.0, 0.22, 0.2), (0.0, road_south - 0.11, 0.07), bevel=0.05, segments=2)
    street.box("Paving", (400.0, 1.28, 0.12), (0.0, road_south - 0.22 - 0.64, 0.04), bevel=0.02, segments=2)
    for side in (cross_west - 0.11, cross_east + 0.11):
        street.box("Kerb", (0.22, cross_end - cross_start, 0.2), (side, (cross_start + cross_end) / 2, 0.07), bevel=0.05, segments=2)
    for index in range(-24, 25):
        street.box("RoadPaint", (3.5, 0.18, 0.02), (index * 8.0, road_centre, 0.04), bevel=0.0)
    for x in (-14.0, 10.0, 48.0):
        street.box("Metal", (0.7, 0.38, 0.03), (x, road_north - 0.3, 0.035), bevel=0.01)
    street.cylinder("Kerb", 0.5, 0.03, (-5.0, road_centre + 0.9, 0.035), segments=24, bevel=0.01)
    street.cylinder("Metal", 0.4, 0.035, (-5.0, road_centre + 0.9, 0.045), segments=24)
    objects = [street.finish()]
    export(objects, output_dir, "StorybookStreet.fbx")
    return objects


def add_hedge(builder, x_start, x_end, y, rng, height=0.9):
    length = x_end - x_start
    count = int(length / 0.55)
    for index in range(count + 1):
        x = x_start + length * index / count
        radius = 0.42 + rng.random() * 0.07
        builder.sphere("Hedge", (radius, radius * 0.95, radius * 1.05), (x, y, height * 0.5), bump=0.12, frequency=2.5, seed=rng.random() * 20, subdivisions=2, radial=(x, y, -0.4))
        if index % 2 == 0:
            builder.sphere("Hedge", (radius * 0.9, radius * 0.9, radius * 0.8), (x + 0.28, y + (rng.random() - 0.5) * 0.1, height * 0.78), bump=0.12, frequency=2.5, seed=rng.random() * 20, subdivisions=2, radial=(x, y, -0.4))
    for index in range(int(length * 2.2)):
        x = x_start + rng.random() * length
        builder.sphere(["BlossomWhite", "BlossomPink", "BlossomYellow"][index % 3], (0.05, 0.05, 0.05), (x, y - 0.5 - rng.random() * 0.05, 0.4 + rng.random() * 0.7), subdivisions=1)


def add_shrub(builder, x, y, radius, rng, flower="BlossomPink"):
    for index in range(5):
        angle = index / 5.0 * math.tau
        offset = radius * 0.55
        r = radius * (0.7 + rng.random() * 0.2)
        builder.sphere("Leaves" if index % 2 else "LeavesLight", (r, r, r * 0.85), (x + math.cos(angle) * offset, y + math.sin(angle) * offset, r * 0.8), bump=0.15, frequency=2.0, seed=rng.random() * 10, subdivisions=2, radial=(x, y, -0.2))
    builder.sphere("Leaves", (radius, radius, radius * 0.8), (x, y, radius * 0.9), bump=0.15, frequency=2.0, seed=rng.random() * 10, subdivisions=2, radial=(x, y, -0.2))
    for index in range(14):
        direction = Vector((rng.random() * 2 - 1, rng.random() * 2 - 1, rng.random() * 0.9 + 0.1)).normalized()
        builder.sphere(flower, (0.055, 0.055, 0.055), (x + direction.x * radius * 1.35, y + direction.y * radius * 1.35, radius * 0.9 + direction.z * radius * 1.0), subdivisions=1)


def add_tuft(builder, x, y, height, rng):
    for blade in range(6):
        angle = rng.random() * math.tau
        lean = 0.12 + rng.random() * 0.18
        top_height = height * (0.65 + rng.random() * 0.5)
        base = Vector((x + math.cos(angle) * 0.04, y + math.sin(angle) * 0.04, 0.0))
        direction = Vector((math.cos(angle), math.sin(angle), 0.0))
        across = Vector((-direction.y, direction.x, 0.0)) * 0.025
        levels = []
        for step in range(4):
            fraction = step / 3.0
            centre = base + direction * (lean * fraction * fraction) + Vector((0, 0, top_height * fraction))
            levels.append((centre - across * (1.0 - fraction * 0.85), centre + across * (1.0 - fraction * 0.85)))
        before = set(builder.bm.faces)
        for step in range(3):
            builder.bm.faces.new((builder.bm.verts.new(levels[step][0]), builder.bm.verts.new(levels[step][1]), builder.bm.verts.new(levels[step + 1][1]), builder.bm.verts.new(levels[step + 1][0])))
        builder.place(before, "Grass", (0, 0, 0), (0, 0, 0), radial_centre=(x, y, -3.0))


def build_garden(output_dir):
    garden = kit.MeshBuilder("StorybookGarden")
    rng = kit.seeded(21)
    add_hedge(garden, -10.7, -1.1, -8.2, rng)
    add_hedge(garden, 7.8, 12.6, -8.2, rng)
    for side in (1, -1):
        garden.box("Stone", (3.3, 0.22, 0.28), (side * 3.2, -4.75, 0.14), bevel=0.07)
        garden.box("Soil", (3.1, 0.7, 0.06), (side * 3.2, -4.45, 0.25))
        add_shrub(garden, side * 4.35, -4.5, 0.55, rng, "BlossomYellow" if side > 0 else "BlossomPink")
        for index in range(10):
            x = side * (2.0 + rng.random() * 2.3)
            y = -4.4 - rng.random() * 0.3
            colour = ["BlossomPink", "BlossomYellow", "BlossomWhite"][index % 3]
            garden.tube("LeavesLight", [(x, y, 0.25), (x + 0.03, y, 0.45), (x + 0.05, y, 0.6 + rng.random() * 0.2)], [0.012, 0.01, 0.008], sides=4)
            garden.sphere(colour, (0.07, 0.07, 0.07), (x + 0.05, y, 0.68 + rng.random() * 0.15), subdivisions=1)
    add_shrub(garden, -9.5, -7.2, 0.6, rng, "BlossomWhite")
    add_shrub(garden, 11.4, -7.2, 0.5, rng, "BlossomPink")
    for index in range(7):
        garden.box("Stone", (1.0 + rng.random() * 0.15, 0.62 + rng.random() * 0.1, 0.12), (rng.random() * 0.14 - 0.07, -6.35 - index * 0.5, 0.05), (0, 0, (rng.random() - 0.5) * 0.12), bevel=0.05)
    for index in range(170):
        x = rng.random() * 26 - 13
        y = rng.random() * 18 - 8.4
        if abs(x) < 5.8 and -4.3 < y < 4.3:
            continue
        if abs(x) < 0.9 and y < -5.0:
            continue
        if 5.0 < x < 8.6 and y < -3.2:
            continue
        add_tuft(garden, x, y, 0.28 + rng.random() * 0.3, rng)
    for index in range(70):
        x = rng.random() * 24 - 12
        y = rng.random() * 16 - 7.5
        if abs(x) < 5.8 and -4.3 < y < 4.3:
            continue
        if abs(x) < 0.9 and y < -5.0:
            continue
        if 5.0 < x < 8.6 and y < -3.2:
            continue
        height = 0.22 + rng.random() * 0.15
        garden.tube("LeavesLight", [(x, y, 0.0), (x + 0.02, y, height * 0.6), (x + 0.03, y, height)], [0.008, 0.007, 0.006], sides=4)
        garden.sphere(["BlossomWhite", "BlossomYellow", "BlossomPink"][index % 3], (0.035, 0.035, 0.03), (x + 0.03, y, height + 0.02), subdivisions=1)
    objects = [garden.finish()]
    export(objects, output_dir, "StorybookGarden.fbx")
    return objects


def build_mailbox(output_dir):
    mailbox = kit.MeshBuilder("StorybookMailbox")
    mailbox.tube("Wood", [(0, 0, -0.05), (0, 0, 0.6), (0, 0, 1.12)], [0.065, 0.055, 0.05], sides=8)
    mailbox.box("Wood", (0.3, 0.3, 0.1), (0, 0, 1.12), bevel=0.03)
    mailbox.box("MailboxRed", (0.34, 0.56, 0.26), (0, 0, 1.33), bevel=0.11, segments=4)
    mailbox.box("MailboxRed", (0.3, 0.05, 0.22), (0, -0.28, 1.33), bevel=0.04)
    mailbox.box("Trim", (0.14, 0.012, 0.08), (0, -0.31, 1.36), bevel=0.003)
    mailbox.box("Metal", (0.02, 0.2, 0.14), (0.18, 0.1, 1.4), bevel=0.008)
    mailbox.box("BlossomYellow", (0.025, 0.04, 0.2), (0.2, 0.0, 1.5), bevel=0.01)
    objects = [mailbox.finish()]
    export(objects, output_dir, "StorybookMailbox.fbx")
    return objects


def build_lamp(output_dir):
    lamp = kit.MeshBuilder("StorybookLamp")
    glow = kit.MeshBuilder("StorybookLamp_NightGlow")
    lamp.cylinder("Metal", 0.2, 0.3, (0, 0, 0.15), segments=14, bevel=0.05, radius_top=0.14)
    lamp.tube("Metal", [(0, 0, 0.25), (0, 0, 1.5), (0, 0, 4.4)], [0.1, 0.075, 0.055], sides=12)
    lamp.cylinder("Metal", 0.13, 0.12, (0, 0, 1.3), segments=12, bevel=0.03)
    lamp.tube("Metal", [(0, 0, 4.35), (0, 0.25, 4.75), (0, 0.8, 4.95), (0, 1.15, 4.85)], [0.05, 0.04, 0.035, 0.03], sides=8)
    lamp.cylinder("Metal", 0.26, 0.05, (0, 1.2, 4.55), segments=14, bevel=0.015)
    lamp.cylinder("Metal", 0.04, 0.2, (0, 1.2, 4.7), segments=10)
    lamp.cylinder("Metal", 0.32, 0.1, (0, 1.2, 4.44), segments=14, bevel=0.03, radius_top=0.2)
    lamp.cylinder("Metal", 0.05, 0.14, (0, 1.2, 4.24), segments=10, radius_top=0.2)
    for index in range(4):
        angle = index / 4.0 * math.tau + math.pi / 4
        lamp.tube("Metal", [(math.cos(angle) * 0.22, 1.2 + math.sin(angle) * 0.22, 4.4), (math.cos(angle) * 0.2, 1.2 + math.sin(angle) * 0.2, 4.25)], [0.015, 0.015], sides=5)
    glow.sphere("GlowWarm", (0.2, 0.2, 0.22), (0, 1.2, 4.3), subdivisions=2)
    objects = [lamp.finish(), glow.finish()]
    export(objects[:1], output_dir, "StorybookLamp.fbx")
    export(objects[1:], output_dir, "StorybookLamp_NightGlow.fbx")
    return objects


def build_cloud(output_dir):
    cloud = kit.MeshBuilder("StorybookCloud")
    centre = (0.0, 0.0, 0.2)
    puffs = [(-0.34, 0.02, 0.05, 0.17), (-0.17, 0.05, 0.12, 0.22), (0.02, 0.0, 0.17, 0.26), (0.2, -0.03, 0.12, 0.21), (0.36, 0.0, 0.05, 0.15),
             (-0.05, 0.16, 0.06, 0.17), (0.14, 0.14, 0.07, 0.16), (-0.18, -0.14, 0.05, 0.15), (0.08, -0.15, 0.06, 0.16)]
    for index, (x, y, z, radius) in enumerate(puffs):
        cloud.sphere("Cloud", (radius, radius * 0.95, radius * 0.8), (x, y, z), bump=0.05, frequency=2.0, seed=index * 1.3, subdivisions=2, radial=centre)
    objects = [cloud.finish()]
    export(objects, output_dir, "StorybookCloud.fbx")
    return objects


def export(objects, output_dir, file_name):
    os.makedirs(output_dir, exist_ok=True)
    kit.export_fbx(objects, os.path.join(output_dir, file_name))


BUILDERS = {
    "house": build_house,
    "tree": build_tree,
    "car": build_car,
    "street": build_street,
    "garden": build_garden,
    "mailbox": build_mailbox,
    "lamp": build_lamp,
    "cloud": build_cloud,
}


def build_all(output_dir, names=None):
    kit.clear_scene()
    selected = names or list(BUILDERS.keys())
    built = []
    for name in selected:
        built.extend(BUILDERS[name](output_dir))
    return built


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if arguments:
        build_all(arguments[0], arguments[1:] or None)
