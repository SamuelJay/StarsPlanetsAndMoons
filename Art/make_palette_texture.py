"""Builds StorybookPalette.png, the swatch texture shared by every far (LOD1) model.

Usage: python make_palette_texture.py <unity_assets_dir>
Each swatch is the rendered average of a Storybook_* material: the mean of its albedo texture in linear space
multiplied by its base colour, so a model keeps its overall colour when it switches to the far version.
"""
import re
import sys
from pathlib import Path

import numpy
from PIL import Image

import palette

FALLBACK = {
    "Awning": (0.80, 0.24, 0.20),
    "AwningGreen": (0.24, 0.50, 0.36),
    "AwningBlue": (0.26, 0.44, 0.70),
    "Flint": (0.55, 0.55, 0.52),
    "Water": (0.30, 0.50, 0.58),
    "Thatch": (0.74, 0.60, 0.34),
}


def to_linear(srgb):
    srgb = numpy.asarray(srgb, dtype=float)
    return numpy.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def to_srgb(linear):
    linear = numpy.clip(numpy.asarray(linear, dtype=float), 0.0, 1.0)
    return numpy.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)


def guid_index(assets):
    index = {}
    for meta in assets.rglob("*.meta"):
        match = re.search(r"^guid: ([0-9a-f]+)", meta.read_text(encoding="utf-8", errors="ignore"), re.MULTILINE)
        if match:
            index[match.group(1)] = meta.with_suffix("")
    return index


def material_colour(path, guids):
    text = path.read_text(encoding="utf-8")
    colour = re.search(r"- _BaseColor: \{r: ([\d.e-]+), g: ([\d.e-]+), b: ([\d.e-]+)", text)
    base = to_linear([float(colour.group(1)), float(colour.group(2)), float(colour.group(3))]) if colour else numpy.ones(3)
    texture = re.search(r"- _BaseMap:\s*\n\s*m_Texture: \{fileID: \d+(?:, guid: ([0-9a-f]+))?", text)
    if texture and texture.group(1) and texture.group(1) in guids:
        pixels = numpy.asarray(Image.open(guids[texture.group(1)]).convert("RGB"), dtype=float) / 255.0
        base = base * to_linear(pixels).reshape(-1, 3).mean(axis=0)
    return base


def main():
    assets = Path(sys.argv[1])
    materials = assets / "Art" / "Local" / "Materials"
    guids = guid_index(assets / "Art")
    image = numpy.zeros((palette.SIZE, palette.SIZE, 3))
    for index, name in enumerate(palette.NAMES):
        path = materials / ("Storybook_%s.mat" % name)
        linear = material_colour(path, guids) if path.exists() else to_linear(FALLBACK[name])
        row, column = divmod(index, palette.GRID)
        y0, x0 = row * palette.SWATCH_PIXELS, column * palette.SWATCH_PIXELS
        image[y0:y0 + palette.SWATCH_PIXELS, x0:x0 + palette.SWATCH_PIXELS] = to_srgb(linear)
        print("%-14s %s%s" % (name, numpy.round(to_srgb(linear), 3), "" if path.exists() else " (fallback)"))
    output = assets / "Art" / "Local" / "Textures" / "StorybookPalette.png"
    Image.fromarray((image * 255 + 0.5).astype(numpy.uint8)).save(output)


if __name__ == "__main__":
    main()
