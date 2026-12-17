"""Shared layout of the Storybook Earth local world: terrain height, roads, river, woods.

Everything is expressed in Unity world metres (x east, z north, home at the origin) and works on numpy
arrays, so the Blender mesh builders and the landscape texture generator read the same description.
"""
import numpy

MACRO_SIZE = 10000.0
VILLAGE_RADIUS = 280.0
ROAD_NORTH_EDGE = -10.25
ROAD_SOUTH_EDGE = -16.75
ROAD_CENTRE = -13.5
CROSS_ROAD_X = 72.0

RIVER_POINTS = [(-3200.0, 1250.0), (-2200.0, 880.0), (-1400.0, 690.0), (-700.0, 560.0), (-150.0, 610.0), (420.0, 700.0),
                (1100.0, 960.0), (1800.0, 1380.0), (2600.0, 1650.0), (3600.0, 1700.0)]
RIVER_HALF_WIDTH = 11.0

WOODS = [
    (-265.0, 215.0, 38.0), (-330.0, 95.0, 26.0), (215.0, 255.0, 42.0), (335.0, -115.0, 32.0), (-190.0, -250.0, 46.0),
    (150.0, -330.0, 34.0), (-420.0, -40.0, 30.0), (420.0, 330.0, 55.0), (-120.0, 420.0, 48.0), (560.0, -60.0, 40.0),
    (-560.0, 330.0, 60.0), (300.0, 520.0, 50.0), (-700.0, -260.0, 70.0), (760.0, 200.0, 65.0), (40.0, 880.0, 90.0),
]

FORESTS = [
    (1500.0, 2100.0, 520.0), (-1800.0, 1600.0, 600.0), (2300.0, 600.0, 420.0), (-2200.0, -700.0, 500.0),
    (900.0, -1700.0, 480.0), (-300.0, 2700.0, 560.0), (3000.0, 2800.0, 700.0), (-3000.0, 2600.0, 640.0),
]


def smoothstep(edge0, edge1, value):
    t = numpy.clip((value - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def hash_noise(ix, iy, seed):
    n = (ix.astype(numpy.int64) * 374761393 + iy.astype(numpy.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / float(0x1000000)


def value_noise(x, z, seed):
    ix = numpy.floor(x)
    iz = numpy.floor(z)
    fx = x - ix
    fz = z - iz
    fx = fx * fx * (3.0 - 2.0 * fx)
    fz = fz * fz * (3.0 - 2.0 * fz)
    a = hash_noise(ix, iz, seed)
    b = hash_noise(ix + 1, iz, seed)
    c = hash_noise(ix, iz + 1, seed)
    d = hash_noise(ix + 1, iz + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def fbm(x, z, octaves, seed):
    total = numpy.zeros_like(x, dtype=float)
    amplitude = 1.0
    norm = 0.0
    for octave in range(octaves):
        total = total + amplitude * value_noise(x * 2 ** octave, z * 2 ** octave, seed + octave * 17)
        norm += amplitude
        amplitude *= 0.5
    return total / norm


def road_z(x):
    x = numpy.asarray(x, dtype=float)
    east = smoothstep(120.0, 520.0, x)
    west = smoothstep(120.0, 560.0, -x)
    return ROAD_CENTRE + 85.0 * east - 60.0 * west


def lane_x(z):
    z = numpy.asarray(z, dtype=float)
    return CROSS_ROAD_X + 62.0 * smoothstep(80.0, 420.0, z) - 40.0 * smoothstep(520.0, 1000.0, z)


def river_distance(x, z):
    points = numpy.array(RIVER_POINTS)
    best = numpy.full(numpy.shape(x), 1e9)
    for index in range(len(points) - 1):
        ax, az = points[index]
        bx, bz = points[index + 1]
        dx, dz = bx - ax, bz - az
        t = numpy.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0.0, 1.0)
        distance = numpy.hypot(x - (ax + dx * t), z - (az + dz * t))
        best = numpy.minimum(best, distance)
    return best


def height(x, z):
    x = numpy.asarray(x, dtype=float)
    z = numpy.asarray(z, dtype=float)
    r = numpy.hypot(x, z)
    near = smoothstep(VILLAGE_RADIUS, 760.0, r)
    rolling = (fbm(x / 330.0 + 11.0, z / 330.0 + 3.0, 3, 5) - 0.5) * 12.0 * near
    theta = numpy.arctan2(z, x)
    openness = 0.5 + 0.5 * numpy.sin(theta + 0.9 + 2.2 * fbm(x / 2500.0, z / 2500.0, 2, 31))
    band = smoothstep(800.0, 2500.0, r) * (1.0 - smoothstep(3700.0, 5200.0, r))
    hills = fbm(x / 1150.0 + 40.0, z / 1150.0 + 9.0, 4, 77) ** 1.6 * 230.0 * band * (0.3 + 0.7 * openness)
    ground = rolling + hills
    channel = 1.0 - smoothstep(14.0, 260.0, river_distance(x, z))
    return ground * (1.0 - channel) + (-0.4) * channel
