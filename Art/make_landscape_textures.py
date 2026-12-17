"""Generates the landscape macro map and the tiling detail layer for the Storybook Earth terrain.

Usage: python make_landscape_textures.py <output_dir>
Writes LandscapeMacro.jpg (fields, hedgerows, woods, river over world_layout.MACRO_SIZE metres),
LandscapeDetail_Albedo.jpg (mean-grey painterly grass, multiplied x2 by the Lit detail slot) and LandscapeDetail_Normal.png.
"""
import sys
from pathlib import Path

import numpy
from PIL import Image

import make_local_textures as base
import world_layout as world

MACRO_RESOLUTION = 2048
FIELD_CELL = 260.0
VILLAGE_LAWN = (175.0, 265.0)

FIELD_COLOURS = numpy.array([
    (0.46, 0.66, 0.27),
    (0.40, 0.61, 0.26),
    (0.34, 0.55, 0.24),
    (0.60, 0.72, 0.30),
    (0.80, 0.70, 0.33),
    (0.56, 0.42, 0.28),
    (0.50, 0.66, 0.34),
    (0.84, 0.76, 0.32),
])
FIELD_WEIGHTS = numpy.array([0.22, 0.20, 0.16, 0.14, 0.07, 0.04, 0.13, 0.04])
LAWN = numpy.array((0.44, 0.64, 0.26))
HEDGE = numpy.array((0.2, 0.37, 0.19))
WOOD = numpy.array((0.15, 0.31, 0.16))
WATER = numpy.array((0.40, 0.66, 0.76))
BANK = numpy.array((0.70, 0.67, 0.48))
HILL = numpy.array((0.58, 0.60, 0.34))


def blend(colour_a, colour_b, amount):
    return colour_a * (1.0 - amount[..., None]) + colour_b * amount[..., None]


def voronoi(x, z):
    gx = numpy.floor(x / FIELD_CELL)
    gz = numpy.floor(z / FIELD_CELL)
    first = numpy.full(x.shape, 1e9)
    second = numpy.full(x.shape, 1e9)
    identity = numpy.zeros(x.shape)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            cx = gx + dx
            cz = gz + dz
            px = (cx + 0.15 + 0.7 * world.hash_noise(cx, cz, 3)) * FIELD_CELL
            pz = (cz + 0.15 + 0.7 * world.hash_noise(cx, cz, 4)) * FIELD_CELL
            distance = numpy.hypot(x - px, z - pz)
            closer = distance < first
            second = numpy.where(closer, first, numpy.minimum(second, distance))
            identity = numpy.where(closer, world.hash_noise(cx, cz, 5), identity)
            first = numpy.where(closer, distance, first)
    return first, second, identity


def field_colour(identity, x, z):
    cumulative = numpy.cumsum(FIELD_WEIGHTS / FIELD_WEIGHTS.sum())
    index = numpy.searchsorted(cumulative, identity * 0.999)
    colour = FIELD_COLOURS[index]
    angle = identity * 6.28
    stripes = numpy.sin((x * numpy.cos(angle) + z * numpy.sin(angle)) / 6.0 * 6.28318)
    crop = (index == 4) | (index == 3) | (index == 7) | (index == 5)
    colour = colour * (1.0 + 0.045 * stripes[..., None] * crop[..., None])
    return colour


def mask_blobs(x, z, blobs, noise_scale=26.0):
    mask = numpy.zeros(x.shape)
    wobble = world.fbm(x / noise_scale, z / noise_scale, 3, 61) - 0.5
    for bx, bz, radius in blobs:
        distance = numpy.hypot(x - bx, z - bz) + wobble * radius * 0.5
        mask = numpy.maximum(mask, world.smoothstep(radius * 1.15, radius * 0.75, distance))
    return mask


def grid(size, metres):
    columns = (numpy.arange(size) + 0.5) / size
    x = numpy.broadcast_to(((columns - 0.5) * metres)[None, :], (size, size)).astype(numpy.float64)
    z = numpy.broadcast_to(((0.5 - columns) * metres)[:, None], (size, size)).astype(numpy.float64)
    return x, z


def macro_map():
    return macro_colour(*grid(MACRO_RESOLUTION, world.MACRO_SIZE))


def macro_colour(x, z):
    r = numpy.hypot(x, z)
    height = world.height(x, z)

    warp_x = x + 90.0 * (world.fbm(x / 350.0, z / 350.0, 3, 101) - 0.5)
    warp_z = z + 90.0 * (world.fbm(x / 350.0 + 50.0, z / 350.0, 3, 102) - 0.5)
    first, second, identity = voronoi(warp_x, warp_z)
    colour = field_colour(identity, x, z)
    mottle = world.fbm(x / 60.0, z / 60.0, 3, 9) - 0.5
    colour = colour * (1.0 + 0.22 * mottle[..., None])
    colour = blend(colour, HILL, numpy.clip((height - 25.0) / 150.0, 0.0, 0.55) * world.fbm(x / 400.0, z / 400.0, 2, 13))

    village = 1.0 - world.smoothstep(VILLAGE_LAWN[0], VILLAGE_LAWN[1], r)
    lawn = LAWN[None, None, :] * (1.0 + 0.08 * mottle[..., None])
    colour = blend(colour, lawn, village)

    hedge_on = (world.value_noise(warp_x / 300.0, warp_z / 300.0, 71) > 0.42).astype(float)
    hedge = (1.0 - world.smoothstep(4.0, 12.0, second - first)) * (1.0 - village) * hedge_on
    colour = blend(colour, HEDGE[None, None, :], hedge * 0.8)

    hill_forest = world.smoothstep(0.62, 0.7, world.fbm(x / 650.0 + 5.0, z / 650.0 + 8.0, 3, 88)) * world.smoothstep(15.0, 60.0, height) * world.smoothstep(900.0, 1800.0, r)
    forest = numpy.maximum(mask_blobs(x, z, world.WOODS, 14.0), mask_blobs(x, z, world.FORESTS, 90.0))
    forest = numpy.maximum(forest, hill_forest)
    canopy = WOOD[None, None, :] * (0.8 + 0.5 * world.value_noise(x / 9.0, z / 9.0, 21)[..., None])
    colour = blend(colour, canopy, forest * 0.92)

    distance = world.river_distance(x, z)
    bank = world.smoothstep(world.RIVER_HALF_WIDTH + 14.0, world.RIVER_HALF_WIDTH + 3.0, distance) * 0.55
    colour = blend(colour, BANK[None, None, :], bank)
    ripple = 0.5 + 0.5 * world.value_noise(x / 14.0, z / 5.0, 33)
    water = world.smoothstep(world.RIVER_HALF_WIDTH + 1.5, world.RIVER_HALF_WIDTH - 2.0, distance)
    colour = blend(colour, WATER[None, None, :] * (0.9 + 0.2 * ripple[..., None]), water)
    return numpy.clip(colour, 0.0, 1.0)


def detail_layers(rng):
    clumps = base.fbm(24, 24, 4, rng)
    flecks = base.value_noise(160, 160, rng)
    fine = base.value_noise(320, 320, rng)
    luminance = 0.55 * clumps + 0.3 * flecks + 0.15 * fine
    centred = (luminance - luminance.mean()) / luminance.mean()
    grey = numpy.clip(0.5 + centred * 0.5, 0.0, 1.0)
    height = 0.5 * clumps + 0.5 * flecks
    return numpy.repeat(grey[..., None], 3, axis=2), height


def main():
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    Image.fromarray((macro_map() * 255).astype(numpy.uint8)).save(output / "LandscapeMacro.jpg", quality=90, subsampling=0)
    grey, height = detail_layers(numpy.random.default_rng(4242))
    base.save_albedo(grey, output / "LandscapeDetail_Albedo.jpg")
    base.save_normal(base.normal_from_height(height, 1.2 * base.SIZE / 256.0), output / "LandscapeDetail_Normal.png")


if __name__ == "__main__":
    main()
