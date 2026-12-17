"""Roads, footpaths and street furniture of the Storybook Earth town, built from town_layout.

Builder coordinates are Unity world coordinates with Unity z written as Blender y and height as Blender z, as in
environment_landscape. Kerbs and pavements stop where they would cross another street's carriageway, so junctions
need no special cases. Props are merged per area into a few meshes (one renderer each) instead of many objects.
"""
import math

import numpy

import build_local_models as local
import environment_landscape as land
import kit
import town_layout as town
import world_layout as world

LANE_WIDTH = 5.6
ASPHALT_TOP = 0.03
SIDE_ASPHALT_TOP = 0.028
KERB_TOP = 0.17
PAVING_TOP = 0.10
PATH_TOP = 0.05
PAINT_TOP = 0.05
TAPER = 15.0
TOWN_STEP = 1.0
LANE_STEP = 10.0
GLOW = "GlowWarm"
POOL = "LampPool"
POOL_RADIUS = 6.5


def base_height(x, z, bridge):
    return land.surface_base(x, z, bridge)


def lift(x, z, in_town):
    return 0.0 if in_town else land.lane_lift(x, z)


def lateral(street, values):
    normals = []
    for s in values:
        _, (tx, tz) = street.frame(s)
        normals.append((-tz, tx))
    return normals


def flip_towards(faces, direction):
    for face in faces:
        dot = face.normal.x * direction[0] + face.normal.y * direction[1] + face.normal.z * direction[2]
        if dot < 0:
            face.normal_flip()


def ribbon(builder, material, points, normals, offset_a, offset_b, top_a, top_b, heights, facing=None):
    grid = []
    for (x, z), (nx, nz), base in zip(points, normals, heights):
        grid.append([(x + nx * offset_a, z + nz * offset_a, base + top_a), (x + nx * offset_b, z + nz * offset_b, base + top_b)])
    faces = builder.surface(material, grid)
    if facing is None:
        flip_towards(faces, (0.0, 0.0, 1.0))
    else:
        for face, row in zip(faces, range(len(faces))):
            nx, nz = normals[min(row, len(normals) - 1)]
            flip_towards([face], (nx * facing, nz * facing, 0.0))
    return faces


def sample_range(start, stop, step):
    values = list(numpy.arange(start, stop, step))
    values.append(stop)
    return [float(value) for value in values]


def carriageway(builder, street, bridge):
    town_start, town_end = street.town_range
    town_start, town_end = max(town_start, 0.0), min(town_end, street.length)
    top = ASPHALT_TOP if street.markings else SIDE_ASPHALT_TOP
    values = sample_range(town_start, town_end, TOWN_STEP)
    points = [street.frame(s)[0] for s in values]
    normals = lateral(street, values)
    heights = [base_height(x, z, bridge) for x, z in points]
    widths = []
    for s in values:
        half = street.half
        if town_start > 0.0 and s < town_start + TAPER:
            t = float(world.smoothstep(town_start + TAPER, town_start, s))
            half = half * (1 - t) + LANE_WIDTH / 2 * t
        if town_end < street.length and s > town_end - TAPER:
            t = float(world.smoothstep(town_end - TAPER, town_end, s))
            half = half * (1 - t) + LANE_WIDTH / 2 * t
        widths.append(half)
    grid = [[(x - nx * w, z - nz * w, h + top), (x + nx * w, z + nz * w, h + top)] for (x, z), (nx, nz), h, w in zip(points, normals, heights, widths)]
    flip_towards(builder.surface("Asphalt", grid), (0.0, 0.0, 1.0))
    for lane_start, lane_end in ((0.0, town_start), (town_end, street.length)):
        if lane_end - lane_start < 1.0:
            continue
        values = sample_range(lane_start, lane_end, LANE_STEP)
        values = sorted(set(values + dense_bridge_values(street, lane_start, lane_end, bridge)))
        points = [street.frame(s)[0] for s in values]
        normals = lateral(street, values)
        heights = [base_height(x, z, bridge) + lift(x, z, False) for x, z in points]
        ribbon(builder, "Lane", points, normals, -LANE_WIDTH / 2, LANE_WIDTH / 2, ASPHALT_TOP, ASPHALT_TOP, heights)


def dense_bridge_values(street, start, stop, bridge):
    bridge_x, bridge_z, _ = bridge
    values = []
    for s in sample_range(start, stop, 2.0):
        (x, z), _ = street.frame(s)
        if math.hypot(x - bridge_x, z - bridge_z) < 60.0:
            values.append(s)
    return values


def blocked(street, x, z, margin_self=0.0):
    for other in town.STREETS:
        if other is street:
            continue
        if other.distance(x, z)[0] < other.half - 0.05:
            return True
    for other in town.STREETS:
        if other.turning_circle > 0.0:
            cx, cz = other.points[-1]
            if math.hypot(x - cx, z - cz) < other.turning_circle - 0.05 and not (other is street and margin_self < 0):
                return True
    return False


def runs(flags):
    current = []
    for index, flag in enumerate(flags):
        if flag:
            current.append(index)
        elif current:
            yield current
            current = []
    if current:
        yield current


def edges(builder, street, bridge):
    town_start, town_end = street.town_range
    start = max(town_start, 0.0) + (TAPER if town_start > 0.0 else 0.0)
    end = min(town_end, street.length) - (TAPER if town_end < street.length else 0.0)
    values = sample_range(start, end, TOWN_STEP)
    points = [street.frame(s)[0] for s in values]
    normals = lateral(street, values)
    heights = [base_height(x, z, bridge) for x, z in points]
    half = street.half
    kerb_out = half + town.KERB_WIDTH
    paving_out = kerb_out + town.PAVING_WIDTH
    end_circle = street.turning_circle
    for side in (1, -1):
        flags = []
        for s, (x, z), (nx, nz) in zip(values, points, normals):
            px, pz = x + nx * side * (half + 0.05), z + nz * side * (half + 0.05)
            inside_own_circle = end_circle > 0.0 and math.hypot(px - street.points[-1][0], pz - street.points[-1][1]) < end_circle + 0.05
            flags.append(not inside_own_circle and not blocked(street, px, pz))
        for run in runs(flags):
            if len(run) < 2:
                continue
            pts = [points[index] for index in run]
            nrm = [(normals[index][0] * side, normals[index][1] * side) for index in run]
            hts = [heights[index] for index in run]
            top = ASPHALT_TOP if street.markings else SIDE_ASPHALT_TOP
            ribbon(builder, "Kerb", pts, nrm, half, kerb_out, KERB_TOP, KERB_TOP, hts)
            ribbon(builder, "Kerb", pts, nrm, half, half, top, KERB_TOP, hts, facing=-1)
            ribbon(builder, "Paving", pts, nrm, kerb_out, paving_out, PAVING_TOP, PAVING_TOP, hts)
            ribbon(builder, "Paving", pts, nrm, paving_out, paving_out, -0.05, PAVING_TOP, hts, facing=1)


def turning_circle(builder, street, bridge):
    radius = street.turning_circle
    cx, cz = (float(value) for value in street.points[-1])
    base = base_height(cx, cz, bridge)
    segments = 40
    angles = [index / segments * math.tau for index in range(segments + 1)]
    ring = [(cx + math.cos(a) * radius, cz + math.sin(a) * radius) for a in angles]
    centre = builder.bm.verts.new((cx, cz, base + SIDE_ASPHALT_TOP))
    before = set(builder.bm.faces)
    outer = [builder.bm.verts.new((x, z, base + SIDE_ASPHALT_TOP)) for x, z in ring[:-1]]
    for index in range(segments):
        builder.bm.faces.new((centre, outer[index], outer[(index + 1) % segments]))
    flip_towards(builder.place(before, "Asphalt", (0, 0, 0), (0, 0, 0)), (0.0, 0.0, 1.0))
    flags = [street.distance(x, z)[0] > street.half + 0.05 for x, z in ring]
    normals = [(math.cos(a), math.sin(a)) for a in angles]
    for run in runs(flags):
        if len(run) < 2:
            continue
        pts = [(cx, cz)] * len(run)
        nrm = [normals[index] for index in run]
        hts = [base] * len(run)
        ribbon(builder, "Kerb", pts, nrm, radius, radius + town.KERB_WIDTH, KERB_TOP, KERB_TOP, hts)
        ribbon(builder, "Kerb", pts, nrm, radius, radius, SIDE_ASPHALT_TOP, KERB_TOP, hts, facing=-1)
        outer_radius = radius + town.KERB_WIDTH + town.PAVING_WIDTH
        ribbon(builder, "Paving", pts, nrm, radius + town.KERB_WIDTH, outer_radius, PAVING_TOP, PAVING_TOP, hts)
        ribbon(builder, "Paving", pts, nrm, outer_radius, outer_radius, -0.05, PAVING_TOP, hts, facing=1)


def footpath(builder, name, control, width, bridge):
    polyline, _ = town.resample(town.catmull_rom(control), TOWN_STEP)
    flags = []
    for x, z in polyline:
        clear = all(street.distance(x, z)[0] > street.half + town.KERB_WIDTH + town.PAVING_WIDTH - 0.1 for street in town.STREETS)
        flags.append(clear)
    tangents = numpy.gradient(polyline, axis=0)
    for run in runs(flags):
        if len(run) < 2:
            continue
        pts = [tuple(polyline[index]) for index in run]
        nrm = []
        for index in run:
            tx, tz = tangents[index]
            norm = math.hypot(tx, tz) or 1.0
            nrm.append((-tz / norm, tx / norm))
        hts = []
        for x, z in pts:
            in_town = math.hypot(x, z) < town.TOWN_RADIUS - 60.0
            hts.append(base_height(x, z, bridge) + lift(x, z, in_town))
        ribbon(builder, "Lane", pts, nrm, -width / 2, width / 2, PATH_TOP, PATH_TOP, hts)


def junction_points(street):
    found = []
    for end_s in (0.0, street.length):
        (x, z), (tx, tz) = street.frame(end_s)
        for other in town.STREETS:
            if other is street:
                continue
            if other.distance(x, z)[0] < 1.0:
                inward = 1.0 if end_s == 0.0 else -1.0
                found.append((end_s, inward, other))
    return found


def markings(builder):
    high = town.STREET["HighStreet"]
    mouths = [street for street in town.STREETS if street is not high]
    start, end = high.town_range
    for s in sample_range(start + TAPER, end - TAPER, 8.0):
        (x, z), (tx, tz) = high.frame(s)
        if any(other.distance(x, z)[0] < other.half + 2.5 for other in mouths):
            continue
        builder.box("RoadPaint", (3.5, 0.18, 0.02), (x, z, PAINT_TOP), (0.0, 0.0, math.atan2(tz, tx)), bevel=0.0)
    for street in town.STREETS:
        for end_s, inward, other in junction_points(street):
            s = end_s + inward * (other.half + 0.9)
            (x, z), (tx, tz) = street.frame(s)
            nx, nz = -tz, tx
            angle = math.atan2(tz, tx)
            for row in (0.0, 0.45):
                rx, rz = x + tx * inward * row, z + tz * inward * row
                offset = -street.half + 0.35
                while offset < street.half - 0.3:
                    builder.box("RoadPaint", (0.12, 0.5, 0.02), (rx + nx * offset, rz + nz * offset, PAINT_TOP), (0.0, 0.0, angle), bevel=0.0)
                    offset += 0.9


def build_roads(output_dir):
    bridge = land.bridge_site()
    builder = kit.MeshBuilder("TownRoads")
    for street in town.STREETS:
        carriageway(builder, street, bridge)
        edges(builder, street, bridge)
        if street.turning_circle > 0.0:
            turning_circle(builder, street, bridge)
    for name, control, width in town.FOOTPATHS:
        footpath(builder, name, control, width, bridge)
    markings(builder)
    objects = [builder.finish()]
    local.export(objects, output_dir, "StorybookRoads.fbx")
    return objects


CHUNK = 80.0
POND_WATER_TOP = 0.06
TEXTURED_PROPS = ("Hedge", "Flint", "Water")
HEDGE_PROFILE = [(-0.5, 0.0), (-0.5, 0.85), (0.0, 1.38), (0.5, 0.85), (0.5, 0.0)]


class Props:
    def __init__(self):
        self.chunks = {}
        self.glow = kit.MeshBuilder("TownNightGlow")
        self.pools = kit.MeshBuilder("TownNightPools")
        self.rng = kit.seeded(301)

    def at(self, kind, x, z):
        key = (kind, int(math.floor((x + 320.0) / CHUNK)), int(math.floor((z + 320.0) / CHUNK)))
        if key not in self.chunks:
            self.chunks[key] = kit.MeshBuilder("Town%s_%d_%d" % key)
        return self.chunks[key]

    def objects(self):
        result = [builder.finish(far=True, keep=TEXTURED_PROPS) for _, builder in sorted(self.chunks.items())]
        result.append(self.glow.finish())
        result.append(self.pools.finish())
        return result


def placed(builder, x, z, yaw, maker, *arguments):
    builder.push((x, z, 0.0), (0.0, 0.0, -math.radians(yaw)))
    maker(builder, *arguments)
    builder.pop()


def lamp_post(builder, glow):
    builder.box("Kerb", (0.42, 0.42, 0.3), (0.0, 0.0, 0.15), bevel=0.04, segments=1)
    builder.cylinder("Metal", 0.08, 4.4, (0.0, 0.0, 2.4), segments=8, radius_top=0.055)
    builder.cylinder("Metal", 0.13, 0.5, (0.0, 0.0, 0.55), segments=8)
    builder.beam("Metal", (0.0, 0.0, 4.35), (0.0, -0.9, 4.55), 0.06, 0.06)
    builder.box("Metal", (0.36, 0.36, 0.08), (0.0, -0.95, 4.42), segments=1)
    builder.box("Glass", (0.3, 0.3, 0.42), (0.0, -0.95, 4.2), segments=1)
    builder.cylinder("Metal", 0.27, 0.22, (0.0, -0.95, 4.55), segments=4, radius_top=0.04, rotation=(0.0, 0.0, math.pi / 4))
    glow.box(GLOW, (0.33, 0.33, 0.45), (0.0, -0.95, 4.2), segments=1)


def bench(builder):
    for slat in range(3):
        builder.box("Wood", (1.8, 0.13, 0.05), (0.0, -0.17 + slat * 0.16, 0.45), segments=1)
    for slat in range(2):
        builder.box("Wood", (1.8, 0.05, 0.12), (0.0, 0.23, 0.62 + slat * 0.18), (0.2, 0.0, 0.0), segments=1)
    for side in (1, -1):
        builder.box("Metal", (0.06, 0.5, 0.06), (side * 0.75, 0.0, 0.42), segments=1)
        builder.box("Metal", (0.06, 0.06, 0.44), (side * 0.75, -0.2, 0.22), segments=1)
        builder.box("Metal", (0.06, 0.06, 0.85), (side * 0.75, 0.22, 0.42), (0.2, 0.0, 0.0), segments=1)


def litter_bin(builder):
    builder.cylinder("ShutterGreen", 0.24, 0.8, (0.0, 0.0, 0.4), segments=10)
    builder.cylinder("Metal", 0.26, 0.06, (0.0, 0.0, 0.82), segments=10)


def bandstand(builder):
    builder.cylinder("Stone", 4.2, 0.6, (0.0, 0.0, 0.3), segments=8, rotation=(0.0, 0.0, math.pi / 8))
    builder.cylinder("Paving", 4.0, 0.06, (0.0, 0.0, 0.62), segments=8, rotation=(0.0, 0.0, math.pi / 8))
    for side in range(8):
        angle = side / 8.0 * math.tau
        x, y = math.cos(angle) * 3.7, math.sin(angle) * 3.7
        builder.cylinder("Trim", 0.1, 2.9, (x, y, 2.05), segments=6)
        following = (side + 1) / 8.0 * math.tau
        nx, ny = math.cos(following) * 3.7, math.sin(following) * 3.7
        if side != 6:
            builder.beam("Trim", (x, y, 1.45), (nx, ny, 1.45), 0.07, 0.05)
            builder.beam("Trim", (x, y, 0.95), (nx, ny, 0.95), 0.05, 0.05)
        builder.beam("Trim", (x, y, 3.45), (nx, ny, 3.45), 0.16, 0.08)
    builder.cylinder("ShutterGreen", 4.6, 2.6, (0.0, 0.0, 4.8), segments=8, radius_top=0.12, rotation=(0.0, 0.0, math.pi / 8))
    builder.cylinder("Trim", 4.62, 0.18, (0.0, 0.0, 3.55), segments=8, rotation=(0.0, 0.0, math.pi / 8))
    builder.cylinder("Metal", 0.06, 1.0, (0.0, 0.0, 6.4), segments=6)
    builder.sphere("BlossomYellow", (0.16, 0.16, 0.16), (0.0, 0.0, 6.95), subdivisions=1)
    for step in range(2):
        builder.box("Stone", (2.0, 0.45, 0.2 + step * 0.2), (0.0, -4.35 + step * 0.4, 0.1 + step * 0.1), (0.0, 0.0, math.pi * 6 / 8 - math.pi / 2 + math.pi), segments=1)


def memorial(builder):
    for step, (size, height) in enumerate(((3.2, 0.3), (2.4, 0.3), (1.6, 0.3))):
        builder.box("Stone", (size, size, height), (0.0, 0.0, 0.15 + step * 0.3), bevel=0.03, segments=1)
    builder.box("Stone", (0.9, 0.9, 1.2), (0.0, 0.0, 1.5), bevel=0.04, segments=1)
    builder.box("Stone", (0.4, 0.4, 3.6), (0.0, 0.0, 3.9), bevel=0.03, segments=1)
    builder.box("Stone", (1.5, 0.4, 0.4), (0.0, 0.0, 4.9), bevel=0.03, segments=1)
    for index in range(10):
        angle = index / 10.0 * math.tau
        builder.sphere("Apple", (0.09, 0.09, 0.09), (math.cos(angle) * 0.32, -0.47, 1.6 + math.sin(angle) * 0.32), subdivisions=1)
        builder.sphere("LeavesDark", (0.07, 0.07, 0.07), (math.cos(angle + 0.3) * 0.36, -0.46, 1.6 + math.sin(angle + 0.3) * 0.36), subdivisions=1)


def telephone_box(builder, glow):
    builder.box("MailboxRed", (1.1, 1.1, 0.15), (0.0, 0.0, 0.08), segments=1)
    for sx in (1, -1):
        for sy in (1, -1):
            builder.box("MailboxRed", (0.12, 0.12, 2.5), (sx * 0.47, sy * 0.47, 1.4), segments=1)
    for side in range(4):
        angle = side * math.pi / 2
        builder.push((0.0, 0.0, 0.0), (0.0, 0.0, angle))
        builder.box("Glass", (0.82, 0.04, 1.9), (0.0, -0.46, 1.35), segments=1)
        for row in range(1, 6):
            builder.box("MailboxRed", (0.82, 0.05, 0.05), (0.0, -0.48, 0.4 + row * 0.32), segments=1)
        builder.box("MailboxRed", (0.05, 0.05, 1.9), (0.0, -0.48, 1.35), segments=1)
        builder.box("MailboxRed", (0.96, 0.08, 0.6), (0.0, -0.47, 0.3), segments=1)
        builder.box("Plaster", (0.7, 0.06, 0.16), (0.0, -0.5, 2.48), segments=1)
        builder.pop()
    builder.box("MailboxRed", (1.2, 1.2, 0.22), (0.0, 0.0, 2.75), bevel=0.06, segments=1)
    builder.cylinder("MailboxRed", 0.7, 0.28, (0.0, 0.0, 3.0), segments=4, radius_top=0.3, rotation=(0.0, 0.0, math.pi / 4))
    glow.box(GLOW, (0.7, 0.7, 0.12), (0.0, 0.0, 2.55))
    for side in range(4):
        angle = side * math.pi / 2
        glow.push((0.0, 0.0, 0.0), (0.0, 0.0, angle))
        glow.box(GLOW, (0.66, 0.02, 0.14), (0.0, -0.53, 2.48))
        glow.pop()


def bus_shelter(builder):
    builder.box("Paving", (3.6, 1.8, 0.06), (0.0, 0.2, 0.03), segments=1)
    for x in (-1.6, 1.6):
        for y in (-0.3, 0.8):
            builder.box("WoodDark", (0.12, 0.12, 2.3), (x, y, 1.15), segments=1)
    builder.box("Glass", (3.2, 0.04, 1.6), (0.0, 0.8, 1.2), segments=1)
    for x in (-1.6, 1.6):
        builder.box("Glass", (0.04, 1.0, 1.6), (x, 0.25, 1.2), segments=1)
    builder.box("RoofSlate", (3.8, 1.8, 0.12), (0.0, 0.25, 2.38), (0.08, 0.0, 0.0), bevel=0.03, segments=1)
    builder.box("Wood", (2.6, 0.35, 0.06), (0.0, 0.6, 0.5), segments=1)
    builder.cylinder("Metal", 0.04, 2.7, (2.2, -0.4, 1.35), segments=6)
    builder.cylinder("DoorMustard", 0.28, 0.05, (2.2, -0.4, 2.55), rotation=(math.pi / 2, 0.0, 0.0), segments=16)


def notice_board(builder):
    for x in (-0.6, 0.6):
        builder.box("WoodDark", (0.1, 0.1, 1.9), (x, 0.0, 0.95), segments=1)
    builder.box("WoodDark", (1.3, 0.08, 0.9), (0.0, 0.0, 1.35), segments=1)
    builder.box("Plaster", (1.1, 0.04, 0.7), (0.0, -0.05, 1.35), segments=1)
    builder.box("RoofSlate", (1.5, 0.4, 0.08), (0.0, 0.0, 1.9), segments=1)


def village_sign(builder):
    builder.box("WoodDark", (0.14, 0.14, 3.2), (0.0, 0.0, 1.6), segments=1)
    builder.box("Trim", (1.3, 0.08, 0.8), (0.0, 0.0, 2.6), bevel=0.03, segments=1)
    builder.box("ShutterGreen", (1.1, 0.1, 0.6), (0.0, 0.0, 2.6), segments=1)
    builder.box("BlossomYellow", (0.5, 0.11, 0.25), (0.0, 0.0, 2.65), segments=1)
    builder.box("Stone", (0.8, 0.8, 0.4), (0.0, 0.0, 0.2), bevel=0.04, segments=1)


def swings(builder):
    for x in (-1.6, 1.6):
        builder.beam("Metal", (x, -0.9, 0.0), (x, 0.0, 2.3), 0.08, 0.08)
        builder.beam("Metal", (x, 0.9, 0.0), (x, 0.0, 2.3), 0.08, 0.08)
    builder.box("DoorBlue", (3.4, 0.1, 0.1), (0.0, 0.0, 2.3), segments=1)
    for x in (-0.7, 0.7):
        for side in (-0.22, 0.22):
            builder.box("Metal", (0.02, 0.02, 1.8), (x + side, 0.0, 1.4), segments=1)
        builder.box("MailboxRed", (0.5, 0.2, 0.05), (x, 0.0, 0.5), segments=1)


def slide(builder):
    builder.box("Metal", (0.6, 0.6, 0.06), (0.0, 1.0, 1.6), segments=1)
    for x in (-0.28, 0.28):
        builder.box("Metal", (0.05, 0.05, 1.6), (x, 1.28, 0.8), segments=1)
        builder.box("Metal", (0.05, 0.05, 1.6), (x, 0.72, 0.8), segments=1)
        builder.beam("Metal", (x, 1.3, 0.0), (x, 1.5, 1.6), 0.05, 0.05)
    for rung in range(5):
        builder.box("Metal", (0.56, 0.04, 0.04), (0.0, 1.32 + rung * 0.04, 0.3 + rung * 0.3), segments=1)
    builder.beam("DoorMustard", (0.0, 0.7, 1.62), (0.0, -1.6, 0.1), 0.06, 0.55)
    for x in (-0.3, 0.3):
        builder.beam("DoorMustard", (x, 0.7, 1.8), (x, -1.6, 0.28), 0.18, 0.05)


def roundabout(builder):
    builder.cylinder("Metal", 0.12, 0.4, (0.0, 0.0, 0.2), segments=8)
    builder.cylinder("DoorBlue", 1.1, 0.1, (0.0, 0.0, 0.42), segments=16)
    for side in range(4):
        angle = side * math.pi / 2
        builder.beam("BlossomYellow", (math.cos(angle) * 0.95, math.sin(angle) * 0.95, 0.45), (math.cos(angle) * 0.2, math.sin(angle) * 0.2, 1.1), 0.05, 0.05)
    builder.cylinder("BlossomYellow", 0.22, 0.1, (0.0, 0.0, 1.1), segments=8)


def playground(builder):
    builder.cylinder("Brick", 7.5, 0.04, (0.0, 0.0, 0.02), segments=24)
    placed(builder, -3.0, 1.5, 0.0, swings)
    placed(builder, 3.2, 1.0, -30.0, slide)
    placed(builder, 0.5, -3.5, 0.0, roundabout)
    builder.box("Wood", (1.6, 1.6, 0.3), (-3.5, -3.2, 0.15), segments=1)
    builder.box("BlossomYellow", (1.4, 1.4, 0.05), (-3.5, -3.2, 0.3), segments=1)
    for angle in range(0, 360, 40):
        x, y = math.cos(math.radians(angle)) * 7.9, math.sin(math.radians(angle)) * 7.9
        builder.box("ShutterGreen", (0.08, 0.08, 1.0), (x, y, 0.5), segments=1)
    ring = [(math.cos(math.radians(angle)) * 7.9, math.sin(math.radians(angle)) * 7.9) for angle in range(0, 361, 10)]
    for (ax, ay), (bx, by) in zip(ring[:-1], ring[1:]):
        if ay < -7.0 and abs(ax) < 1.6:
            continue
        builder.beam("ShutterGreen", (ax, ay, 0.9), (bx, by, 0.9), 0.05, 0.05)
        builder.beam("ShutterGreen", (ax, ay, 0.45), (bx, by, 0.45), 0.04, 0.04)


def shed(builder, width=2.4, depth=1.8, colour="Wood"):
    builder.box(colour, (width, depth, 2.0), (0.0, 0.0, 1.0), bevel=0.03, segments=1)
    builder.prism("RoofSlate", [(-width / 2 - 0.2, 1.95), (width / 2 + 0.2, 1.95), (0.0, 2.6)], -depth / 2 - 0.15, depth / 2 + 0.15)
    builder.box("WoodDark", (0.8, 0.05, 1.7), (0.4, -depth / 2 - 0.01, 0.9), segments=1)
    builder.box("Glass", (0.6, 0.05, 0.45), (-0.6, -depth / 2 - 0.01, 1.4), segments=1)


def greenhouse(builder):
    builder.box("Brick", (3.0, 2.0, 0.4), (0.0, 0.0, 0.2), segments=1)
    builder.box("Glass", (2.9, 1.9, 1.4), (0.0, 0.0, 1.1), segments=1)
    builder.prism("Glass", [(-1.0, 1.8), (1.0, 1.8), (0.0, 2.5)], -1.45, 1.45, rotation=(0.0, 0.0, math.pi / 2))
    for x in (-1.45, -0.5, 0.5, 1.45):
        builder.box("Trim", (0.05, 2.0, 0.05), (x, 0.0, 1.82), segments=1)
        builder.box("Trim", (0.05, 0.05, 1.4), (x, -0.97, 1.1), segments=1)
    builder.box("Trim", (3.0, 0.06, 0.06), (0.0, 0.0, 2.5), segments=1)


def bean_row(builder, length=4.0):
    count = int(length / 0.6)
    for index in range(count):
        x = -length / 2 + index * 0.6
        builder.beam("Wood", (x, -0.3, 0.0), (x, 0.0, 1.9), 0.03, 0.03)
        builder.beam("Wood", (x, 0.3, 0.0), (x, 0.0, 1.9), 0.03, 0.03)
        builder.sphere("LeavesLight", (0.22, 0.22, 0.5), (x, 0.0, 1.0), subdivisions=1)
    builder.box("Wood", (length, 0.04, 0.04), (-0.3, 0.0, 1.85), segments=1)


def washing_line(builder):
    for x in (-3.0, 3.0):
        builder.box("Wood", (0.08, 0.08, 2.0), (x, 0.0, 1.0), segments=1)
    builder.box("Plaster", (6.0, 0.02, 0.02), (0.0, 0.0, 1.9), segments=1)
    colours = ["BlossomWhite", "DoorBlue", "BlossomPink", "BlossomYellow", "BlossomWhite"]
    for index, colour in enumerate(colours):
        builder.box(colour, (0.6, 0.02, 0.55 + (index % 2) * 0.2), (-2.2 + index * 1.1, 0.0, 1.6 - (index % 2) * 0.1), segments=1)


def gravestone(builder, kind):
    if kind == 0:
        builder.box("Stone", (0.6, 0.14, 0.8), (0.0, 0.0, 0.4), bevel=0.03, segments=1)
        builder.cylinder("Stone", 0.3, 0.14, (0.0, 0.0, 0.8), rotation=(math.pi / 2, 0.0, 0.0), segments=10)
    elif kind == 1:
        builder.box("Stone", (0.5, 0.12, 1.0), (0.0, 0.0, 0.5), bevel=0.02, segments=1)
        builder.box("Stone", (0.12, 0.12, 0.9), (0.0, 0.0, 1.3), segments=1)
        builder.box("Stone", (0.55, 0.12, 0.12), (0.0, 0.0, 1.45), segments=1)
    else:
        builder.box("Stone", (0.7, 1.6, 0.35), (0.0, 0.8, 0.18), bevel=0.04, segments=1)
        builder.box("Stone", (0.7, 0.12, 0.6), (0.0, 0.0, 0.3), bevel=0.02, segments=1)


def lychgate(builder):
    for x in (-1.6, 1.6):
        for y in (-1.0, 1.0):
            builder.box("WoodDark", (0.2, 0.2, 2.4), (x, y, 1.2), segments=1)
    builder.box("WoodDark", (3.6, 0.2, 0.2), (0.0, -1.0, 2.4), segments=1)
    builder.box("WoodDark", (3.6, 0.2, 0.2), (0.0, 1.0, 2.4), segments=1)
    for side in (1, -1):
        builder.box("Roof", (4.2, 1.8, 0.14), (0.0, side * 0.8, 2.95), (-side * 0.6, 0.0, 0.0), bevel=0.03, segments=1)
    builder.box("Roof", (4.2, 0.3, 0.25), (0.0, 0.0, 3.5), bevel=0.05, segments=1)


def duck(builder):
    builder.sphere("BlossomWhite", (0.22, 0.14, 0.12), (0.0, 0.0, 0.08), subdivisions=1)
    builder.sphere("BlossomWhite", (0.08, 0.08, 0.08), (0.18, 0.0, 0.22), subdivisions=1)
    builder.box("DoorMustard", (0.09, 0.04, 0.03), (0.28, 0.0, 0.21), segments=1)


def ellipse_points(centre, radii, angle, segments=36, grow=0.0):
    cx, cz = centre
    rx, rz = radii[0] + grow, radii[1] + grow
    turn = math.radians(angle)
    points = []
    for index in range(segments):
        t = index / segments * math.tau
        wobble = 1.0 + 0.06 * math.sin(t * 3.0 + 0.7) + 0.04 * math.sin(t * 5.0 + 2.1)
        ex, ez = math.cos(t) * rx * wobble, math.sin(t) * rz * wobble
        points.append((cx + ex * math.cos(turn) - ez * math.sin(turn), cz + ex * math.sin(turn) + ez * math.cos(turn)))
    return points


def pond(props):
    cx, cz = town.POND["centre"]
    builder = props.at("Props", cx, cz)
    water = ellipse_points(town.POND["centre"], town.POND["radii"], town.POND["angle"])
    before = set(builder.bm.faces)
    centre = builder.bm.verts.new((cx, cz, POND_WATER_TOP))
    ring = [builder.bm.verts.new((x, z, POND_WATER_TOP)) for x, z in water]
    for index in range(len(ring)):
        builder.bm.faces.new((centre, ring[index], ring[(index + 1) % len(ring)]))
    flip_towards(builder.place(before, "Water", (0, 0, 0), (0, 0, 0)), (0.0, 0.0, 1.0))
    edge = ellipse_points(town.POND["centre"], town.POND["radii"], town.POND["angle"], segments=48, grow=0.35)
    for index, (x, z) in enumerate(edge):
        if index % 9 in (4, 5):
            continue
        builder.sphere("Stone", (0.45, 0.35, 0.2), (x, z, 0.06), subdivisions=1, bump=0.2, frequency=3.0, seed=index)
    reeds = ellipse_points(town.POND["centre"], town.POND["radii"], town.POND["angle"], segments=60, grow=-0.3)
    for index, (x, z) in enumerate(reeds):
        if index % 12 > 4:
            continue
        for blade in range(3):
            ox, oz = props.rng.random() * 0.5 - 0.25, props.rng.random() * 0.5 - 0.25
            builder.cylinder("LeavesDark", 0.05, 1.2 + props.rng.random() * 0.4, (x + ox, z + oz, 0.6), segments=4, radius_top=0.005)
        builder.cylinder("WoodDark", 0.05, 0.3, (x, z, 1.25), segments=5)
    for index in range(7):
        angle = props.rng.random() * math.tau
        distance = props.rng.random() * 0.6
        x = cx + math.cos(angle) * town.POND["radii"][0] * distance
        z = cz + math.sin(angle) * town.POND["radii"][1] * distance
        builder.cylinder("Leaves", 0.45, 0.02, (x, z, 0.03), segments=8)
    for index, (x, z, yaw) in enumerate(((cx - 3.0, cz + 1.0, 40.0), (cx - 1.8, cz + 1.6, 70.0), (cx + 2.5, cz - 2.0, 200.0))):
        placed(builder, x, z, yaw, duck)


def building_rectangles(plots):
    rectangles = []
    for plot in plots:
        left, right, deep = town.FOOTPRINTS[plot["prefab"].replace("Alt", "")]
        rectangles.append((plot, left * plot["scale"] - 0.3, right * plot["scale"] + 0.3, deep * plot["scale"] * 0.95))
    church = town.CHURCH["position"]
    rectangles.append(({"x": church[0], "z": church[1], "yaw": town.CHURCH["yaw"]}, -17.5, 17.5, 12.5))
    home = town.HOME["position"]
    rectangles.append(({"x": home[0], "z": home[1] - 9.7, "yaw": 0.0}, -13.8, 13.8, 19.8))
    return rectangles


def inside_rectangle(x, z, rectangle):
    plot, left, right, deep = rectangle
    angle = math.radians(plot["yaw"])
    dx, dz = x - plot["x"], z - plot["z"]
    local_x = dx * math.cos(angle) - dz * math.sin(angle)
    local_z = dx * math.sin(angle) + dz * math.cos(angle)
    return left <= local_x <= right and -0.5 <= local_z <= deep


def boundary_clear(x, z, rectangles, own=None):
    if any(rectangle[0] is not own and inside_rectangle(x, z, rectangle) for rectangle in rectangles):
        return False
    if any(town.point_in_polygon(x, z, space) for space in town.OPEN_SPACES):
        return False
    return town.street_clearance(x, z) > town.KERB_WIDTH + town.PAVING_WIDTH + 0.3


def hedge_strip(builder, points, rng):
    rows = []
    for index, (x, z) in enumerate(points):
        before = points[max(index - 1, 0)]
        after = points[min(index + 1, len(points) - 1)]
        tx, tz = after[0] - before[0], after[1] - before[1]
        norm = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / norm, tx / norm
        swell = 1.0 + 0.12 * math.sin(x * 0.9 + z * 0.7) + 0.08 * math.sin(x * 2.3 - z * 1.9)
        rows.append([(x + nx * across * swell, z + nz * across * swell, height * swell) for across, height in HEDGE_PROFILE])
    faces = builder.surface("Hedge", rows)
    middle = len(HEDGE_PROFILE) // 2
    for face in faces:
        centre = face.calc_center_median()
        row = min(range(len(points)), key=lambda index: (points[index][0] - centre.x) ** 2 + (points[index][1] - centre.y) ** 2)
        x, z = points[row]
        outward = (centre.x - x, centre.y - z, centre.z - HEDGE_PROFILE[middle][1] * 0.45)
        flip_towards([face], outward)
    for count in range(int(len(points) / 6)):
        index = int(rng.random() * len(points))
        x, z = points[index]
        builder.sphere(["BlossomWhite", "BlossomPink", "BlossomYellow"][count % 3], (0.08, 0.08, 0.08), (x + rng.random() * 0.6 - 0.3, z + rng.random() * 0.6 - 0.3, 1.0 + rng.random() * 0.35), subdivisions=0)


def fence_strip(builder, points):
    for side in (1, -1):
        rows = []
        for index, (x, z) in enumerate(points):
            before = points[max(index - 1, 0)]
            after = points[min(index + 1, len(points) - 1)]
            tx, tz = after[0] - before[0], after[1] - before[1]
            norm = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / norm * 0.025 * side, tx / norm * 0.025 * side
            rows.append([(x + nx, z + nz, 0.05), (x + nx, z + nz, 1.0)])
        faces = builder.surface("Wood", rows)
        for face, index in zip(faces, range(len(faces))):
            x, z = points[index]
            after = points[min(index + 1, len(points) - 1)]
            tx, tz = after[0] - x, after[1] - z
            flip_towards([face], (-tz * side, tx * side, 0.0))
    travelled = 0.0
    for index, (x, z) in enumerate(points):
        if index > 0:
            travelled += math.hypot(x - points[index - 1][0], z - points[index - 1][1])
        if index == 0 or travelled >= 2.4 or index == len(points) - 1:
            builder.box("Wood", (0.12, 0.12, 1.15), (x, z, 0.57), segments=1)
            travelled = 0.0


def line_runs(start, end, step, clear):
    length = math.hypot(end[0] - start[0], end[1] - start[1])
    count = max(1, int(math.ceil(length / step)))
    points = [(start[0] + (end[0] - start[0]) * index / count, start[1] + (end[1] - start[1]) * index / count) for index in range(count + 1)]
    flags = [clear(x, z) for x, z in points]
    return [[points[index] for index in run] for run in runs(flags) if len(run) >= 2]


def garden(props, plot, rectangles, extras):
    left, right, deep = town.FOOTPRINTS[plot["prefab"].replace("Alt", "")]
    left, right, deep = left * plot["scale"], right * plot["scale"], deep * plot["scale"]
    depth = plot["garden"]
    own = next(rectangle[0] for rectangle in rectangles if rectangle[0] is plot)

    def world(lx, lz):
        return town.local_to_world(plot["x"], plot["z"], plot["yaw"], lx, lz)

    def clear(x, z):
        return boundary_clear(x, z, rectangles, own)

    lines = [(world(left - 0.6, 0.6), world(left - 0.6, depth), town.plot_hash(plot["x"], plot["z"], 11) < 0.65),
             (world(right + 0.6, 0.6), world(right + 0.6, depth), town.plot_hash(plot["x"], plot["z"], 15) < 0.65),
             (world(left - 0.6, depth), world(right + 0.6, depth), True)]
    for start, end, hedge in lines:
        for run in line_runs(start, end, 2.0 if hedge else 2.4, clear):
            builder = props.at("Bounds", *run[len(run) // 2])
            if hedge:
                hedge_strip(builder, run, props.rng)
            else:
                fence_strip(builder, run)
    if not extras or depth < 18.0:
        return
    choice = town.plot_hash(plot["x"], plot["z"], 12)
    corner = 1.0 if town.plot_hash(plot["x"], plot["z"], 13) < 0.5 else -1.0
    edge = right if corner > 0 else left
    if choice < 0.45:
        x, z = world(edge - corner * 2.2, depth - 2.0)
        if clear(x, z):
            placed(props.at("Props", x, z), x, z, plot["yaw"] + 180.0, shed, 2.4, 1.8, "Wood" if choice < 0.3 else "ShutterGreen")
    elif choice < 0.6:
        x, z = world(edge - corner * 2.5, depth - 2.4)
        if clear(x, z):
            placed(props.at("Props", x, z), x, z, plot["yaw"], greenhouse)
    if town.plot_hash(plot["x"], plot["z"], 14) < 0.3:
        x, z = world(-corner * (right - left) * 0.15, deep + 4.5)
        if clear(x, z):
            placed(props.at("Props", x, z), x, z, plot["yaw"], washing_line)


def churchyard(props, rectangles):
    polygon = town.CHURCHYARD
    gate = (-45.0, 44.0)
    for index in range(len(polygon)):
        ax, az = polygon[index]
        bx, bz = polygon[(index + 1) % len(polygon)]
        length = math.hypot(bx - ax, bz - az)
        angle = math.atan2(bz - az, bx - ax)
        pieces = [(0.0, length)]
        along = ((gate[0] - ax) * (bx - ax) + (gate[1] - az) * (bz - az)) / length
        across = abs((gate[0] - ax) * (bz - az) - (gate[1] - az) * (bx - ax)) / length
        if across < 1.0 and 0.0 < along < length:
            pieces = [(0.0, along - 2.0), (along + 2.0, length)]
        for start, end in pieces:
            if end - start < 0.5:
                continue
            mid = (start + end) / 2.0
            cx, cz = ax + math.cos(angle) * mid, az + math.sin(angle) * mid
            builder = props.at("Bounds", cx, cz)
            builder.box("Flint", (end - start, 0.55, 1.05), (cx, cz, 0.52), (0.0, 0.0, angle), segments=1)
            builder.box("Stone", (end - start + 0.1, 0.7, 0.16), (cx, cz, 1.1), (0.0, 0.0, angle), bevel=0.04, segments=1)
    placed(props.at("Props", *gate), gate[0], gate[1], 0.0, lychgate)
    paths = [town.resample(town.catmull_rom(control), 1.0)[0] for name, control, width in town.FOOTPATHS if name == "ChurchPath"]
    kind = 0
    for z in numpy.arange(29.0, 90.0, 3.2):
        for x in numpy.arange(-97.0, -48.0, 2.6):
            jx = x + props.rng.random() * 0.8 - 0.4
            jz = z + props.rng.random() * 0.6 - 0.3
            if not town.point_in_polygon(jx, jz, polygon) or props.rng.random() < 0.25:
                continue
            if any(inside_rectangle(jx, jz, (plot, left - 2.5, right + 2.5, deep + 2.5)) for plot, left, right, deep in rectangles if plot.get("x") == town.CHURCH["position"][0]):
                continue
            if any(numpy.min(numpy.hypot(path[:, 0] - jx, path[:, 1] - jz)) < 2.2 for path in paths):
                continue
            if any(math.hypot(jx - tx, jz - tz) < 3.0 for prefab, tx, tz, scale in town.PUBLIC_TREES):
                continue
            kind = (kind + 1 + int(props.rng.random() * 2)) % 3
            placed(props.at("Props", jx, jz), jx, jz, 180.0 + props.rng.random() * 8.0 - 4.0, gravestone, kind)


def allotments(props):
    left, south = town.ALLOTMENTS[0]
    right, north = town.ALLOTMENTS[2]
    builder = props.at("Props", (left + right) / 2, (south + north) / 2)
    bounds = props.at("Bounds", (left + right) / 2, (south + north) / 2)
    corners = [(left, south), (right, south), (right, north), (left, north)]
    for index in range(4):
        ax, az = corners[index]
        bx, bz = corners[(index + 1) % 4]
        length = math.hypot(bx - ax, bz - az)
        count = int(length / 3.0)
        for post in range(count + 1):
            t = post / count
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            if index == 3 and abs(pz - (south + north) / 2) < 2.0:
                continue
            bounds.box("Wood", (0.1, 0.1, 1.2), (px, pz, 0.6), segments=1)
        angle = math.atan2(bz - az, bx - ax)
        for height in (0.5, 1.0):
            bounds.box("Metal", (length, 0.02, 0.02), ((ax + bx) / 2, (az + bz) / 2, height), (0.0, 0.0, angle), segments=1)
    rng = props.rng
    for column, x in enumerate(numpy.arange(left + 4.0, right - 3.0, 7.0)):
        for row, z in enumerate(numpy.arange(south + 5.5, north - 4.0, 11.0)):
            pick = (column * 3 + row * 5) % 7
            if pick in (0, 4):
                placed(builder, x + 2.0, z + 3.5, 180.0 if row % 2 else 0.0, shed, 2.0, 1.6, ["Wood", "ShutterGreen", "DoorBlue"][column % 3])
            elif pick == 2:
                placed(builder, x, z + 3.0, 90.0, greenhouse)
            if pick in (1, 3, 5, 6):
                placed(builder, x - 0.5, z - 1.0, 90.0 if pick % 2 else 0.0, bean_row, 4.0 if pick % 2 else 3.0)
            if pick in (2, 5):
                builder.cylinder("ShutterGreen", 0.35, 0.95, (x - 2.5, z + 3.8, 0.48), segments=10)
            if rng.random() < 0.4:
                builder.box("WoodDark", (1.0, 1.0, 0.7), (x + 2.6, z - 3.8, 0.35), segments=1)


def green_furniture(props):
    position = town.BANDSTAND["position"]
    placed(props.at("Props", *position), position[0], position[1], town.BANDSTAND["yaw"], bandstand)
    position = town.MEMORIAL["position"]
    placed(props.at("Props", *position), position[0], position[1], town.MEMORIAL["yaw"], memorial)
    position = town.PLAYGROUND["position"]
    placed(props.at("Props", *position), position[0], position[1], town.PLAYGROUND["yaw"], playground)
    position = town.TELEPHONE_BOX["position"]
    builder = props.at("Props", *position)
    builder.push((position[0], position[1], 0.0), (0.0, 0.0, -math.radians(town.TELEPHONE_BOX["yaw"])))
    props.glow.push((position[0], position[1], 0.0), (0.0, 0.0, -math.radians(town.TELEPHONE_BOX["yaw"])))
    telephone_box(builder, props.glow)
    builder.pop()
    props.glow.pop()
    placed(props.at("Props", -31.5, -22.5), -31.5, -22.5, 0.0, notice_board)
    for x, z, yaw in BENCHES:
        placed(props.at("Props", x, z), x, z, yaw, bench)
        bx, bz = town.local_to_world(x, z, yaw, 1.4, 0.0)
        placed(props.at("Props", bx, bz), bx, bz, yaw, litter_bin)
    for x, z, yaw in SIGNS:
        placed(props.at("Props", x, z), x, z, yaw, village_sign)
    placed(props.at("Props", 76.0, -8.6), 76.0, -8.6, 180.0, bus_shelter)


BENCHES = [
    (-24.0, -24.5, 180.0), (24.0, -24.5, 180.0), (-34.0, -55.0, 270.0), (35.0, -66.0, 90.0), (14.0, -100.0, 20.0),
    (-12.0, -104.0, 340.0), (16.0, -71.0, 110.0), (-14.0, -58.0, 270.0), (-60.0, 36.0, 0.0), (-88.0, 40.0, 0.0),
]
SIGNS = [(-208.0, -18.5, 90.0), (206.0, -8.6, 270.0), (78.0, 137.0, 0.0), (180.0, -130.0, 230.0)]


def lamps(props):
    for x, z, yaw in town.lamp_posts():
        builder = props.at("Props", x, z)
        builder.push((x, z, 0.0), (0.0, 0.0, -math.radians(yaw)))
        props.glow.push((x, z, 0.0), (0.0, 0.0, -math.radians(yaw)))
        lamp_post(builder, props.glow)
        builder.pop()
        props.glow.pop()
        props.pools.push((x, z, 0.0), (0.0, 0.0, -math.radians(yaw)))
        props.pools.decal(POOL, (0.0, -1.6), POOL_RADIUS, 0.2)
        props.pools.pop()


def build_props(output_dir):
    props = Props()
    plots = town.placed_plots()
    rectangles = building_rectangles(plots)
    for plot in plots:
        if plot["prefab"] in ("StorybookParade", "StorybookInn"):
            continue
        garden(props, plot, rectangles, extras=True)
    churchyard(props, rectangles)
    allotments(props)
    green_furniture(props)
    pond(props)
    lamps(props)
    objects = props.objects()
    local.export(objects, output_dir, "StorybookTownProps.fbx")
    return objects


def far_car(name, paint):
    builder = kit.MeshBuilder(name)
    builder.box(paint, (2.0, 4.3, 0.72), (0.0, 0.0, 0.72), bevel=0.18, segments=1)
    builder.box("CarGlass", (1.72, 2.3, 0.56), (0.0, -0.15, 1.34), bevel=0.12, segments=1)
    builder.box(paint, (1.6, 2.1, 0.08), (0.0, -0.15, 1.64), bevel=0.03, segments=1)
    for x in (-0.9, 0.9):
        for y in (-1.35, 1.35):
            builder.cylinder("Tyre", 0.34, 0.26, (x, y, 0.34), (0.0, math.pi / 2, 0.0), segments=8)
    for x in (-0.65, 0.65):
        builder.box("Headlight", (0.32, 0.06, 0.16), (x, 2.16, 0.86), segments=1)
        builder.box("TailLight", (0.32, 0.06, 0.16), (x, -2.16, 0.86), segments=1)
    return builder


def build_far_cars(output_dir):
    objects = [far_car("CarFar", "CarPaint").finish(far=True), far_car("CarFar_Blue", "CarPaintBlue").finish(far=True)]
    local.export(objects, output_dir, "StorybookCarFar.fbx")
    return objects
