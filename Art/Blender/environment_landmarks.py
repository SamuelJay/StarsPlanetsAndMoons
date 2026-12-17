"""Landmark buildings of the Storybook Earth town: the flint church, the shop parade and the thatched inn.

Like the neighbour houses, each is built at full detail, as a one-material far version (palette UVs) and with a
separate night-glow mesh. Model origin is the middle of the street frontage; the front faces -Y and the building
sits behind it (+Y). The church origin is the middle of its south side.
"""
import math

import environment_houses as houses
import kit

GLOW = "GlowWarm"


def lancet_profile(width, height, segments=6):
    half = width / 2.0
    spring = height - width * 0.866
    points = [(-half, 0.0), (half, 0.0), (half, spring)]
    for step in range(1, segments):
        x = half - half * step / segments
        points.append((x, spring + math.sqrt(max(width * width - (x + half) ** 2, 0.0))))
    points.append((0.0, height))
    for step in range(segments - 1, 0, -1):
        x = -(half - half * step / segments)
        points.append((x, spring + math.sqrt(max(width * width - (x - half) ** 2, 0.0))))
    points.append((-half, spring))
    return points


def lancet(parts, x, y, z, width, height, yaw=0.0):
    parts.push((x, y, 0.0), (0.0, 0.0, yaw))
    if parts.detailed:
        parts.main.prism("Stone", lancet_profile(width + 0.45, height + 0.35), -0.16, 0.02, centre=(0.0, 0.0, z - 0.18))
        parts.main.prism("Glass", lancet_profile(width, height), -0.22, -0.1, centre=(0.0, 0.0, z))
        parts.main.box("Stone", (0.08, 0.06, height * 0.7), (0.0, -0.24, z + height * 0.35))
        parts.glow.prism(GLOW, lancet_profile(width - 0.08, height - 0.08), -0.25, -0.23, centre=(0.0, 0.0, z + 0.04))
    else:
        parts.main.prism("Glass", lancet_profile(width, height, 2), -0.1, 0.0, centre=(0.0, 0.0, z))
    parts.pop()


def buttress(parts, x, y, height, depth=0.9, yaw=0.0):
    parts.push((x, y, 0.0), (0.0, 0.0, yaw))
    parts.main.box("Stone", (0.7, depth, height * 0.6), (0.0, -depth / 2, height * 0.3), bevel=0.04, segments=1)
    parts.main.box("Stone", (0.6, depth * 0.6, height * 0.4), (0.0, -depth * 0.3, height * 0.8), bevel=0.04, segments=1)
    parts.main.box("Stone", (0.62, depth * 0.75, 0.16), (0.0, -depth * 0.4, height * 0.6), (0.35, 0.0, 0.0), bevel=0.02, segments=1)
    parts.pop()


def church_tower(parts, cx, cy):
    size, top = 6.5, 17.0
    main = parts.main
    main.box("Stone", (size + 0.5, size + 0.5, 0.6), (cx, cy, 0.3), bevel=0.05 if parts.detailed else 0.0, segments=1)
    main.box("Flint", (size, size, top), (cx, cy, top / 2), bevel=0.04 if parts.detailed else 0.0, segments=1)
    main.cylinder("RoofSlate", size * 0.43, 13.0, (cx, cy, top + 0.4 + 6.5), (0, 0, math.pi / 8), segments=8, radius_top=0.05)
    if not parts.detailed:
        main.box("Stone", (size + 0.3, size + 0.3, 1.0), (cx, cy, top + 0.3))
        return
    for sx in (1, -1):
        for sy in (1, -1):
            main.box("Stone", (0.7, 0.7, top), (cx + sx * (size / 2 - 0.25), cy + sy * (size / 2 - 0.25), top / 2), bevel=0.03, segments=1)
    for band in (6.0, 12.0):
        main.box("Stone", (size + 0.2, size + 0.2, 0.25), (cx, cy, band), bevel=0.03, segments=1)
    main.box("Stone", (size + 0.36, size + 0.36, 0.5), (cx, cy, top + 0.15), bevel=0.05, segments=1)
    for side in range(4):
        angle = side * math.pi / 2
        dx, dy = math.sin(angle), -math.cos(angle)
        tx, ty = math.cos(angle), math.sin(angle)
        for index in range(4):
            offset = (index - 1.5) * (size / 4)
            px = cx + dx * (size / 2 + 0.05) + tx * offset
            py = cy + dy * (size / 2 + 0.05) + ty * offset
            main.box("Stone", (0.7, 0.7, 0.8), (px, py, top + 0.8), (0, 0, angle), bevel=0.04, segments=1)
        parts.push((cx + dx * size / 2, cy + dy * size / 2, 0.0), (0.0, 0.0, angle))
        for offset in (-0.8, 0.8):
            main.prism("Stone", lancet_profile(1.15, 2.4), -0.12, 0.05, centre=(offset, 0.0, 13.1))
            main.prism("WoodDark", lancet_profile(0.85, 2.15), -0.06, 0.06, centre=(offset, 0.0, 13.2))
            for louvre in range(4):
                main.box("WoodDark", (0.8, 0.1, 0.07), (offset, -0.12, 13.5 + louvre * 0.4), (0.5, 0, 0))
        parts.pop()
    parts.push((cx, cy - size / 2, 0.0))
    main.cylinder("Stone", 1.3, 0.2, (0.0, -0.05, 9.4), (math.pi / 2, 0, 0), segments=24)
    main.cylinder("Trim", 1.1, 0.12, (0.0, -0.18, 9.4), (math.pi / 2, 0, 0), segments=24)
    main.box("Metal", (0.08, 0.04, 0.85), (0.0, -0.26, 9.75))
    main.box("Metal", (0.62, 0.04, 0.08), (0.26, -0.27, 9.4))
    for tick in range(12):
        angle = tick * math.tau / 12
        main.box("Metal", (0.06, 0.03, 0.18), (math.sin(angle) * 0.92, -0.25, 9.4 + math.cos(angle) * 0.92), (0, angle, 0))
    parts.glow.cylinder(GLOW, 1.0, 0.02, (0.0, -0.25, 9.4), (math.pi / 2, 0, 0), segments=20)
    parts.pop()
    main.cylinder("Metal", 0.05, 1.6, (cx, cy, top + 13.4 + 0.8), segments=6)
    main.box("BlossomYellow", (0.9, 0.06, 0.05), (cx, cy, top + 14.4))
    main.box("BlossomYellow", (0.05, 0.9, 0.05), (cx, cy, top + 14.4))
    main.sphere("BlossomYellow", (0.18, 0.18, 0.18), (cx, cy, top + 14.9), subdivisions=1)
    lancet(parts, cx - size / 2, cy, 2.0, 1.4, 3.6, yaw=-math.pi / 2)
    for sx in (1, -1):
        parts.push((cx - size / 2 + 0.3, cy + sx * (size / 2 - 0.3), 0.0), (0.0, 0.0, -math.pi / 2 - sx * math.pi / 4))
        main.box("Stone", (0.8, 1.2, 4.5), (0.0, -0.6, 2.25), bevel=0.04, segments=1)
        main.box("Stone", (0.7, 0.8, 3.5), (0.0, -0.4, 6.0), bevel=0.04, segments=1)
        parts.pop()


def church(lod):
    parts = houses.Parts("Church_LOD1" if lod else "Church", lod)
    main = parts.main
    nave_x0, nave_x1, nave_y0, nave_y1 = -10.5, 7.5, 1.5, 10.0
    nave_hw = (nave_y1 - nave_y0) / 2
    nave_cy = (nave_y0 + nave_y1) / 2
    church_tower(parts, -13.75, nave_cy)
    parts.push(((nave_x0 + nave_x1) / 2, nave_cy, 0.0))
    half_length = (nave_x1 - nave_x0) / 2
    main.box("Stone", (2 * half_length + 0.3, 2 * nave_hw + 0.3, 0.45), (0.0, 0.0, 0.22), bevel=0.04 if parts.detailed else 0.0, segments=1)
    houses.gable_walls(parts, "Flint", nave_hw, -half_length, half_length, 0.4, 7.0, 12.0, across_x=True)
    houses.gable_roof(parts, "Roof", nave_hw, -half_length, half_length, 7.0, 12.15, 0.55, across_x=True, thickness=0.2)
    parts.pop()
    chancel_x0, chancel_x1, chancel_hw = 7.5, 15.0, 2.9
    parts.push(((chancel_x0 + chancel_x1) / 2, nave_cy, 0.0))
    chancel_half = (chancel_x1 - chancel_x0) / 2
    houses.gable_walls(parts, "Flint", chancel_hw, -chancel_half, chancel_half, 0.4, 5.6, 9.3, across_x=True)
    houses.gable_roof(parts, "Roof", chancel_hw, -chancel_half, chancel_half, 5.6, 9.45, 0.45, across_x=True, thickness=0.18)
    parts.pop()
    porch_x, porch_hw = -3.5, 2.1
    parts.push((porch_x, 0.0, 0.0))
    houses.gable_walls(parts, "Flint", porch_hw, -2.4, nave_y0, 0.3, 3.0, 5.0)
    houses.gable_roof(parts, "Roof", porch_hw, -2.4, nave_y0, 3.0, 5.15, 0.3, thickness=0.16)
    parts.pop()
    if parts.detailed:
        parts.push((porch_x, -2.4, 0.0))
        main.prism("Stone", lancet_profile(1.9, 2.9), -0.12, 0.02, centre=(0.0, 0.0, 0.3))
        main.prism("Door", lancet_profile(1.5, 2.6), -0.06, 0.06, centre=(0.0, 0.0, 0.3))
        main.box("Stone", (3.2, 1.2, 0.18), (0.0, -0.6, 0.09), bevel=0.03, segments=1)
        parts.glow.box(GLOW, (0.6, 0.02, 0.4), (0.0, -0.14, 3.4))
        parts.pop()
        for wall_y, yaw in ((nave_y0, 0.0), (nave_y1, math.pi)):
            for x in (-8.3, 1.2, 5.3):
                lancet(parts, x, wall_y, 2.4, 1.3, 3.4, yaw)
            for x in (-6.3, -0.3, 3.3, 7.2):
                if wall_y == nave_y0 and abs(x - porch_x) < 2.6:
                    continue
                buttress(parts, x, wall_y, 5.6, yaw=yaw)
        for wall_y, yaw in ((nave_cy - chancel_hw, 0.0), (nave_cy + chancel_hw, math.pi)):
            lancet(parts, 11.3, wall_y, 2.0, 1.1, 2.6, yaw)
        lancet(parts, chancel_x1, nave_cy, 1.8, 2.4, 4.6, yaw=math.pi / 2)
        for sy in (1, -1):
            buttress(parts, chancel_x1, nave_cy + sy * (chancel_hw - 0.3), 4.6, yaw=math.pi / 2)
        main.box("Stone", (0.5, 0.5, 0.9), (chancel_x1 + 0.1, nave_cy, 9.6), bevel=0.04, segments=1)
        main.box("Stone", (0.12, 0.12, 0.9), (chancel_x1 + 0.1, nave_cy, 10.4))
        main.box("Stone", (0.12, 0.6, 0.12), (chancel_x1 + 0.1, nave_cy, 10.55))
    else:
        for wall_y, yaw in ((nave_y0, 0.0), (nave_y1, math.pi)):
            for x in (-8.3, 1.2, 5.3):
                lancet(parts, x, wall_y, 2.4, 1.3, 3.4, yaw)
    return parts


def shopfront(parts, x, width, sign, awning, kind):
    main = parts.main
    window_width = width - 2.2
    main.box("WoodDark", (width - 0.2, 0.3, 0.55), (x, -0.05, 0.28), bevel=0.03, segments=1)
    main.box("Trim", (width - 0.1, 0.24, 0.22), (x, -0.08, 3.0), bevel=0.03, segments=1)
    main.box(sign, (width - 0.3, 0.2, 0.62), (x, -0.12, 3.45), bevel=0.04, segments=1)
    main.box("Trim", (width - 0.1, 0.3, 0.14), (x, -0.14, 3.82), bevel=0.03, segments=1)
    wx = x - 0.7
    main.box("Glass", (window_width, 0.06, 2.2), (wx, 0.02, 1.68))
    for side in (1, -1):
        main.box("Trim", (0.16, 0.18, 2.4), (wx + side * window_width / 2, -0.05, 1.68), bevel=0.02, segments=1)
    main.box("Trim", (window_width, 0.14, 0.1), (wx, -0.05, 2.3), bevel=0.02, segments=1)
    for index in range(1, 3):
        main.box("Trim", (0.06, 0.1, 2.2), (wx - window_width / 2 + index * window_width / 3, -0.04, 1.68))
    door_x = x + width / 2 - 1.05
    main.box(sign, (1.0, 0.1, 2.35), (door_x, -0.02, 1.25), bevel=0.02, segments=1)
    main.box("Glass", (0.6, 0.04, 0.9), (door_x, -0.08, 1.75))
    main.box("Metal", (0.05, 0.05, 0.3), (door_x - 0.35, -0.1, 1.2))
    parts.glow.box(GLOW, (window_width - 0.1, 0.02, 2.1), (wx, -0.02, 1.68))
    parts.glow.box(GLOW, (0.55, 0.02, 0.85), (door_x, -0.11, 1.75))
    if awning:
        main.box(awning, (width - 0.5, 1.7, 0.07), (x, -0.85, 2.82), (-0.38, 0.0, 0.0), segments=1)
        main.box(awning, (width - 0.5, 0.06, 0.32), (x, -1.66, 2.36), segments=1)
        for side in (1, -1):
            main.box("Metal", (0.04, 1.4, 0.04), (x + side * (width / 2 - 0.3), -0.75, 2.55), (-0.38, 0.0, 0.0))
    if kind == "grocer":
        for index in range(3):
            cx = wx - window_width / 2 + 0.8 + index * 1.25
            main.box("Wood", (1.0, 0.7, 0.32), (cx, -0.55, 0.55), (0.25, 0, 0), bevel=0.02, segments=1)
            main.box("Wood", (0.1, 0.1, 0.55), (cx - 0.45, -0.75, 0.27))
            main.box("Wood", (0.1, 0.1, 0.55), (cx + 0.45, -0.75, 0.27))
            fruit = ["Apple", "BlossomYellow", "LeavesLight"][index]
            for apple in range(6):
                main.sphere(fruit, (0.1, 0.1, 0.1), (cx - 0.3 + (apple % 3) * 0.3, -0.45 - (apple // 3) * 0.25, 0.78 - (apple // 3) * 0.06), subdivisions=1)
    if kind == "cafe":
        for index, tx in enumerate((x - 1.6, x + 0.4)):
            main.cylinder("Metal", 0.04, 0.72, (tx, -1.0, 0.36), segments=6)
            main.cylinder("Trim", 0.36, 0.04, (tx, -1.0, 0.74), segments=12)
            for side in (1, -1):
                main.box("Wood", (0.36, 0.36, 0.05), (tx + side * 0.55, -1.0, 0.45), segments=1)
                main.box("Wood", (0.05, 0.36, 0.42), (tx + side * 0.72, -1.0, 0.68), segments=1)
            if index == 1:
                main.cylinder("Metal", 0.025, 2.2, (tx, -1.0, 1.1), segments=6)
                main.cylinder("AwningGreen", 1.15, 0.45, (tx, -1.0, 2.25), segments=8, radius_top=0.05)
    if kind == "post":
        main.cylinder("MailboxRed", 0.24, 1.25, (x - 2.0, -0.95, 0.62), segments=12)
        main.sphere("MailboxRed", (0.26, 0.26, 0.16), (x - 2.0, -0.95, 1.28), subdivisions=2)
        main.box("Metal", (0.3, 0.05, 0.05), (x - 2.0, -1.2, 1.0))


PARADE_UNITS = [
    (-9.75, "PlasterBlue", "gable", 6.6, 9.4, "AwningBlue", "DoorBlue", "bakery"),
    (-3.25, "Brick", "ridge", 7.2, 9.9, "Awning", "WoodDark", "grocer"),
    (3.25, "PlasterRose", "gable", 6.4, 9.2, "AwningGreen", "ShutterGreen", "cafe"),
    (9.75, "Plaster", "ridge", 6.8, 9.6, None, "MailboxRed", "post"),
]


def parade(lod):
    parts = houses.Parts("Parade_LOD1" if lod else "Parade", lod)
    main = parts.main
    width, front, back = 6.5, 0.2, 10.0
    depth_half = (back - front) / 2
    centre_y = (front + back) / 2
    main.box("Stone", (4 * width + 0.3, back - front + 0.2, 0.25), (0.0, centre_y, 0.12), segments=1)
    for x, plaster, roof_kind, eave, apex, awning, sign, kind in PARADE_UNITS:
        parts.push((x, centre_y, 0.0))
        if roof_kind == "gable":
            houses.gable_walls(parts, plaster, width / 2, -depth_half, depth_half, 0.2, eave, apex)
            houses.gable_roof(parts, "Roof" if plaster != "PlasterBlue" else "RoofSlate", width / 2, -depth_half, depth_half, eave, apex + 0.15, 0.3, thickness=0.16)
        else:
            houses.gable_walls(parts, plaster, depth_half, -width / 2, width / 2, 0.2, eave, apex, across_x=True)
            houses.gable_roof(parts, "RoofSlate" if plaster == "Brick" else "Roof", depth_half, -width / 2, width / 2, eave, apex + 0.15, 0.2, across_x=True, thickness=0.16)
            if parts.detailed:
                main.box(plaster, (width, 0.3, 0.9), (0.0, -depth_half - 0.05, eave + 0.35), bevel=0.04, segments=1)
                main.box("Trim", (width + 0.1, 0.4, 0.14), (0.0, -depth_half - 0.05, eave + 0.85), bevel=0.03, segments=1)
        parts.pop()
        houses.chimney(parts, x + 1.6, centre_y + 2.0, apex - 1.4, apex + 1.4, 0.8, 2)
        if parts.detailed:
            shopfront(parts, x, width, sign, awning, kind)
            for wx in (x - 1.4, x + 1.4):
                houses.window(parts, wx, front, 5.0, 1.05, 1.45, shutters=None, flowers=(kind in ("cafe", "bakery")), sill="Trim")
            houses.window(parts, x, back, 2.0, 1.1, 1.3, yaw=math.pi)
            houses.window(parts, x, back, 5.0, 1.1, 1.3, yaw=math.pi)
        else:
            main.box("Glass", (width - 2.4, 0.08, 2.0), (x - 0.7, front - 0.04, 1.6))
            main.box(sign, (width - 0.3, 0.1, 0.6), (x, front - 0.06, 3.45))
            if awning:
                main.box(awning, (width - 0.5, 1.6, 0.1), (x, front - 0.85, 2.82), (-0.38, 0.0, 0.0))
    if parts.detailed:
        for x in (-13.0, -6.5, 0.0, 6.5, 13.0):
            main.box("Stone", (0.4, 0.35, 3.9), (x, front - 0.12, 1.95), bevel=0.03, segments=1)
        main.box("Paving", (4 * width, 5.0, 0.05), (0.0, back + 2.5, 0.025))
        for x in (-11.0, 1.0, 8.0):
            main.box("Wood", (2.2, 1.6, 1.9), (x, back + 1.5, 0.95), bevel=0.03, segments=1)
            main.box("RoofSlate", (2.5, 1.9, 0.1), (x, back + 1.5, 1.95), (0.1, 0, 0), segments=1)
    return parts


def timber_frame(parts, x0, x1, y, z0, z1, posts):
    main = parts.main
    for index in range(posts + 1):
        x = x0 + (x1 - x0) * index / posts
        main.box("WoodDark", (0.2, 0.12, z1 - z0), (x, y - 0.04, (z0 + z1) / 2), segments=1)
    for z in (z0 + 0.1, (z0 + z1) / 2, z1 - 0.1):
        main.box("WoodDark", (x1 - x0 + 0.2, 0.12, 0.2), ((x0 + x1) / 2, y - 0.04, z), segments=1)
    for index in (0, posts - 1):
        xa = x0 + (x1 - x0) * index / posts
        xb = x0 + (x1 - x0) * (index + 1) / posts
        zm = (z0 + z1) / 2
        main.beam("WoodDark", (xa, y - 0.05, zm + 0.05), (xb, y - 0.05, z1 - 0.15), 0.16, 0.1)


def inn(lod):
    parts = houses.Parts("Inn_LOD1" if lod else "Inn", lod)
    main = parts.main
    hw, y0, y1 = 8.0, 3.2, 11.0
    hd = (y1 - y0) / 2
    cy = (y0 + y1) / 2
    eave, apex = 4.9, 10.2
    parts.push((0.0, cy, 0.0))
    houses.plinth(parts, hw, -hd, hd, 0.4)
    houses.gable_walls(parts, "Plaster", hd, -hw, hw, 0.4, eave, apex, across_x=True)
    pitch = math.atan2(apex - eave, hd)
    reach = hd + 0.9
    slope = reach / math.cos(pitch)
    for side in (1, -1):
        cyy = side * reach / 2
        surface = apex + 0.25 - abs(cyy) * math.tan(pitch)
        main.box("Thatch", (2 * hw + 1.6, slope + 0.3, 0.6), (0.0, cyy, surface - 0.3), (-side * pitch, 0.0, 0.0), bevel=0.25 if parts.detailed else 0.0, segments=2)
    main.box("Thatch", (2 * hw + 1.2, 1.0, 0.6), (0.0, 0.0, apex + 0.3), bevel=0.25 if parts.detailed else 0.0, segments=2)
    parts.pop()
    for x in (-hw + 1.2, hw - 1.2):
        houses.chimney(parts, x, cy, apex - 2.0, apex + 1.6, 1.0, 2)
    if parts.detailed:
        timber_frame(parts, -hw, hw, y0, 0.4, eave, 10)
        for side in (1, -1):
            parts.push((side * hw, cy, 0.0), (0.0, 0.0, side * math.pi / 2))
            timber_frame(parts, -hd, hd, 0.0, 0.4, eave, 5)
            parts.pop()
        for x in (-5.6, -2.6, 2.6, 5.6):
            houses.window(parts, x, y0, 1.7, 1.1, 1.1, shutters=None, flowers=True, sill="Wood")
        for x in (-4.8, 0.0, 4.8):
            houses.window(parts, x, y0, 3.8, 1.0, 0.9, shutters=None, flowers=False, sill="Wood")
        houses.window(parts, -3.0, y1, 1.8, 1.0, 1.0, yaw=math.pi)
        houses.window(parts, 3.0, y1, 1.8, 1.0, 1.0, yaw=math.pi)
        houses.door(parts, 0.0, y0, 1.3, 2.2, "Door", steps=False)
        main.box("WoodDark", (2.4, 1.2, 0.12), (0.0, y0 - 0.6, 2.9), (0.25, 0, 0), bevel=0.03, segments=1)
        for side in (1, -1):
            main.box("WoodDark", (0.14, 0.14, 2.6), (side * 1.1, y0 - 1.1, 1.5), segments=1)
            main.sphere("LeavesLight", (0.32, 0.32, 0.26), (side * 1.6, y0 - 0.35, 2.55), subdivisions=2, bump=0.2, frequency=2.0, seed=side)
            for index in range(6):
                main.sphere("BlossomPink" if index % 2 else "BlossomWhite", (0.07, 0.07, 0.07), (side * 1.6 + math.cos(index) * 0.3, y0 - 0.35 + math.sin(index) * 0.2 - 0.12, 2.45 + (index % 3) * 0.08), subdivisions=1)
        main.cylinder("Metal", 0.12, 0.3, (1.6, y0 - 0.25, 2.35), segments=8)
        parts.glow.sphere(GLOW, (0.12, 0.12, 0.14), (1.6, y0 - 0.25, 2.3), subdivisions=1)
        main.box("WoodDark", (0.22, 0.22, 3.6), (-6.4, 0.7, 1.8), bevel=0.03, segments=1)
        main.box("WoodDark", (1.6, 0.14, 0.14), (-5.8, 0.7, 3.45))
        main.box("ShutterGreen", (1.2, 0.1, 0.95), (-5.6, 0.7, 2.85), bevel=0.03, segments=1)
        main.box("Trim", (1.34, 0.08, 1.09), (-5.6, 0.72, 2.85))
        main.sphere("LeavesDark", (0.34, 0.05, 0.34), (-5.6, 0.64, 2.85), subdivisions=1)
        for bx in (-4.6, 4.2):
            main.box("Wood", (1.8, 0.7, 0.07), (bx, 1.4, 0.75), segments=1)
            for side in (1, -1):
                main.box("Wood", (1.8, 0.28, 0.06), (bx, 1.4 + side * 0.62, 0.45), segments=1)
                main.beam("Wood", (bx - 0.7, 1.4 + side * 0.75, 0.0), (bx - 0.7, 1.4 - side * 0.2, 0.75), 0.08, 0.08)
                main.beam("Wood", (bx + 0.7, 1.4 + side * 0.75, 0.0), (bx + 0.7, 1.4 - side * 0.2, 0.75), 0.08, 0.08)
        houses.picket_fence(parts, -9.5, 9.5, 0.0, gap_x=0.0, gap=1.8)
    else:
        main.box("Glass", (12.0, 0.08, 1.0), (0.0, y0 - 0.04, 1.8))
        main.box("WoodDark", (2 * hw, 0.06, 0.25), (0.0, y0 - 0.04, eave - 0.2))
    return parts


LANDMARKS = {"Church": church, "Parade": parade, "Inn": inn}


def build_landmarks(output_dir, names=None):
    built = []
    for name in names or LANDMARKS:
        maker = LANDMARKS[name]
        built.extend(houses.finish([maker(False), maker(True)], output_dir, "Storybook%s.fbx" % name))
    return built
