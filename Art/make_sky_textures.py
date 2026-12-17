"""Builds the tileable cloud textures of the journey into space.

Usage: python make_sky_textures.py <output_dir>
Writes two 512 x 512 textures that tile seamlessly, both from the same domain-warped fractal value noise:
CloudNoise.png keeps the raw density in alpha for the cloud deck shader, which thresholds it and lights it from the
live sun direction; CloudWisps.png has the density already shaped into soft-edged clouds, with a baked shade in the
colour, for the screen-space cloud veil (a plain UI image cannot threshold).
"""
import sys
from pathlib import Path

import numpy
from PIL import Image

SIZE = 512
SEED = 1507


def periodic_noise(rng, cells):
    grid = rng.random((cells, cells))
    coordinates = numpy.arange(SIZE) * cells / SIZE
    first = numpy.floor(coordinates).astype(int)
    second = (first + 1) % cells
    blend = coordinates - first
    blend = blend * blend * (3.0 - 2.0 * blend)
    rows = grid[first] * (1.0 - blend)[:, None] + grid[second] * blend[:, None]
    return rows[:, first] * (1.0 - blend)[None, :] + rows[:, second] * blend[None, :]


def fractal(rng, base_cells, octaves, persistence=0.5):
    total = numpy.zeros((SIZE, SIZE))
    amplitude, weight = 1.0, 0.0
    for octave in range(octaves):
        total += periodic_noise(rng, base_cells * 2 ** octave) * amplitude
        weight += amplitude
        amplitude *= persistence
    return total / weight


def sample_wrapped(image, rows, columns):
    row0 = numpy.floor(rows).astype(int)
    column0 = numpy.floor(columns).astype(int)
    row_blend = rows - row0
    column_blend = columns - column0
    row0, column0 = row0 % SIZE, column0 % SIZE
    row1, column1 = (row0 + 1) % SIZE, (column0 + 1) % SIZE
    top = image[row0, column0] * (1 - column_blend) + image[row0, column1] * column_blend
    bottom = image[row1, column0] * (1 - column_blend) + image[row1, column1] * column_blend
    return top * (1 - row_blend) + bottom * row_blend


def cloud_density():
    rng = numpy.random.default_rng(SEED)
    base = fractal(rng, 4, 6)
    warp_rows = (fractal(rng, 4, 3) - 0.5) * SIZE * 0.18
    warp_columns = (fractal(rng, 4, 3) - 0.5) * SIZE * 0.18
    rows, columns = numpy.meshgrid(numpy.arange(SIZE, dtype=float), numpy.arange(SIZE, dtype=float), indexing="ij")
    warped = sample_wrapped(base, rows + warp_rows, columns + warp_columns)
    puffs = fractal(rng, 16, 3, 0.45)
    density = warped * 0.75 + puffs * 0.25
    density = (density - density.min()) / (density.max() - density.min())
    return density


def smoothstep(low, high, values):
    blend = numpy.clip((values - low) / (high - low), 0.0, 1.0)
    return blend * blend * (3.0 - 2.0 * blend)


def save_rgba(path, shade, alpha):
    rgba = numpy.zeros((SIZE, SIZE, 4))
    rgba[..., 0] = shade
    rgba[..., 1] = shade
    rgba[..., 2] = shade * 0.98 + 0.02
    rgba[..., 3] = alpha
    Image.fromarray((numpy.clip(rgba, 0.0, 1.0) * 255 + 0.5).astype(numpy.uint8), "RGBA").save(path)


def main():
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    density = cloud_density()
    shade = 0.78 + 0.22 * smoothstep(0.35, 0.85, density)
    save_rgba(output / "CloudNoise.png", shade, density)
    save_rgba(output / "CloudWisps.png", shade, smoothstep(0.38, 0.72, density))
    print("Cloud textures written, density mean %.3f" % density.mean())


if __name__ == "__main__":
    main()
