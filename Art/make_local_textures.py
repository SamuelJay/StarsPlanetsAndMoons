"""Generates the tileable painterly textures for the Storybook Earth local-environment materials.

Usage: python make_local_textures.py <output_dir> [name ...]
Writes <Name>_Albedo.jpg for every material and <Name>_Normal.png for the relief materials.
Every texture is seamless so world-scale UVs can tile it.
"""
import sys
from pathlib import Path

import numpy
from PIL import Image

SIZE = 1024
NORMAL_SIZE = 512


def smooth(values):
    return values * values * (3.0 - 2.0 * values)


def value_noise(cells_x, cells_y, rng, size=SIZE):
    grid = rng.random((cells_y, cells_x))
    ys = numpy.linspace(0, cells_y, size, endpoint=False)
    xs = numpy.linspace(0, cells_x, size, endpoint=False)
    y0 = numpy.floor(ys).astype(int)
    x0 = numpy.floor(xs).astype(int)
    fy = smooth(ys - y0)[:, None]
    fx = smooth(xs - x0)[None, :]
    y1 = (y0 + 1) % cells_y
    x1 = (x0 + 1) % cells_x
    y0 %= cells_y
    x0 %= cells_x
    top = grid[numpy.ix_(y0, x0)] * (1 - fx) + grid[numpy.ix_(y0, x1)] * fx
    bottom = grid[numpy.ix_(y1, x0)] * (1 - fx) + grid[numpy.ix_(y1, x1)] * fx
    return top * (1 - fy) + bottom * fy


def fbm(base_x, base_y, octaves, rng, persistence=0.5):
    total = numpy.zeros((SIZE, SIZE))
    amplitude = 1.0
    norm = 0.0
    for octave in range(octaves):
        total += amplitude * value_noise(base_x * 2 ** octave, base_y * 2 ** octave, rng)
        norm += amplitude
        amplitude *= persistence
    return total / norm


def worley(count, rng):
    points = rng.random((count, 2))
    ys, xs = numpy.mgrid[0:SIZE, 0:SIZE] / SIZE
    first = numpy.full((SIZE, SIZE), 9.0)
    second = numpy.full((SIZE, SIZE), 9.0)
    cell = numpy.zeros((SIZE, SIZE), dtype=int)
    for index, (px, py) in enumerate(points):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                distance = numpy.hypot(xs - (px + dx), ys - (py + dy))
                closer = distance < first
                second = numpy.where(closer, first, numpy.minimum(second, distance))
                cell = numpy.where(closer, index, cell)
                first = numpy.where(closer, distance, first)
    return first, second, cell


def as_field(colour):
    colour = numpy.asarray(colour, dtype=float)
    return colour[None, None, :] if colour.ndim == 1 else colour


def mix(colour_a, colour_b, amount):
    return as_field(colour_a) * (1 - amount[..., None]) + as_field(colour_b) * amount[..., None]


def normal_from_height(height, strength):
    gx = (numpy.roll(height, -1, axis=1) - numpy.roll(height, 1, axis=1)) * 0.5
    gy = (numpy.roll(height, -1, axis=0) - numpy.roll(height, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = gy * strength
    nz = numpy.ones_like(nx)
    length = numpy.sqrt(nx * nx + ny * ny + nz * nz)
    normal = numpy.stack([nx / length, ny / length, nz / length], axis=-1)
    return normal * 0.5 + 0.5


def save_albedo(array, path):
    image = Image.fromarray((numpy.clip(array, 0, 1) * 255).astype(numpy.uint8))
    image.save(path, quality=92, subsampling=0)


def save_normal(array, path):
    image = Image.fromarray((numpy.clip(array, 0, 1) * 255).astype(numpy.uint8)).resize((NORMAL_SIZE, NORMAL_SIZE), Image.LANCZOS)
    image.save(path, optimize=True)


def brush_strokes(rng, cells_x, cells_y, octaves=3):
    return fbm(cells_x, cells_y, octaves, rng)


def plaster(rng, base=(0.93, 0.82, 0.62)):
    base = numpy.array(base)
    mottle = fbm(3, 3, 4, rng) - 0.5
    strokes = fbm(10, 4, 3, rng) - 0.5
    speckle = value_noise(256, 256, rng) - 0.5
    warm = fbm(2, 2, 2, rng) - 0.5
    colour = base[None, None, :] * (1 + 0.16 * mottle[..., None] + 0.07 * strokes[..., None] + 0.03 * speckle[..., None])
    colour += warm[..., None] * numpy.array((0.05, 0.015, -0.03))
    height = 0.6 * strokes + 0.4 * mottle + 0.2 * speckle
    return colour, height


ROOF_TERRACOTTA = ((0.62, 0.27, 0.19), (0.74, 0.36, 0.22), (0.55, 0.23, 0.17), (0.8, 0.45, 0.28))
ROOF_SLATE = ((0.3, 0.34, 0.42), (0.4, 0.45, 0.54), (0.24, 0.27, 0.34), (0.48, 0.54, 0.6))


def roof(rng, colours=ROOF_TERRACOTTA):
    columns, rows = 8, 4
    ys, xs = numpy.mgrid[0:SIZE, 0:SIZE] / SIZE
    row_index = numpy.floor(ys * rows).astype(int)
    shifted = (xs * columns + 0.5 * (row_index % 2)) % columns
    column_index = numpy.floor(shifted).astype(int)
    local_x = shifted - column_index
    local_y = (ys * rows) % 1.0
    tile_random = rng.random((rows, columns))
    tint = tile_random[row_index, column_index % columns]
    palette = [numpy.array(value) for value in colours]
    colour = mix(palette[0], palette[1], tint)
    colour = mix(colour, palette[3], numpy.clip((fbm(4, 4, 3, rng) - 0.55) * 3, 0, 1) * 0.5)
    colour = mix(colour, palette[2], numpy.clip((fbm(5, 5, 3, rng) - 0.6) * 3, 0, 0.7))
    dome = numpy.sin(local_x * numpy.pi)
    lip = numpy.clip(local_y * 1.4, 0, 1)
    height = dome * 0.7 + lip * 0.3
    groove = numpy.clip(1.0 - numpy.minimum(local_x, 1 - local_x) * 14, 0, 1)
    edge = numpy.clip((0.14 - local_y) / 0.14, 0, 1)
    shade = 1.0 - 0.38 * groove - 0.3 * edge
    moss = numpy.clip((fbm(6, 6, 4, rng) - 0.64) * 4, 0, 0.5)[..., None] * numpy.array((-0.25, 0.05, -0.1))
    colour = colour * (0.85 + 0.25 * dome[..., None]) * shade[..., None] + moss
    return colour, height


def stone(rng, base=(0.64, 0.6, 0.54), count=36, mortar=(0.45, 0.42, 0.38)):
    first, second, cell = worley(count, rng)
    cell_random = rng.random(count)[cell]
    palette = [numpy.array(value) for value in (base, (0.72, 0.67, 0.58), (0.55, 0.55, 0.52), (0.68, 0.6, 0.5))]
    colour = mix(palette[0], palette[1], cell_random)
    colour = mix(colour, palette[2], numpy.clip(1 - cell_random * 2, 0, 1) * 0.6)
    edge = numpy.clip((second - first) * 22, 0, 1)
    colour = mix(numpy.array(mortar), colour, edge)
    speckle = value_noise(300, 300, rng) - 0.5
    colour = colour * (1 + 0.1 * speckle[..., None] + 0.08 * (fbm(5, 5, 3, rng)[..., None] - 0.5))
    height = edge * (0.6 + 0.4 * numpy.clip(first * -4 + 1, 0, 1)) + 0.1 * speckle
    return colour, height


def brick(rng):
    columns, rows = 4, 12
    ys, xs = numpy.mgrid[0:SIZE, 0:SIZE] / SIZE
    row_index = numpy.floor(ys * rows).astype(int)
    shifted = (xs * columns + 0.5 * (row_index % 2)) % columns
    column_index = numpy.floor(shifted).astype(int)
    local_x = shifted - column_index
    local_y = (ys * rows) % 1.0
    tint = rng.random((rows, columns))[row_index, column_index]
    palette = [numpy.array(value) for value in ((0.62, 0.3, 0.22), (0.75, 0.4, 0.28), (0.5, 0.24, 0.19))]
    colour = mix(palette[0], palette[1], tint)
    colour = mix(colour, palette[2], numpy.clip(fbm(4, 4, 3, rng) * 2 - 0.6, 0, 1) * 0.5)
    distance = numpy.minimum(numpy.minimum(local_x, 1 - local_x) * 3.2, numpy.minimum(local_y, 1 - local_y))
    edge = numpy.clip(distance * 9, 0, 1)
    colour = mix(numpy.array((0.8, 0.74, 0.65)), colour, edge)
    colour = colour * (1 + 0.12 * (value_noise(256, 256, rng)[..., None] - 0.5))
    return colour, edge


def paving(rng):
    columns, rows = 2, 3
    ys, xs = numpy.mgrid[0:SIZE, 0:SIZE] / SIZE
    row_index = numpy.floor(ys * rows).astype(int)
    shifted = (xs * columns + 0.5 * (row_index % 2)) % columns
    column_index = numpy.floor(shifted).astype(int)
    local_x = shifted - column_index
    local_y = (ys * rows) % 1.0
    tint = rng.random((rows, columns))[row_index, column_index]
    palette = [numpy.array(value) for value in ((0.74, 0.7, 0.62), (0.68, 0.64, 0.58), (0.8, 0.75, 0.66))]
    colour = mix(palette[0], palette[1], tint)
    colour = mix(colour, palette[2], numpy.clip(fbm(3, 3, 3, rng) * 2 - 0.7, 0, 1) * 0.5)
    distance = numpy.minimum(numpy.minimum(local_x, 1 - local_x) * 1.6, numpy.minimum(local_y, 1 - local_y))
    edge = numpy.clip(distance * 22, 0, 1)
    colour = mix(numpy.array((0.4, 0.38, 0.35)), colour, edge)
    grain = value_noise(400, 400, rng) - 0.5
    colour = colour * (1 + 0.14 * grain[..., None] + 0.1 * (fbm(6, 6, 3, rng)[..., None] - 0.5))
    return colour, edge * 0.8 + 0.1 * grain


def kerb(rng):
    ys, xs = numpy.mgrid[0:SIZE, 0:SIZE] / SIZE
    local_x = (xs * 2) % 1.0
    joint = numpy.clip(1 - numpy.minimum(local_x, 1 - local_x) * 90, 0, 1)
    grain = value_noise(500, 500, rng) - 0.5
    colour = numpy.array((0.66, 0.65, 0.63))[None, None, :] * (1 + 0.18 * grain[..., None] + 0.1 * (fbm(4, 4, 3, rng)[..., None] - 0.5))
    colour = colour * (1 - 0.4 * joint[..., None])
    return colour, 0.1 * grain - 0.5 * joint


def asphalt(rng, base=(0.22, 0.225, 0.26)):
    macro = fbm(2, 2, 4, rng) - 0.5
    grain = value_noise(512, 512, rng) - 0.5
    flecks = (value_noise(300, 300, rng) > 0.9).astype(float)
    colour = numpy.array(base)[None, None, :] * (1 + 0.28 * macro[..., None] + 0.22 * grain[..., None])
    colour += flecks[..., None] * 0.1
    patch = numpy.clip((fbm(3, 3, 3, rng) - 0.62) * 8, 0, 1)
    colour = mix(colour, colour * 1.25, patch)
    return colour, 0.5 * grain + 0.3 * flecks


def grass(rng):
    large = fbm(3, 3, 4, rng)
    clumps = fbm(12, 12, 3, rng)
    blades = value_noise(600, 90, rng)
    blades2 = value_noise(340, 60, rng)
    dark = numpy.array((0.22, 0.42, 0.15))
    mid = numpy.array((0.34, 0.56, 0.2))
    light = numpy.array((0.5, 0.68, 0.26))
    colour = mix(dark, mid, numpy.clip(large * 1.6 - 0.2, 0, 1))
    colour = mix(colour, light, numpy.clip((clumps - 0.5) * 2.2, 0, 1) * 0.6)
    colour = colour * (0.82 + 0.3 * blades[..., None] + 0.12 * blades2[..., None] - 0.1)
    return colour, blades * 0.5 + blades2 * 0.5


def leaves(rng, base, light, dark, dab_count=1100, dab_size=(18, 40)):
    canvas = numpy.broadcast_to(numpy.array(dark) * 0.7, (SIZE, SIZE, 3)).copy()
    base = numpy.array(base)
    light = numpy.array(light)
    dark = numpy.array(dark)
    for _ in range(dab_count):
        cx = rng.integers(0, SIZE)
        cy = rng.integers(0, SIZE)
        length = rng.integers(dab_size[0], dab_size[1])
        width = length * (0.45 + 0.2 * rng.random())
        angle = rng.random() * numpy.pi
        half = int(length) + 2
        ys, xs = numpy.mgrid[-half:half + 1, -half:half + 1]
        u = xs * numpy.cos(angle) + ys * numpy.sin(angle)
        v = -xs * numpy.sin(angle) + ys * numpy.cos(angle)
        inside = (u / (length * 0.5)) ** 2 + (v / width) ** 2
        mask = inside < 1.0
        shade = numpy.clip(0.5 + v / (2 * width) + 0.15 * (rng.random() - 0.5), 0, 1)
        tint = numpy.clip(rng.random() * 0.7 + 0.15, 0, 1)
        body = base * (1 - tint) + (light if rng.random() > 0.5 else dark) * tint
        colour = body[None, None, :] * (0.78 + 0.4 * shade[..., None])
        rows = (cy + ys) % SIZE
        cols = (cx + xs) % SIZE
        canvas[rows[mask], cols[mask]] = colour[mask]
    return canvas, fbm(8, 8, 3, rng)


def bark(rng):
    streak = fbm(10, 2, 4, rng)
    fissure = value_noise(24, 3, rng)
    cracks = numpy.clip(1 - numpy.abs(fissure - 0.5) * 9, 0, 1)
    base = numpy.array((0.4, 0.28, 0.19))
    colour = base[None, None, :] * (0.7 + 0.5 * streak[..., None])
    colour = colour * (1 - 0.45 * cracks[..., None])
    colour += (fbm(5, 5, 3, rng)[..., None] - 0.5) * numpy.array((-0.02, 0.06, -0.02))
    return colour, streak * 0.6 - cracks * 0.8


def wood(rng, base):
    grain = fbm(3, 40, 4, rng)
    rings = numpy.sin((grain * 14 + value_noise(3, 3, rng) * 4)) * 0.5 + 0.5
    base = numpy.array(base)
    colour = base[None, None, :] * (0.78 + 0.22 * grain[..., None] + 0.12 * rings[..., None])
    return colour, grain * 0.5 + rings * 0.2


def planks(rng, base, count, vertical=True):
    ys, xs = numpy.mgrid[0:SIZE, 0:SIZE] / SIZE
    position = xs if vertical else ys
    index = numpy.floor(position * count).astype(int)
    local = (position * count) % 1.0
    tint = rng.random(count)[index]
    grain = fbm(2, 30, 4, rng) if vertical else fbm(30, 2, 4, rng)
    base = numpy.array(base)
    colour = base[None, None, :] * (0.82 + 0.22 * tint[..., None] + 0.18 * grain[..., None])
    seam = numpy.clip(1 - numpy.minimum(local, 1 - local) * count * 0.9, 0, 1)
    seam = numpy.clip(1 - numpy.minimum(local, 1 - local) * 22, 0, 1)
    colour = colour * (1 - 0.5 * seam[..., None])
    return colour, grain * 0.4 - seam


def louvres(rng, base, count):
    ys, xs = numpy.mgrid[0:SIZE, 0:SIZE] / SIZE
    local = (ys * count) % 1.0
    slat = numpy.sin(local * numpy.pi)
    grain = fbm(2, 30, 3, rng)
    base = numpy.array(base)
    colour = base[None, None, :] * (0.7 + 0.45 * slat[..., None]) * (0.92 + 0.12 * grain[..., None])
    gap = numpy.clip(1 - numpy.minimum(local, 1 - local) * 18, 0, 1)
    colour = colour * (1 - 0.45 * gap[..., None])
    return colour, slat * 0.6 - gap


def soil(rng):
    macro = fbm(4, 4, 4, rng)
    grain = value_noise(400, 400, rng) - 0.5
    colour = numpy.array((0.3, 0.2, 0.13))[None, None, :] * (0.7 + 0.6 * macro[..., None] + 0.25 * grain[..., None])
    return colour, macro * 0.5 + grain * 0.5


def trim(rng):
    grain = fbm(2, 30, 3, rng)
    colour = numpy.array((0.96, 0.92, 0.82))[None, None, :] * (0.95 + 0.07 * grain[..., None] + 0.04 * (fbm(5, 5, 3, rng)[..., None] - 0.5))
    return colour, grain * 0.3


def awning(rng, stripe=(0.78, 0.2, 0.18), cream=(0.96, 0.92, 0.82), stripes=8):
    xs = numpy.mgrid[0:SIZE, 0:SIZE][1] / SIZE
    band = 0.5 + 0.5 * numpy.sin(xs * stripes * 2 * numpy.pi)
    edge = numpy.clip((band - 0.5) * 12 + 0.5, 0, 1)
    weave = fbm(6, 40, 3, rng) - 0.5
    colour = mix(numpy.array(cream), numpy.array(stripe), edge)
    colour = colour * (1 + 0.08 * weave[..., None] + 0.05 * (fbm(3, 3, 3, rng)[..., None] - 0.5))
    return colour, 0.4 * weave + 0.3 * edge


def flint(rng):
    first, second, cell = worley(150, rng)
    cell_random = rng.random(150)[cell]
    palette = [numpy.array(value) for value in ((0.34, 0.35, 0.37), (0.52, 0.52, 0.5), (0.78, 0.76, 0.7), (0.42, 0.38, 0.34))]
    colour = mix(palette[0], palette[1], cell_random)
    colour = mix(colour, palette[2], numpy.clip(cell_random * 3 - 2.1, 0, 1))
    colour = mix(colour, palette[3], numpy.clip(1 - cell_random * 4, 0, 1) * 0.6)
    edge = numpy.clip((second - first) * 30, 0, 1)
    colour = mix(numpy.array((0.82, 0.78, 0.7)), colour, edge)
    colour = colour * (1 + 0.1 * (value_noise(300, 300, rng)[..., None] - 0.5))
    return colour, edge * numpy.clip(1.2 - first * 8, 0.3, 1)


def water(rng):
    ripples = fbm(6, 3, 4, rng) - 0.5
    glints = numpy.clip(value_noise(60, 24, rng) * 2.2 - 1.6, 0, 1)
    colour = numpy.array((0.27, 0.45, 0.5))[None, None, :] * (1 + 0.18 * ripples[..., None])
    colour = colour + glints[..., None] * 0.12
    return colour, 0.5 + ripples


def thatch(rng):
    straw = fbm(90, 5, 3, rng) - 0.5
    clumps = fbm(8, 3, 3, rng) - 0.5
    weather = fbm(3, 3, 3, rng)
    colour = numpy.array((0.74, 0.6, 0.34))[None, None, :] * (1 + 0.28 * straw[..., None] + 0.12 * clumps[..., None])
    colour = mix(colour, numpy.array((0.5, 0.44, 0.3)), numpy.clip(weather * 1.6 - 0.9, 0, 1) * 0.6)
    return colour, 0.6 * straw + 0.4 * clumps


def build(name, rng):
    if name == "Plaster":
        return plaster(rng), 1.5
    if name == "Roof":
        return roof(rng), 3.0
    if name == "Stone":
        return stone(rng), 3.0
    if name == "Brick":
        return brick(rng), 2.0
    if name == "Paving":
        return paving(rng), 2.5
    if name == "Kerb":
        return kerb(rng), 2.0
    if name == "Asphalt":
        return asphalt(rng), 1.5
    if name == "Grass":
        return grass(rng), 0.0
    if name == "Leaves":
        return leaves(rng, (0.3, 0.52, 0.2), (0.42, 0.62, 0.24), (0.2, 0.4, 0.18)), 0.0
    if name == "LeavesLight":
        return leaves(rng, (0.46, 0.66, 0.26), (0.62, 0.78, 0.32), (0.3, 0.5, 0.2)), 0.0
    if name == "LeavesDark":
        return leaves(rng, (0.2, 0.38, 0.18), (0.3, 0.5, 0.22), (0.12, 0.28, 0.15)), 0.0
    if name == "Hedge":
        return leaves(rng, (0.22, 0.42, 0.18), (0.34, 0.56, 0.22), (0.14, 0.3, 0.14), dab_count=1900, dab_size=(10, 26)), 0.0
    if name == "Bark":
        return bark(rng), 3.0
    if name == "Wood":
        return wood(rng, (0.5, 0.33, 0.2)), 2.0
    if name == "WoodDark":
        return wood(rng, (0.27, 0.17, 0.11)), 2.0
    if name == "Door":
        return planks(rng, (0.55, 0.21, 0.17), 4), 2.0
    if name == "ShutterGreen":
        return louvres(rng, (0.2, 0.46, 0.38), 9), 1.5
    if name == "Soil":
        return soil(rng), 0.0
    if name == "Trim":
        return trim(rng), 0.0
    if name == "PlasterRose":
        return plaster(rng, (0.93, 0.75, 0.62)), 1.5
    if name == "PlasterBlue":
        return plaster(rng, (0.62, 0.74, 0.82)), 1.5
    if name == "PlasterSage":
        return plaster(rng, (0.72, 0.79, 0.6)), 1.5
    if name == "RoofSlate":
        return roof(rng, ROOF_SLATE), 3.0
    if name == "DoorBlue":
        return planks(rng, (0.2, 0.38, 0.6), 4), 2.0
    if name == "DoorMustard":
        return planks(rng, (0.82, 0.6, 0.18), 4), 2.0
    if name == "LeavesBlossom":
        return leaves(rng, (0.93, 0.62, 0.7), (1.0, 0.8, 0.84), (0.72, 0.38, 0.5)), 0.0
    if name == "Lane":
        return asphalt(rng, (0.46, 0.42, 0.37)), 1.5
    if name == "Awning":
        return awning(rng), 0.8
    if name == "AwningGreen":
        return awning(rng, stripe=(0.2, 0.46, 0.34)), 0.8
    if name == "AwningBlue":
        return awning(rng, stripe=(0.22, 0.4, 0.66)), 0.8
    if name == "Flint":
        return flint(rng), 3.0
    if name == "Water":
        return water(rng), 0.6
    if name == "Thatch":
        return thatch(rng), 2.5
    raise ValueError(name)


NAMES = ["Plaster", "Roof", "Stone", "Brick", "Paving", "Kerb", "Asphalt", "Grass", "Leaves", "LeavesLight", "LeavesDark", "Hedge",
         "Bark", "Wood", "WoodDark", "Door", "ShutterGreen", "Soil", "Trim"]
EXTRA_NAMES = ["PlasterRose", "PlasterBlue", "PlasterSage", "RoofSlate", "DoorBlue", "DoorMustard", "LeavesBlossom", "Lane", "Awning", "AwningGreen",
               "AwningBlue", "Flint", "Water", "Thatch"]


def main():
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    every = NAMES + EXTRA_NAMES
    selected = sys.argv[2:] or every
    for name in selected:
        rng = numpy.random.default_rng(1000 + every.index(name))
        (colour, height), strength = build(name, rng)
        save_albedo(colour, output / (name + "_Albedo.jpg"))
        if strength > 0:
            save_normal(normal_from_height(height, strength * SIZE / 256.0), output / (name + "_Normal.png"))
        print(name)


if __name__ == "__main__":
    main()
