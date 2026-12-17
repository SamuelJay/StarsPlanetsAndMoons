"""Street network, plots and landmarks of the Storybook Earth town.

The single source for the town: the Blender road builder, the town ground texture and the Unity placement file
(TownLayout.json, written by make_town_layout.py) all read it. Unity world metres, x east, z north, the home at
the origin with its front facing the High Street to the south. Building models have their origin at the middle of
the street frontage and face local -Z, so a plot is a frontage point plus the direction towards the street.
"""
import math

import numpy

import world_layout as world

KERB_WIDTH = 0.22
PAVING_WIDTH = 1.28
FRONTAGE_GAP = 0.45
TOWN_RADIUS = 300.0
GROUND_RADIUS = 318.0
GROUND_SIZE = 640.0
GARDEN_DEPTH = 32.0
MIN_GARDEN_DEPTH = 15.0

FOOTPRINTS = {
    "StorybookHouseA": (-7.1, 7.1, 13.1),
    "StorybookHouseB": (-4.0, 4.0, 12.8),
    "StorybookHouseC": (-8.1, 8.1, 13.0),
    "StorybookHouseD": (-9.8, 9.8, 12.7),
    "StorybookChurch": (-17.0, 17.0, 12.0),
    "StorybookParade": (-13.0, 13.0, 10.5),
    "StorybookInn": (-9.0, 9.0, 11.0),
    "StorybookHome": (-13.3, 13.3, 19.2),
}


def catmull_rom(points, samples_per_segment=24):
    padded = [points[0]] + list(points) + [points[-1]]
    result = []
    for index in range(1, len(padded) - 2):
        p0, p1, p2, p3 = (numpy.array(padded[index + offset], dtype=float) for offset in (-1, 0, 1, 2))
        for step in range(samples_per_segment):
            t = step / samples_per_segment
            result.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    result.append(numpy.array(points[-1], dtype=float))
    return numpy.array(result)


def resample(polyline, step):
    segment = numpy.hypot(*numpy.diff(polyline, axis=0).T)
    arc = numpy.concatenate([[0.0], numpy.cumsum(segment)])
    count = max(2, int(math.ceil(arc[-1] / step)) + 1)
    targets = numpy.linspace(0.0, arc[-1], count)
    return numpy.stack([numpy.interp(targets, arc, polyline[:, 0]), numpy.interp(targets, arc, polyline[:, 1])], axis=1), targets


class Street:
    def __init__(self, name, polyline, width, town_range=None, turning_circle=0.0, markings=False):
        self.name = name
        self.points, self.arc = resample(numpy.asarray(polyline, dtype=float), 1.0)
        self.width = width
        self.town_range = town_range if town_range is not None else (0.0, self.length + 1.0)
        self.turning_circle = turning_circle
        self.markings = markings

    @property
    def half(self):
        return self.width / 2.0

    @property
    def length(self):
        return float(self.arc[-1])

    @property
    def frontage(self):
        return self.half + KERB_WIDTH + PAVING_WIDTH + FRONTAGE_GAP

    def frame(self, s):
        s = min(max(s, 0.0), self.length)
        x = float(numpy.interp(s, self.arc, self.points[:, 0]))
        z = float(numpy.interp(s, self.arc, self.points[:, 1]))
        ahead = min(s + 1.0, self.length)
        behind = max(s - 1.0, 0.0)
        tx = float(numpy.interp(ahead, self.arc, self.points[:, 0]) - numpy.interp(behind, self.arc, self.points[:, 0]))
        tz = float(numpy.interp(ahead, self.arc, self.points[:, 1]) - numpy.interp(behind, self.arc, self.points[:, 1]))
        norm = math.hypot(tx, tz) or 1.0
        return (x, z), (tx / norm, tz / norm)

    def nearest_s(self, x, z):
        return float(self.arc[int(numpy.argmin(numpy.hypot(self.points[:, 0] - x, self.points[:, 1] - z)))])

    def in_town(self, s):
        return self.town_range[0] <= s <= self.town_range[1]

    def distance(self, x, z):
        x = numpy.asarray(x, dtype=float).reshape(-1)
        z = numpy.asarray(z, dtype=float).reshape(-1)
        result = numpy.full(x.shape, 1e9)
        for start in range(0, len(self.points), 512):
            chunk = self.points[start:start + 512]
            dx = chunk[:, 0][None, :] - x[:, None]
            dz = chunk[:, 1][None, :] - z[:, None]
            result = numpy.minimum(result, numpy.sqrt(dx * dx + dz * dz).min(axis=1))
        return result


def on_high_street(x):
    return (x, float(world.road_z(x)))


def on_church_lane(z):
    return (float(world.lane_x(z)), z)


def high_street():
    xs = numpy.arange(-2300.0, 2300.1, 4.0)
    street = Street("HighStreet", numpy.stack([xs, world.road_z(xs)], axis=1), 6.5, markings=True)
    street.town_range = (street.nearest_s(-205.0, world.road_z(-205.0)), street.nearest_s(205.0, world.road_z(205.0)))
    return street


def church_lane():
    zs = numpy.arange(world.ROAD_CENTRE, 1350.1, 4.0)
    street = Street("ChurchLane", numpy.stack([world.lane_x(zs), zs], axis=1), 6.5)
    street.town_range = (0.0, street.nearest_s(world.lane_x(134.0), 134.0))
    return street


CHURCH_STREET = [on_high_street(-40.0), (-40.0, 30.0), (-39.6, 80.0), (-39.0, 114.0)]
BACK_LANE = [on_high_street(-152.0), (-153.0, 24.0), (-147.0, 60.0), (-128.0, 92.0), (-100.0, 110.0), (-70.0, 116.0), (-39.0, 114.0), (-8.0, 118.0),
             (30.0, 119.0), on_church_lane(116.0)]
GREEN_LOOP = [on_high_street(-46.0), (-47.0, -45.0), (-45.0, -78.0), (-34.0, -103.0), (-10.0, -115.0), (16.0, -115.0), (37.0, -104.0), (47.0, -80.0),
              (48.0, -45.0), on_high_street(47.0)]
ORCHARD_CLOSE = [on_church_lane(52.0), (98.0, 49.0), (122.0, 55.0), (140.0, 66.0)]
MILL_LANE = [on_high_street(140.0), (141.0, -40.0), (149.0, -78.0), (170.0, -116.0), (204.0, -148.0), (262.0, -186.0), (340.0, -230.0), (430.0, -300.0),
             (520.0, -390.0)]

STREETS = [
    high_street(),
    church_lane(),
    Street("ChurchStreet", catmull_rom(CHURCH_STREET), 6.0),
    Street("BackLane", catmull_rom(BACK_LANE), 5.8),
    Street("GreenLoop", catmull_rom(GREEN_LOOP), 5.6),
    Street("OrchardClose", catmull_rom(ORCHARD_CLOSE), 5.6, turning_circle=8.5),
    Street("MillLane", catmull_rom(MILL_LANE), 6.0, town_range=(0.0, 95.0)),
]
STREET = {street.name: street for street in STREETS}

FOOTPATHS = [
    ("GreenWalk", [(-30.0, -18.8), (-26.0, -40.0), (-19.0, -52.0)], 1.8),
    ("GreenDiagonal", [(-19.0, -64.0), (-12.0, -86.0), (2.0, -104.0), (6.0, -110.5)], 1.8),
    ("PondWalk", [(30.0, -18.8), (34.0, -40.0), (36.0, -58.0), (33.0, -78.0), (22.0, -90.0), (6.0, -100.0)], 1.8),
    ("ChurchPath", [(-43.2, 44.0), (-52.0, 44.0), (-62.0, 42.0), (-71.0, 42.4), (-77.5, 43.4)], 2.0),
    ("FieldPath", [(-16.0, -116.0), (-26.0, -150.0), (-42.0, -200.0), (-70.0, -260.0), (-110.0, -320.0)], 1.5),
    ("WoodPath", [(14.0, 121.0), (18.0, 160.0), (8.0, 215.0), (-20.0, 280.0), (-60.0, 360.0), (-100.0, 410.0)], 1.5),
]


def plot_on(street_name, s, side, extra=0.0):
    street = STREET[street_name]
    (x, z), (tx, tz) = street.frame(s)
    left = (-tz, tx)
    offset = street.frontage + extra
    px, pz = x + left[0] * side * offset, z + left[1] * side * offset
    to_street = (-left[0] * side, -left[1] * side)
    yaw = math.degrees(math.atan2(-to_street[0], -to_street[1]))
    return px, pz, yaw


def near(street_name, x, z):
    return STREET[street_name].nearest_s(x, z)


def high(x):
    return STREET["HighStreet"].nearest_s(*on_high_street(x))


def church_lane_at(z):
    return STREET["ChurchLane"].nearest_s(*on_church_lane(z))


# (prefab, street, arc position, side, lit at night, scale, yaw jitter in degrees)
HOUSE_PLOTS = [
    # High Street, north side (the home is at x = 0).
    ("StorybookHouseD", "HighStreet", high(-24.0), 1, True, 1.0, 0.0),
    ("StorybookHouseCAlt", "HighStreet", high(-90.0), 1, True, 1.0, -2.0),
    ("StorybookHouseAAlt", "HighStreet", high(-112.0), 1, False, 0.95, 3.0),
    ("StorybookHouseB", "HighStreet", high(-131.0), 1, True, 1.0, 0.0),
    ("StorybookHouseD", "HighStreet", high(-176.0), 1, True, 0.97, 1.5),
    ("StorybookHouseA", "HighStreet", high(-196.0), 1, False, 1.0, -1.0),
    ("StorybookHouseC", "HighStreet", high(26.0), 1, True, 1.0, -1.0),
    ("StorybookHouseAAlt", "HighStreet", high(47.0), 1, True, 0.97, 2.0),
    ("StorybookHouseB", "HighStreet", high(61.0), 1, False, 1.0, 0.0),
    ("StorybookHouseA", "HighStreet", high(94.0), 1, True, 0.96, 3.0),
    ("StorybookHouseBAlt", "HighStreet", high(110.0), 1, True, 1.0, -1.0),
    ("StorybookHouseC", "HighStreet", high(128.0), 1, True, 1.0, 1.0),
    ("StorybookHouseDAlt", "HighStreet", high(152.0), 1, False, 0.97, -2.0),
    ("StorybookHouseB", "HighStreet", high(172.0), 1, True, 1.0, 0.0),
    ("StorybookHouseAAlt", "HighStreet", high(192.0), 1, True, 1.0, 1.0),
    # High Street, south side.
    ("StorybookHouseA", "HighStreet", high(-62.0), -1, True, 0.95, -3.0),
    ("StorybookHouseB", "HighStreet", high(-79.0), -1, True, 1.0, 1.0),
    ("StorybookHouseC", "HighStreet", high(-97.0), -1, False, 1.0, 2.0),
    ("StorybookHouseD", "HighStreet", high(-118.0), -1, True, 1.0, 1.0),
    ("StorybookHouseBAlt", "HighStreet", high(-136.0), -1, True, 1.0, -2.0),
    ("StorybookHouseAAlt", "HighStreet", high(-172.0), -1, True, 0.97, 1.0),
    ("StorybookHouseCAlt", "HighStreet", high(-192.0), -1, False, 1.0, 0.0),
    ("StorybookHouseC", "HighStreet", high(63.0), -1, True, 1.0, 2.0),
    ("StorybookHouseA", "HighStreet", high(84.0), -1, True, 1.0, 2.0),
    ("StorybookHouseB", "HighStreet", high(100.0), -1, False, 1.0, -2.0),
    ("StorybookHouseDAlt", "HighStreet", high(119.0), -1, True, 0.96, 1.0),
    ("StorybookHouseAAlt", "HighStreet", high(160.0), -1, True, 1.0, -1.0),
    ("StorybookHouseB", "HighStreet", high(176.0), -1, True, 1.0, 1.0),
    ("StorybookHouseD", "HighStreet", high(194.0), -1, False, 0.97, 0.0),
    # Church Lane (travelling north: +1 is the west side).
    ("StorybookHouseBAlt", "ChurchLane", church_lane_at(14.0), -1, True, 1.0, 0.0),
    ("StorybookHouseCAlt", "ChurchLane", church_lane_at(84.0), -1, True, 1.0, 1.0),
    ("StorybookHouseD", "ChurchLane", church_lane_at(104.0), -1, True, 0.96, -1.0),
    ("StorybookHouseDAlt", "ChurchLane", church_lane_at(24.0), 1, True, 1.0, 0.0),
    ("StorybookHouseB", "ChurchLane", church_lane_at(52.0), 1, False, 1.0, 1.0),
    ("StorybookHouseA", "ChurchLane", church_lane_at(76.0), 1, True, 1.0, 2.0),
    ("StorybookHouseAAlt", "ChurchLane", church_lane_at(98.0), 1, False, 1.0, -2.0),
    # Church Street, east side, facing the churchyard.
    ("StorybookHouseB", "ChurchStreet", near("ChurchStreet", -40.0, 20.0), -1, True, 1.0, 1.0),
    ("StorybookHouseA", "ChurchStreet", near("ChurchStreet", -40.0, 40.0), -1, True, 0.95, -1.0),
    # Back Lane, outer side of the crescent and the north side of its eastern stretch.
    ("StorybookHouseDAlt", "BackLane", near("BackLane", -153.0, 14.0), 1, True, 1.0, 0.0),
    ("StorybookHouseB", "BackLane", near("BackLane", -152.0, 36.0), 1, True, 1.0, -2.0),
    ("StorybookHouseA", "BackLane", near("BackLane", -146.0, 58.0), 1, False, 0.97, 1.0),
    ("StorybookHouseCAlt", "BackLane", near("BackLane", -134.0, 84.0), 1, True, 1.0, 0.0),
    ("StorybookHouseD", "BackLane", near("BackLane", -112.0, 104.0), 1, True, 1.0, 2.0),
    ("StorybookHouseBAlt", "BackLane", near("BackLane", -86.0, 115.0), 1, True, 1.0, -1.0),
    ("StorybookHouseA", "BackLane", near("BackLane", -66.0, 116.0), 1, True, 0.96, 0.0),
    ("StorybookHouseC", "BackLane", near("BackLane", -22.0, 117.0), 1, True, 1.0, 0.0),
    ("StorybookHouseAAlt", "BackLane", near("BackLane", -2.0, 118.0), 1, True, 1.0, 2.0),
    ("StorybookHouseD", "BackLane", near("BackLane", 20.0, 119.0), 1, False, 0.97, -1.0),
    ("StorybookHouseBAlt", "BackLane", near("BackLane", 40.0, 119.0), 1, True, 1.0, 1.0),
    ("StorybookHouseB", "BackLane", near("BackLane", -153.0, 26.0), -1, True, 1.0, 1.0),
    ("StorybookHouseAAlt", "BackLane", near("BackLane", -150.0, 48.0), -1, True, 1.0, -1.0),
    ("StorybookHouseC", "BackLane", near("BackLane", -140.0, 72.0), -1, False, 1.0, 2.0),
    ("StorybookHouseB", "BackLane", near("BackLane", 4.0, 118.0), -1, True, 1.0, 0.0),
    ("StorybookHouseDAlt", "BackLane", near("BackLane", 26.0, 119.0), -1, True, 0.97, 0.0),
    # Green Loop, facing the green from the west and east.
    ("StorybookHouseC", "GreenLoop", near("GreenLoop", -47.0, -44.0), -1, True, 1.0, 0.0),
    ("StorybookHouseBAlt", "GreenLoop", near("GreenLoop", -46.0, -58.0), -1, True, 1.0, 1.0),
    ("StorybookHouseD", "GreenLoop", near("GreenLoop", -42.0, -82.0), -1, True, 0.97, -1.0),
    ("StorybookHouseAAlt", "GreenLoop", near("GreenLoop", 46.0, -84.0), -1, True, 1.0, 1.0),
    ("StorybookHouseB", "GreenLoop", near("GreenLoop", 48.0, -62.0), -1, False, 1.0, -1.0),
    ("StorybookHouseCAlt", "GreenLoop", near("GreenLoop", 48.0, -45.0), -1, True, 1.0, 0.0),
    # Orchard Close around its turning circle.
    ("StorybookHouseA", "OrchardClose", 12.0, 1, True, 1.0, 0.0),
    ("StorybookHouseDAlt", "OrchardClose", 39.0, 1, True, 1.0, -1.0),
    ("StorybookHouseB", "OrchardClose", 61.0, 1, False, 1.0, 1.0),
    ("StorybookHouseC", "OrchardClose", 22.0, -1, True, 1.0, 2.0),
    ("StorybookHouseAAlt", "OrchardClose", 44.0, -1, True, 0.97, -2.0),
    ("StorybookHouseBAlt", "OrchardClose", 62.0, -1, True, 1.0, 0.0),
    # Mill Lane.
    ("StorybookHouseD", "MillLane", 38.0, -1, True, 1.0, 1.0),
    ("StorybookHouseA", "MillLane", 60.0, -1, True, 0.96, -1.0),
    ("StorybookHouseCAlt", "MillLane", 82.0, -1, False, 1.0, 0.0),
    ("StorybookHouseB", "MillLane", 30.0, 1, True, 1.0, 2.0),
    ("StorybookHouseDAlt", "MillLane", 56.0, 1, True, 1.0, -1.0),
]

LANDMARK_PLOTS = [
    ("StorybookParade", "HighStreet", high(-60.0), 1, True, 1.0, 0.0),
    ("StorybookInn", "GreenLoop", near("GreenLoop", 3.0, -116.0), -1, True, 1.0, 0.0),
]

HOME = {"position": (0.0, -9.7), "yaw": 0.0}
CHURCH = {"prefab": "StorybookChurch", "position": (-74.0, 48.0), "yaw": 0.0}
CHURCHYARD = [(-100.0, 26.0), (-45.0, 26.0), (-45.0, 84.0), (-62.0, 92.0), (-100.0, 88.0)]
GREEN = [(-40.0, -20.0), (40.0, -20.0), (41.0, -48.0), (40.0, -82.0), (32.0, -98.0), (14.0, -108.0), (-10.0, -108.0), (-30.0, -98.0), (-39.0, -78.0),
         (-40.0, -48.0)]
ALLOTMENTS = [(-24.0, 52.0), (30.0, 52.0), (30.0, 96.0), (-24.0, 96.0)]
POND = {"centre": (22.0, -64.0), "radii": (9.5, 6.5), "angle": 20.0}
BANDSTAND = {"position": (-20.0, -58.0), "yaw": 0.0}
PLAYGROUND = {"position": (-24.0, -90.0), "yaw": 30.0}
MEMORIAL = {"position": (-28.0, -27.0), "yaw": 0.0}
TELEPHONE_BOX = {"position": (-50.5, -19.6), "yaw": 0.0}

OPEN_SPACES = [GREEN, CHURCHYARD, ALLOTMENTS]


def local_to_world(x, z, yaw, lx, lz):
    angle = math.radians(yaw)
    return x + lx * math.cos(angle) + lz * math.sin(angle), z - lx * math.sin(angle) + lz * math.cos(angle)


def footprint_corners(prefab, x, z, yaw, scale, depth=None):
    left, right, deep = FOOTPRINTS[prefab.replace("Alt", "")]
    deep = deep if depth is None else depth
    return [local_to_world(x, z, yaw, lx * scale, lz * scale) for lx, lz in ((left, 0.0), (right, 0.0), (right, deep), (left, deep))]


def point_in_polygon(x, z, polygon):
    inside = False
    count = len(polygon)
    for index in range(count):
        ax, az = polygon[index]
        bx, bz = polygon[(index + 1) % count]
        if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
            inside = not inside
    return inside


def plot_polygon(plot, depth, margin=0.0):
    left, right, _ = FOOTPRINTS[plot["prefab"].replace("Alt", "")]
    left, right = left * plot["scale"] - margin, right * plot["scale"] + margin
    return [local_to_world(plot["x"], plot["z"], plot["yaw"], lx, lz) for lx, lz in ((left, -margin), (right, -margin), (right, depth + margin), (left, depth + margin))]


def body_depth(plot):
    return FOOTPRINTS[plot["prefab"].replace("Alt", "")][2] * plot["scale"]


def garden_is_clear(plot, depth, others):
    left, right, deep = FOOTPRINTS[plot["prefab"].replace("Alt", "")]
    left, right, deep = left * plot["scale"] - 0.6, right * plot["scale"] + 0.6, deep * plot["scale"]
    samples = [(lx, lz) for lx in (left, (left + right) / 2, right) for lz in (deep + (depth - deep) * step / 3.0 for step in range(1, 4))]
    for lx, lz in samples:
        bx, bz = local_to_world(plot["x"], plot["z"], plot["yaw"], lx, lz)
        if any(point_in_polygon(bx, bz, space) for space in OPEN_SPACES):
            return False
        for street in STREETS:
            if street.name == plot["street"] and lz < 25.0:
                continue
            if street.distance(bx, bz)[0] < street.half + KERB_WIDTH + PAVING_WIDTH + 1.0:
                return False
        for other in others:
            if other is plot:
                continue
            if point_in_polygon(bx, bz, plot_polygon(other, body_depth(other), 1.5)):
                return False
            if "garden" in other and point_in_polygon(bx, bz, plot_polygon(other, other["garden"], 0.6)):
                return False
    return True


def garden_depth(plot, others):
    depth = GARDEN_DEPTH
    while depth > MIN_GARDEN_DEPTH and not garden_is_clear(plot, depth, others):
        depth -= 1.0
    return depth


def placed_plots():
    placed = []
    for prefab, street, s, side, lit, scale, jitter in HOUSE_PLOTS + LANDMARK_PLOTS:
        x, z, yaw = plot_on(street, s, side)
        placed.append({"prefab": prefab, "street": street, "x": x, "z": z, "yaw": yaw + jitter, "scale": scale, "lit": lit})
    for plot in placed:
        plot["garden"] = garden_depth(plot, placed)
    return placed


CAMERA_CORRIDOR = (-12.0, 12.0, -150.0, -5.0)


def in_camera_corridor(x, z, margin=0.0):
    left, right, south, north = CAMERA_CORRIDOR
    return left - margin <= x <= right + margin and south <= z <= north


def street_clearance(x, z, ignore=None):
    nearest = 1e9
    for street in STREETS:
        if street is ignore:
            continue
        nearest = min(nearest, float(street.distance(x, z)[0]) - street.half)
    return nearest


def lamp_posts(spacing=32.0):
    posts = []
    for street in STREETS:
        start, end = max(street.town_range[0], 0.0), min(street.town_range[1], street.length)
        side = 1
        s = start + 10.0
        while s < end - 6.0:
            (x, z), (tx, tz) = street.frame(s)
            offset = street.half + KERB_WIDTH + 0.4
            px, pz = x - tz * side * offset, z + tx * side * offset
            clear = street_clearance(px, pz, ignore=street) > 3.0 and not in_camera_corridor(px, pz, 2.0)
            clear = clear and math.hypot(px - HOME["position"][0], pz - HOME["position"][1] - 4.0) > 16.0
            clear = clear and all(math.hypot(px - qx, pz - qz) > 12.0 for qx, qz, _ in posts)
            if clear:
                yaw = math.degrees(math.atan2(-tz * side, tx * side))
                posts.append((px, pz, yaw))
                side = -side
            s += spacing / 2.0 if not clear else spacing
    return posts


def plot_hash(x, z, salt):
    value = math.sin(x * 12.9898 + z * 78.233 + salt * 37.719) * 43758.5453
    return value - math.floor(value)


def garden_trees(plots):
    trees = []
    choices = ["StorybookOak", "StorybookOakBlossom", "StorybookOak", "StorybookPoplar", "StorybookFir", "StorybookOakBlossom"]
    for plot in plots:
        if plot["prefab"] in ("StorybookParade", "StorybookInn") or plot["garden"] < 20.0:
            continue
        if plot_hash(plot["x"], plot["z"], 1) > 0.62:
            continue
        left, right, deep = FOOTPRINTS[plot["prefab"].replace("Alt", "")]
        side = left + 2.5 if plot_hash(plot["x"], plot["z"], 2) < 0.5 else right - 2.5
        depth = deep + (plot["garden"] - deep) * (0.6 + 0.3 * plot_hash(plot["x"], plot["z"], 3))
        x, z = local_to_world(plot["x"], plot["z"], plot["yaw"], side, depth)
        if in_camera_corridor(x, z, 4.0) or street_clearance(x, z) < 5.0:
            continue
        prefab = choices[int(plot_hash(plot["x"], plot["z"], 4) * len(choices))]
        trees.append((prefab, x, z, 0.8 + 0.35 * plot_hash(plot["x"], plot["z"], 5), plot_hash(plot["x"], plot["z"], 6) * 360.0))
    return trees


PUBLIC_TREES = [
    ("StorybookOak", -34.0, -40.0, 1.25), ("StorybookOak", -35.0, -70.0, 1.15), ("StorybookOakBlossom", -27.0, -100.0, 1.0),
    ("StorybookOak", 35.0, -36.0, 1.2), ("StorybookOakBlossom", 30.0, -86.0, 1.05), ("StorybookOak", 22.0, -102.0, 1.1),
    ("StorybookPoplar", 37.0, -52.0, 0.9), ("StorybookOakBlossom", -16.0, -30.0, 0.85), ("StorybookOakBlossom", 16.0, -28.0, 0.85),
    ("StorybookOakBlossom", 27.0, -44.0, 0.9), ("StorybookOak", -37.0, -88.0, 1.05), ("StorybookPoplar", -37.0, -31.0, 0.85),
    ("StorybookOak", 21.0, -52.0, 0.8),
    ("StorybookFir", -96.0, 32.0, 0.75), ("StorybookFir", -96.0, 82.0, 0.8), ("StorybookFir", -52.0, 80.0, 0.7),
    ("StorybookFir", -50.0, 30.0, 0.65), ("StorybookOak", -88.0, 72.0, 1.2),
    ("StorybookPoplar", 26.0, 56.0, 1.0), ("StorybookPoplar", 26.0, 76.0, 0.95), ("StorybookOak", -20.0, 92.0, 1.0),
    ("StorybookOakBlossom", 128.0, 70.0, 0.9), ("StorybookOak", 152.0, -98.0, 1.15), ("StorybookOak", 168.0, -70.0, 1.0),
    ("StorybookPoplar", 120.0, -24.0, 0.95), ("StorybookOak", -170.0, 96.0, 1.2), ("StorybookOak", -182.0, 40.0, 1.1),
    ("StorybookOakBlossom", -60.0, -118.0, 1.0), ("StorybookOak", 66.0, -118.0, 1.15), ("StorybookFir", -208.0, -24.0, 0.9),
    ("StorybookOak", 212.0, 22.0, 1.2), ("StorybookOak", 60.0, 140.0, 1.25), ("StorybookFir", -60.0, 150.0, 1.0),
]


def town_trees(plots):
    trees = [(prefab, x, z, scale, plot_hash(x, z, 7) * 360.0) for prefab, x, z, scale in PUBLIC_TREES]
    return trees + garden_trees(plots)


def parked(street_name, s, side, prefab):
    street = STREET[street_name]
    (x, z), (tx, tz) = street.frame(s)
    offset = street.half - 1.15
    px, pz = x - tz * side * offset, z + tx * side * offset
    heading = math.degrees(math.atan2(tx, tz)) if side > 0 else math.degrees(math.atan2(-tx, -tz))
    return (prefab, px, pz, heading)


def town_cars():
    return [
        parked("HighStreet", high(-66.0), 1, "StorybookParkedCarBlue"),
        parked("HighStreet", high(-50.0), -1, "StorybookParkedCar"),
        parked("HighStreet", high(120.0), 1, "StorybookParkedCar"),
        parked("ChurchStreet", near("ChurchStreet", -40.0, 60.0), -1, "StorybookParkedCarBlue"),
        parked("BackLane", near("BackLane", -100.0, 110.0), 1, "StorybookParkedCar"),
        parked("GreenLoop", near("GreenLoop", 44.0, -96.0), 1, "StorybookParkedCarBlue"),
        parked("OrchardClose", 30.0, -1, "StorybookParkedCar"),
        parked("MillLane", 40.0, 1, "StorybookParkedCarBlue"),
    ]
