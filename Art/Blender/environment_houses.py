"""Neighbour house variants for the Storybook Earth local world.

Each variant is built at full detail, as a cheap distance version, and with a separate night-glow mesh. The
model origin is the middle of the street frontage; the front faces -Y and the house sits behind it (+Y).
"""
import math

from mathutils import Vector

import build_local_models as local
import kit
import palette


class Parts:
    def __init__(self, name, lod):
        self.lod = lod
        self.main = kit.MeshBuilder(name)
        self.glow = None if lod else kit.MeshBuilder(name + "_NightGlow")
        self.rng = kit.seeded(sum(ord(character) * (index + 1) for index, character in enumerate(name.replace('_LOD1', ''))))

    @property
    def detailed(self):
        return not self.lod

    def push(self, translation=(0, 0, 0), rotation=(0, 0, 0)):
        self.main.push(translation, rotation)
        if self.glow is not None:
            self.glow.push(translation, rotation)

    def pop(self):
        self.main.pop()
        if self.glow is not None:
            self.glow.pop()


def gable_walls(parts, material, half_width, y_start, y_end, base_z, eave_z, apex_z, across_x=False):
    if across_x:
        parts.push((0, 0, 0), (0, 0, math.pi / 2))
    profile = [(-half_width, base_z), (half_width, base_z), (half_width, eave_z), (0.0, apex_z), (-half_width, eave_z)]
    parts.main.prism(material, profile, y_start, y_end, bevel=0.05 if parts.detailed else 0.0)
    if across_x:
        parts.pop()


def gable_roof(parts, material, half_width, y_start, y_end, eave_z, apex_z, overhang, across_x=False, thickness=0.14):
    pitch = math.atan2(apex_z - eave_z, half_width)
    reach = half_width + overhang
    slope = reach / math.cos(pitch)
    length = y_end - y_start + 2 * overhang
    centre_y = (y_start + y_end) / 2
    if across_x:
        parts.push((0, 0, 0), (0, 0, math.pi / 2))
    top = apex_z + 0.08
    for side in (1, -1):
        cx = side * reach / 2
        surface = top - abs(cx) * math.tan(pitch)
        normal = Vector((side * math.sin(pitch), 0.0, math.cos(pitch)))
        centre = Vector((cx, centre_y, surface)) - normal * (thickness / 2)
        parts.main.box(material, (slope + 0.1, length, thickness), tuple(centre), (0.0, side * pitch, 0.0), bevel=0.04 if parts.detailed else 0.0, segments=1)
    parts.main.box(material, (0.5, length + 0.1, 0.24), (0.0, centre_y, top + 0.02), bevel=0.08 if parts.detailed else 0.0, segments=1)
    if parts.detailed:
        for end_y in (y_start - overhang, y_end + overhang):
            for side in (1, -1):
                start = (side * 0.1, end_y, top - 0.05)
                finish = (side * reach, end_y, top - reach * math.tan(pitch) - 0.05)
                parts.main.beam("Trim", start, finish, 0.3, 0.09)
    if across_x:
        parts.pop()


def hip_roof(parts, material, half_x, half_y, eave_z, apex_z, overhang):
    x = half_x + overhang
    y = half_y + overhang
    base = eave_z - 0.18
    ridge = max(half_y - half_x, 0.35) * 0.85
    vertices = [(-x, -y, base), (x, -y, base), (x, y, base), (-x, y, base), (0, -ridge, apex_z), (0, ridge, apex_z)]
    faces = [(0, 3, 2, 1), (0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    parts.main.solid(material, vertices, faces, bevel=0.05 if parts.detailed else 0.0, segments=1)


def window(parts, x, y, z, width, height, yaw=0.0, shutters=None, flowers=False, sill="Stone"):
    main = parts.main
    parts.push((x, y, 0.0), (0.0, 0.0, yaw))
    if parts.detailed:
        main.box("Trim", (width + 0.36, 0.1, height + 0.36), (0.0, -0.03, z))
        main.box("Glass", (width, 0.07, height), (0.0, -0.08, z))
        main.box("Trim", (0.07, 0.09, height), (0.0, -0.12, z))
        main.box("Trim", (width, 0.09, 0.07), (0.0, -0.12, z + 0.1))
        main.box(sill, (width + 0.5, 0.3, 0.12), (0.0, -0.17, z - height / 2 - 0.22), bevel=0.03, segments=1)
        parts.glow.box("GlowWarm", (width - 0.04, 0.02, height - 0.04), (0.0, -0.125, z))
        if shutters:
            for side in (1, -1):
                main.box(shutters, (0.5, 0.07, height + 0.2), (side * (width / 2 + 0.52), -0.1, z), bevel=0.02, segments=1)
        if flowers:
            box_z = z - height / 2 - 0.55
            main.box("Wood", (width + 0.3, 0.3, 0.28), (0.0, -0.27, box_z), bevel=0.04, segments=1)
            main.box("Soil", (width + 0.2, 0.22, 0.05), (0.0, -0.27, box_z + 0.14))
            for index in range(5):
                fx = (index / 4.0 - 0.5) * (width + 0.1)
                colour = ["BlossomPink", "BlossomYellow", "BlossomWhite"][index % 3]
                main.sphere("LeavesLight", (0.17, 0.14, 0.12), (fx, -0.27, box_z + 0.24), subdivisions=1, bump=0.15, seed=index)
                main.sphere(colour, (0.07, 0.07, 0.07), (fx + 0.04, -0.32, box_z + 0.36), subdivisions=1)
    else:
        main.box("Glass", (width, 0.08, height), (0.0, -0.04, z))
    parts.pop()


def door(parts, x, y, width, height, material, steps=True):
    main = parts.main
    parts.push((x, y, 0.0))
    z0 = 0.4
    if parts.detailed:
        main.prism("Stone", local.arch_profile(width + 0.4, height + 0.28, 8), -0.12, 0.0, centre=(0.0, 0.0, z0), bevel=0.03, segments=1)
        main.prism(material, local.arch_profile(width, height, 8), -0.2, -0.08, centre=(0.0, 0.0, z0 + 0.04))
        main.box("Metal", (width - 0.1, 0.04, 0.08), (0.0, -0.22, z0 + 0.6))
        main.box("Metal", (width - 0.1, 0.04, 0.08), (0.0, -0.22, z0 + 1.5))
        main.sphere("Metal", (0.06, 0.05, 0.06), (width * 0.33, -0.26, z0 + 1.1), subdivisions=1)
        if steps:
            main.box("Stone", (width + 1.0, 0.9, 0.2), (0.0, -0.55, 0.1), bevel=0.04, segments=1)
            main.box("Stone", (width + 1.5, 0.5, 0.1), (0.0, -1.2, 0.05), bevel=0.03, segments=1)
    else:
        main.box(material, (width, 0.1, height), (0.0, -0.05, z0 + height / 2))
    parts.pop()


def chimney(parts, x, y, base_z, top_z, size=0.95, pots=2):
    main = parts.main
    main.box("Brick", (size, size, top_z - base_z), (x, y, (top_z + base_z) / 2), bevel=0.04 if parts.detailed else 0.0, segments=1)
    if parts.detailed:
        main.box("Stone", (size + 0.3, size + 0.3, 0.18), (x, y, top_z + 0.09), bevel=0.04, segments=1)
        for index in range(pots):
            offset = (index - (pots - 1) / 2) * 0.4
            main.cylinder("Brick", 0.15, 0.45, (x + offset, y, top_z + 0.4), segments=8)


def plinth(parts, half_x, y0, y1, height=0.5):
    parts.main.box("Stone", (2 * half_x + 0.3, y1 - y0 + 0.3, height), (0.0, (y0 + y1) / 2, height / 2), bevel=0.05 if parts.detailed else 0.0, segments=1)


def shrub(parts, x, y, radius, flower="BlossomPink", count=0):
    main = parts.main
    sub = 2 if parts.detailed else 1
    for index in range(3):
        angle = index / 3.0 * math.tau + parts.rng.random()
        r = radius * (0.7 + parts.rng.random() * 0.25)
        main.sphere("Leaves" if index % 2 else "LeavesLight", (r, r, r * 0.85), (x + math.cos(angle) * radius * 0.45, y + math.sin(angle) * radius * 0.45, r * 0.8), subdivisions=sub, bump=0.15, frequency=2.0, seed=parts.rng.random() * 9, radial=(x, y, -0.2))
    for index in range(count):
        direction = Vector((parts.rng.random() * 2 - 1, parts.rng.random() * 2 - 1, parts.rng.random() * 0.8 + 0.2)).normalized()
        main.sphere(flower, (0.06, 0.06, 0.06), (x + direction.x * radius * 1.2, y + direction.y * radius * 1.2, radius * 0.9 + direction.z * radius), subdivisions=1)


def loaf_hedge(parts, x0, x1, y, height=0.95, depth=0.5):
    count = max(1, int(round((x1 - x0) / 2.2)))
    step = (x1 - x0) / count
    for index in range(count):
        cx = x0 + step * (index + 0.5)
        parts.main.sphere("Hedge", (step * 0.56, depth, height * 0.55), (cx, y, height * 0.5), subdivisions=3 if parts.detailed else 1, bump=0.1, frequency=2.0, seed=parts.rng.random() * 9, radial=(cx, y, height * 0.05))


def picket_fence(parts, x0, x1, y, gap_x=None, gap=1.5):
    main = parts.main
    x = x0
    while x < x1:
        if gap_x is None or abs(x - gap_x) > gap / 2:
            main.box("Trim", (0.11, 0.04, 0.78), (x, y, 0.39), segments=1)
        x += 0.3
    for z in (0.22, 0.58):
        for (a, b) in ((x0, (gap_x - gap / 2) if gap_x is not None else x1), ((gap_x + gap / 2) if gap_x is not None else x1, x1)):
            if b - a > 0.2:
                main.box("Trim", (b - a, 0.05, 0.07), ((a + b) / 2, y + 0.04, z))
    posts = [x0, x1] + ([gap_x - gap / 2, gap_x + gap / 2] if gap_x is not None else [])
    for px in posts:
        main.box("Trim", (0.14, 0.14, 0.95), (px, y, 0.47), bevel=0.02, segments=1)


def stone_wall(parts, x0, x1, y, gap_x=None, gap=1.5):
    main = parts.main
    spans = [(x0, x1)] if gap_x is None else [(x0, gap_x - gap / 2), (gap_x + gap / 2, x1)]
    for a, b in spans:
        main.box("Stone", (b - a, 0.36, 0.55), ((a + b) / 2, y, 0.27), bevel=0.06, segments=1)
        main.box("Stone", (b - a + 0.06, 0.44, 0.1), ((a + b) / 2, y, 0.58), bevel=0.04, segments=1)
    if gap_x is not None:
        for px in (gap_x - gap / 2, gap_x + gap / 2):
            main.box("Stone", (0.4, 0.4, 0.95), (px, y, 0.47), bevel=0.05, segments=1)


def path(parts, x, setback, width=1.3):
    parts.main.box("Paving", (width, setback, 0.06), (x, setback / 2, 0.03))


def finish(parts_list, output_dir, file_name, tint=None):
    objects = []
    for parts in parts_list:
        if parts.lod:
            tinted = parts.main.copy() if tint else None
            objects.append(parts.main.finish(far=True))
            if tinted is not None:
                objects.append(tinted.finish(parts.main.name + "_Alt", far=True, remap=tint))
        else:
            middle = parts.main.copy()
            middle_tinted = parts.main.copy() if tint else None
            objects.append(parts.main.finish())
            objects.append(middle.finish(parts.main.name + "_Mid", far=True))
            if middle_tinted is not None:
                objects.append(middle_tinted.finish(parts.main.name + "_Mid_Alt", far=True, remap=tint))
        if parts.glow is not None:
            objects.append(parts.glow.finish())
    local.export(objects, output_dir, file_name)
    return objects


def house_a(lod):
    parts = Parts("HouseA_LOD1" if lod else "HouseA", lod)
    hw, setback = 3.2, 6.0
    cy = setback + hw
    parts.push((0, cy, 0))
    plinth(parts, 5.0, -hw, hw)
    gable_walls(parts, "PlasterRose", hw, -5.0, 5.0, 0.45, 3.5, 6.2, across_x=True)
    gable_roof(parts, "Roof", hw, -5.0, 5.0, 3.5, 6.35, 0.55, across_x=True)
    wing = 1.8
    parts.push((2.2, -hw - wing / 2 + 0.7, 0))
    gable_walls(parts, "PlasterRose", 1.9, -wing / 2 - 0.7, wing / 2 + 0.7, 0.45, 3.5, 5.3)
    gable_roof(parts, "Roof", 1.9, -wing / 2 - 0.7, wing / 2 + 0.7, 3.5, 5.3, 0.5)
    parts.pop()
    chimney(parts, -3.4, 0.4, 5.0, 8.1)
    door(parts, 2.2, -hw - wing, 1.25, 2.3, "DoorMustard")
    window(parts, -3.4, -hw, 2.2, 1.3, 1.4, shutters="ShutterGreen", flowers=True)
    window(parts, -0.7, -hw, 2.2, 1.3, 1.4, shutters="ShutterGreen", flowers=True)
    window(parts, -2.0, hw, 2.2, 1.3, 1.4, yaw=math.pi)
    window(parts, 2.0, hw, 2.2, 1.3, 1.4, yaw=math.pi)
    window(parts, 5.0, 0.0, 4.2, 0.9, 1.0, yaw=-math.pi / 2)
    window(parts, -5.0, 0.0, 4.2, 0.9, 1.0, yaw=math.pi / 2)
    parts.pop()
    if parts.detailed:
        path(parts, 2.2, setback - 0.6)
        picket_fence(parts, -7.0, 7.0, 0.0, gap_x=2.2)
        shrub(parts, -4.5, 4.4, 0.6, "BlossomPink", 10)
        shrub(parts, 5.5, 4.2, 0.55, "BlossomYellow", 10)
        shrub(parts, -1.4, 5.2, 0.42, "BlossomWhite", 8)
    return parts


def house_b(lod):
    parts = Parts("HouseB_LOD1" if lod else "HouseB", lod)
    hw, hd, setback = 3.2, 3.8, 4.6
    cy = setback + hd
    parts.push((0, cy, 0))
    plinth(parts, hw, -hd, hd)
    gable_walls(parts, "Brick", hw, -hd, hd, 0.45, 5.4, 9.0)
    gable_roof(parts, "RoofSlate", hw, -hd, hd, 5.4, 9.15, 0.5)
    if parts.detailed:
        parts.main.box("Trim", (2 * hw + 0.12, 0.14, 0.22), (0.0, -hd - 0.03, 3.1), bevel=0.03, segments=1)
        parts.main.box("Trim", (0.7, 0.1, 0.7), (0.0, -hd - 0.03, 6.9))
        parts.main.cylinder("Glass", 0.38, 0.06, (0.0, -hd - 0.08, 6.9), (math.pi / 2, 0, 0), segments=14)
        parts.glow.cylinder("GlowWarm", 0.34, 0.02, (0.0, -hd - 0.12, 6.9), (math.pi / 2, 0, 0), segments=14)
    chimney(parts, 2.3, 1.6, 6.6, 10.0, 0.9)
    door(parts, -1.9, -hd, 1.2, 2.2, "DoorBlue")
    bay_x = 1.1
    parts.main.box("Brick", (2.7, 0.9, 2.5), (bay_x, -hd - 0.45, 1.7), bevel=0.04 if parts.detailed else 0.0, segments=1)
    parts.main.box("RoofSlate", (3.0, 1.2, 0.14), (bay_x, -hd - 0.55, 3.05), (0.12, 0, 0), bevel=0.03 if parts.detailed else 0.0, segments=1)
    window(parts, bay_x, -hd - 0.9, 1.7, 1.9, 1.4, sill="Trim")
    window(parts, -1.9, -hd, 6.7 - 1.3, 1.0, 1.5, shutters="ShutterGreen")
    window(parts, bay_x, -hd, 6.7 - 1.3, 1.0, 1.5, shutters="ShutterGreen")
    window(parts, -1.2, hd, 2.0, 1.1, 1.5, yaw=math.pi)
    window(parts, 1.2, hd, 2.0, 1.1, 1.5, yaw=math.pi)
    window(parts, -1.2, hd, 6.0, 1.1, 1.5, yaw=math.pi)
    window(parts, 1.2, hd, 6.0, 1.1, 1.5, yaw=math.pi)
    parts.pop()
    if parts.detailed:
        path(parts, -1.9, setback - 0.7, 1.2)
        stone_wall(parts, -4.0, 4.0, 0.0, gap_x=-1.9, gap=1.4)
        shrub(parts, 2.8, 1.6, 0.5, "BlossomPink", 8)
        shrub(parts, -3.2, 1.4, 0.45, "BlossomWhite", 8)
        parts.main.cylinder("Stone", 0.28, 0.4, (0.5, 3.4, 0.2), segments=10, bevel=0.04)
        shrub(parts, 0.5, 3.4, 0.3, "BlossomYellow", 6)
    return parts


def house_c(lod):
    parts = Parts("HouseC_LOD1" if lod else "HouseC", lod)
    hw, hd, setback = 4.0, 3.2, 6.0
    cy = setback + hd
    parts.push((0, cy, 0))
    plinth(parts, hw, -hd, hd)
    parts.main.box("PlasterBlue", (2 * hw, 2 * hd, 4.6), (0.0, 0.0, 0.45 + 2.3), bevel=0.05 if parts.detailed else 0.0, segments=1)
    parts.push((0, 0, 0), (0, 0, math.pi / 2))
    hip_roof(parts, "RoofSlate", hd, hw, 5.0, 7.5, 0.6)
    parts.pop()
    chimney(parts, 2.4, 0.2, 6.0, 9.0, 0.9, 1)
    tx, ty = -3.9, -hd + 0.2
    parts.main.cylinder("PlasterBlue", 1.65, 6.0, (tx, ty, 0.45 + 3.0), segments=16 if parts.detailed else 10, bevel=0.0)
    parts.main.cylinder("RoofSlate", 2.25, 3.6, (tx, ty, 6.45 + 1.8), segments=16 if parts.detailed else 10, radius_top=0.04)
    if parts.detailed:
        parts.main.cylinder("Trim", 1.8, 0.22, (tx, ty, 6.4), segments=16)
        parts.main.cylinder("Trim", 0.18, 0.6, (tx, ty, 10.3), segments=8)
        for level_z, level_h in ((2.0, 1.1), (4.4, 1.1)):
            for angle in (-0.5, 0.5):
                a = -math.pi / 2 + angle
                px, py = tx + math.cos(a) * 1.64, ty + math.sin(a) * 1.64
                parts.main.box("Glass", (0.55, 0.12, level_h), (px, py, level_z), (0.0, 0.0, a + math.pi / 2))
                parts.glow.box("GlowWarm", (0.5, 0.02, level_h - 0.06), (px + math.cos(a) * 0.04, py + math.sin(a) * 0.04, level_z), (0.0, 0.0, a + math.pi / 2))
    deck_z = 0.45
    if parts.detailed:
        parts.main.box("Wood", (5.0, 1.8, 0.16), (1.2, -hd - 0.9, deck_z - 0.05), bevel=0.03, segments=1)
        for px in (-1.1, 0.4, 1.9, 3.5):
            parts.main.cylinder("Trim", 0.09, 2.5, (px, -hd - 1.7, deck_z + 1.2), segments=8)
        parts.main.box("Trim", (5.0, 0.16, 0.18), (1.2, -hd - 1.7, deck_z + 2.5), bevel=0.03, segments=1)
        veranda_slope = math.atan2(0.9, 1.9)
        parts.main.box("RoofSlate", (5.4, 2.1, 0.12), (1.2, -hd - 0.85, deck_z + 3.0), (veranda_slope, 0, 0), bevel=0.03, segments=1)
        parts.main.box("Wood", (1.2, 0.04, 0.5), (2.0, -hd - 1.72, deck_z + 0.35))
    door(parts, 1.5, -hd, 1.2, 2.2, "DoorMustard", steps=False)
    window(parts, -0.7, -hd, 1.9, 1.1, 1.5)
    window(parts, 3.0, -hd, 1.9, 1.0, 1.5)
    window(parts, -0.7, -hd, 4.0, 1.1, 1.4, shutters="ShutterGreen")
    window(parts, 3.0, -hd, 4.0, 1.0, 1.4, shutters="ShutterGreen")
    window(parts, -1.5, hd, 2.3, 1.2, 1.5, yaw=math.pi)
    window(parts, 1.5, hd, 2.3, 1.2, 1.5, yaw=math.pi)
    window(parts, 4.0, 0.0, 2.3, 1.2, 1.5, yaw=-math.pi / 2)
    parts.pop()
    if parts.detailed:
        path(parts, 1.5, setback - 1.6, 1.3)
        loaf_hedge(parts, -8.0, 0.4, 0.0)
        loaf_hedge(parts, 2.6, 8.0, 0.0)
        shrub(parts, -6.0, 3.0, 0.6, "BlossomPink", 10)
        shrub(parts, 6.0, 3.4, 0.6, "BlossomYellow", 10)
    return parts


def house_d(lod):
    parts = Parts("HouseD_LOD1" if lod else "HouseD", lod)
    hw, setback = 3.2, 5.6
    cy = setback + hw
    parts.push((0, cy, 0))
    plinth(parts, 4.7, -hw, hw)
    gable_walls(parts, "PlasterSage", hw, -4.7, 4.7, 0.45, 3.1, 6.1, across_x=True)
    gable_roof(parts, "RoofSlate", hw, -4.7, 4.7, 3.1, 6.25, 0.55, across_x=True)
    shed_x = 6.3
    parts.main.box("PlasterSage", (3.2, 4.0, 2.7), (shed_x, 0.0, 0.45 + 1.35), bevel=0.04 if parts.detailed else 0.0, segments=1)
    parts.main.box("RoofSlate", (3.9, 4.6, 0.14), (shed_x, 0.0, 3.35), (0.0, -0.18, 0.0), bevel=0.03 if parts.detailed else 0.0, segments=1)
    chimney(parts, -1.3, 0.3, 5.0, 8.0, 0.9)
    if parts.detailed:
        for px in (-1.3, 1.3):
            parts.main.cylinder("Trim", 0.08, 2.3, (px, -hw - 2.1, 0.45 + 1.15), segments=8)
        parts.main.box("Wood", (3.2, 2.2, 0.14), (0.0, -hw - 1.1, 0.4), bevel=0.03, segments=1)
        parts.push((0, -hw - 1.2, 2.75))
        parts.main.prism("PlasterSage", [(-1.5, 0.0), (1.5, 0.0), (0.0, 1.0)], -1.0, -0.92)
        gable_roof(parts, "RoofSlate", 1.6, -0.9, 0.9, 0.0, 1.1, 0.3)
        parts.pop()
        for px in (-2.3, 2.3):
            parts.push((px, -1.5, 5.25))
            parts.main.prism("PlasterSage", [(-0.8, 0.0), (0.8, 0.0), (0.0, 0.65)], -0.95, -0.9)
            gable_roof(parts, "RoofSlate", 0.85, -0.9, 0.9, 0.0, 0.7, 0.15)
            parts.pop()
            parts.main.box("PlasterSage", (1.6, 1.8, 1.5), (px, -1.5, 4.5), bevel=0.03, segments=1)
            window(parts, px, -2.4, 4.5, 0.8, 0.85, sill="Trim")
    else:
        for px in (-2.3, 2.3):
            parts.main.box("PlasterSage", (1.6, 1.8, 1.5), (px, -1.5, 4.5))
    door(parts, 0.0, -hw, 1.2, 2.2, "DoorBlue", steps=False)
    window(parts, -2.8, -hw, 2.0, 1.2, 1.4, shutters="ShutterGreen", flowers=True)
    window(parts, 2.8, -hw, 2.0, 1.2, 1.4, shutters="ShutterGreen", flowers=True)
    window(parts, -2.0, hw, 2.0, 1.2, 1.4, yaw=math.pi)
    window(parts, 2.0, hw, 2.0, 1.2, 1.4, yaw=math.pi)
    window(parts, -4.7, 0.0, 4.0, 0.8, 1.0, yaw=math.pi / 2)
    parts.pop()
    if parts.detailed:
        path(parts, 0.0, setback - 2.4)
        picket_fence(parts, -6.0, 6.0, 0.0, gap_x=0.0)
        loaf_hedge(parts, -9.5, -6.2, 0.6, 0.8)
        loaf_hedge(parts, 6.2, 9.5, 0.6, 0.8)
        shrub(parts, -3.8, 3.4, 0.55, "BlossomWhite", 8)
        shrub(parts, 3.8, 3.4, 0.55, "BlossomPink", 8)
    return parts


HOUSES = {"A": house_a, "B": house_b, "C": house_c, "D": house_d}


def build_houses(output_dir, letters=None):
    built = []
    for letter in letters or HOUSES:
        maker = HOUSES[letter]
        full, far = maker(False), maker(True)
        built.extend(finish([full, far], output_dir, "StorybookHouse%s.fbx" % letter, palette.TINTS.get("House" + letter)))
    return built
