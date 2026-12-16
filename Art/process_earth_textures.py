"""Builds the Unity-ready Earth textures from the downloaded source imagery.

Usage: python process_earth_textures.py <source_dir> <output_dir>

Expects in <source_dir>:
  bmng_july_21600.jpg      NASA Blue Marble Next Generation, July, topography and bathymetry (21600x10800)
  8k_earth_clouds.jpg      Solar System Scope cloud map
  8k_earth_nightmap.jpg    Solar System Scope night lights map
  8k_earth_specular_map.tif  Solar System Scope ocean mask (white = ocean)

All sources are Greenwich-centred equirectangular maps. Unity's sphere primitive puts u = 0.75 at +Z,
which is where the simulation places longitude 0, so every map is rolled a quarter turn east-to-west.
"""
import sys
from pathlib import Path

import numpy
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def load(path, size, mode):
    image = Image.open(path).convert(mode)
    return image.resize(size, Image.LANCZOS)


def quarter_turn(image):
    array = numpy.asarray(image)
    return Image.fromarray(numpy.roll(array, array.shape[1] // 4, axis=1))


def save(image, path, quality):
    image.save(path, quality=quality, subsampling=0, optimize=True)
    print(path, path.stat().st_size // 1024, "KB")


def main():
    source = Path(sys.argv[1])
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    save(quarter_turn(load(source / "bmng_july_21600.jpg", (8192, 4096), "RGB")), output / "EarthDay.jpg", 92)
    save(quarter_turn(load(source / "8k_earth_clouds.jpg", (4096, 2048), "L")), output / "EarthClouds.jpg", 90)
    save(quarter_turn(load(source / "8k_earth_nightmap.jpg", (4096, 2048), "RGB")), output / "EarthNightLights.jpg", 90)
    save(quarter_turn(load(source / "8k_earth_specular_map.tif", (4096, 2048), "L")), output / "EarthOceanMask.jpg", 90)


main()
