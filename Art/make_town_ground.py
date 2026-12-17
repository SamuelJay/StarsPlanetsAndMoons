"""Paints the high-resolution ground texture of the Storybook Earth town from town_layout.

Usage: python make_town_ground.py <output_dir>
Writes TownGround.jpg covering town_layout.GROUND_SIZE metres around the home (planar UVs on the terrain's
TownGround faces) and LampPool.png, the soft additive light pool drawn under each street lamp at night. Gardens, the green, the churchyard, the allotments, verges and soft contact shadows are painted
over the same macro colours the countryside uses, and the painting fades out before the edge so the seam with the
Landscape material does not show.
"""
import math
import sys
from pathlib import Path

import numpy
from PIL import Image, ImageDraw, ImageFilter

import make_landscape_textures as landscape
import town_layout as town
import world_layout as world

SIZE = 2048
METRES = town.GROUND_SIZE
FADE = (282.0, 314.0)

GARDEN_LAWN = numpy.array((0.47, 0.66, 0.27))
GREEN_LAWN = numpy.array((0.50, 0.70, 0.28))
CHURCHYARD_GRASS = numpy.array((0.42, 0.58, 0.25))
VERGE = numpy.array((0.38, 0.55, 0.23))
PAVED = numpy.array((0.62, 0.6, 0.56))
GRAVEL = numpy.array((0.74, 0.68, 0.55))
PATIO = numpy.array((0.72, 0.66, 0.58))
SOIL = numpy.array((0.42, 0.31, 0.21))
CROPS = [numpy.array((0.36, 0.55, 0.22)), numpy.array((0.5, 0.62, 0.28)), numpy.array((0.3, 0.46, 0.22)), numpy.array((0.56, 0.5, 0.3))]
BLOSSOMS = [numpy.array((0.93, 0.6, 0.7)), numpy.array((0.97, 0.85, 0.4)), numpy.array((0.95, 0.94, 0.9)), numpy.array((0.7, 0.55, 0.85))]
BANK = numpy.array((0.5, 0.46, 0.32))
WORN = numpy.array((0.58, 0.58, 0.36))


def to_pixel(x, z):
    return ((x / METRES + 0.5) * SIZE, (0.5 - z / METRES) * SIZE)


def metres(value):
    return value / METRES * SIZE


def new_mask():
    return Image.new("L", (SIZE, SIZE), 0)


def as_array(mask, blur=0.0):
    if blur > 0.0:
        mask = mask.filter(ImageFilter.GaussianBlur(metres(blur)))
    return numpy.asarray(mask, dtype=numpy.float64) / 255.0


def blend(colour, paint, amount):
    paint = numpy.asarray(paint, dtype=numpy.float64)
    if paint.ndim == 1:
        paint = paint[None, None, :]
    return colour * (1.0 - amount[..., None]) + paint * amount[..., None]


def stamp_line(draw, points, half):
    radius = metres(half)
    for x, z in points:
        if abs(x) > METRES or abs(z) > METRES:
            continue
        px, pz = to_pixel(x, z)
        draw.ellipse((px - radius, pz - radius, px + radius, pz + radius), fill=255)


def street_lines(draw, extra):
    for street in town.STREETS:
        stamp_line(draw, street.points, street.half + extra)
        if street.turning_circle > 0.0:
            stamp_line(draw, [street.points[-1]], street.turning_circle + extra)


def polygon_mask(polygon, grow=0.0):
    mask = new_mask()
    ImageDraw.Draw(mask).polygon([to_pixel(x, z) for x, z in polygon], fill=255)
    if grow > 0.0:
        mask = mask.filter(ImageFilter.MaxFilter(int(metres(grow)) * 2 + 1))
    return mask


def local_polygon(plot, corners):
    return [to_pixel(*town.local_to_world(plot["x"], plot["z"], plot["yaw"], lx, lz)) for lx, lz in corners]


def stripes(x, z, angle, period):
    turn = math.radians(angle)
    return numpy.sign(numpy.sin((x * math.cos(turn) + z * math.sin(turn)) / period * math.pi))


def gardens(colour, x, z, plots, rng):
    lawn = new_mask()
    border = new_mask()
    patio = new_mask()
    veg = new_mask()
    lawn_draw, border_draw, patio_draw, veg_draw = (ImageDraw.Draw(mask) for mask in (lawn, border, patio, veg))
    stripe_angle = numpy.zeros((SIZE, SIZE))
    stripe_mask = new_mask()
    angle_layers = []
    for plot in plots:
        if plot["prefab"] in ("StorybookParade", "StorybookInn"):
            continue
        left, right, deep = town.FOOTPRINTS[plot["prefab"].replace("Alt", "")]
        left, right, deep = left * plot["scale"] - 0.6, right * plot["scale"] + 0.6, deep * plot["scale"]
        depth = plot["garden"]
        lawn_draw.polygon(local_polygon(plot, [(left, 0.0), (right, 0.0), (right, depth), (left, depth)]), fill=255)
        for corners in ([(left, 0.4), (left + 1.0, 0.4), (left + 1.0, depth), (left, depth)], [(right - 1.0, 0.4), (right, 0.4), (right, depth), (right - 1.0, depth)],
                        [(left, depth - 1.0), (right, depth - 1.0), (right, depth), (left, depth)]):
            border_draw.polygon(local_polygon(plot, corners), fill=255)
        patio_draw.polygon(local_polygon(plot, [(left + 1.6, deep - 0.6), (right - 1.6, deep - 0.6), (right - 1.6, deep + 2.8), (left + 1.6, deep + 2.8)]), fill=255)
        path_x = (left + right) * 0.5 + (right - left) * 0.18 * (1 if town.plot_hash(plot["x"], plot["z"], 21) < 0.5 else -1)
        patio_draw.polygon(local_polygon(plot, [(path_x - 0.45, deep + 2.8), (path_x + 0.45, deep + 2.8), (path_x + 0.45, depth - 3.0), (path_x - 0.45, depth - 3.0)]), fill=200)
        if depth > 20.0 and town.plot_hash(plot["x"], plot["z"], 22) < 0.4:
            veg_draw.polygon(local_polygon(plot, [(left + 1.5, depth - 8.5), (left + 1.5 + (right - left) * 0.45, depth - 8.5), (left + 1.5 + (right - left) * 0.45, depth - 1.5),
                                                  (left + 1.5, depth - 1.5)]), fill=255)
        single = new_mask()
        ImageDraw.Draw(single).polygon(local_polygon(plot, [(left, 0.0), (right, 0.0), (right, depth), (left, depth)]), fill=255)
        angle_layers.append((as_array(single) > 0.5, plot["yaw"]))
    for inside, yaw in angle_layers:
        stripe_angle = numpy.where(inside, yaw, stripe_angle)
    turn = numpy.radians(stripe_angle)
    across = x * numpy.cos(turn) - z * numpy.sin(turn)
    mown = numpy.sign(numpy.sin(across / 0.9 * math.pi))
    lawn_amount = as_array(lawn, 0.4)
    lawn_colour = GARDEN_LAWN[None, None, :] * (1.0 + 0.055 * mown[..., None])
    colour = blend(colour, lawn_colour, lawn_amount * 0.9)
    border_amount = as_array(border, 0.25) * lawn_amount
    speckle = rng.random((SIZE, SIZE))
    bed = SOIL[None, None, :] * (0.9 + 0.2 * speckle[..., None])
    colour = blend(colour, bed, border_amount * 0.85)
    choice = (speckle * 37.0).astype(int) % len(BLOSSOMS)
    flowers = (rng.random((SIZE, SIZE)) < 0.22) * border_amount
    for index, blossom in enumerate(BLOSSOMS):
        colour = blend(colour, blossom, flowers * (choice == index))
    leafy = (rng.random((SIZE, SIZE)) < 0.35) * border_amount
    colour = blend(colour, CROPS[2], leafy * 0.8)
    veg_amount = as_array(veg, 0.2)
    rows = (numpy.sin(across / 0.55 * math.pi) > 0.0).astype(float)
    colour = blend(colour, SOIL, veg_amount * 0.9)
    colour = blend(colour, CROPS[0], veg_amount * rows * 0.85)
    patio_amount = as_array(patio, 0.1)
    flags = 1.0 - 0.12 * ((numpy.abs(numpy.sin(across / 0.6 * math.pi)) < 0.08) | (numpy.abs(numpy.sin((x * numpy.sin(turn) + z * numpy.cos(turn)) / 0.6 * math.pi)) < 0.08))
    colour = blend(colour, PATIO[None, None, :] * flags[..., None], patio_amount)
    return colour


def green(colour, x, z):
    amount = as_array(polygon_mask(town.GREEN), 1.0)
    band = stripes(x, z, 35.0, 4.0)
    colour = blend(colour, GREEN_LAWN[None, None, :] * (1.0 + 0.05 * band[..., None]), amount * 0.92)
    square = new_mask()
    ImageDraw.Draw(square).polygon([to_pixel(x0, z0) for x0, z0 in ((3.5, -38.0), (6.5, -38.0), (6.5, -58.0), (3.5, -58.0))], fill=255)
    colour = blend(colour, numpy.array((0.66, 0.74, 0.4)), as_array(square, 0.3) * 0.75)
    worn = new_mask()
    draw = ImageDraw.Draw(worn)
    for (cx, cz), radius in ((town.BANDSTAND["position"], 6.0), (town.PLAYGROUND["position"], 9.5), (town.MEMORIAL["position"], 3.5)):
        px, pz = to_pixel(cx, cz)
        draw.ellipse((px - metres(radius), pz - metres(radius), px + metres(radius), pz + metres(radius)), fill=255)
    colour = blend(colour, WORN, as_array(worn, 1.5) * 0.45)
    return colour


def churchyard(colour, x, z):
    amount = as_array(polygon_mask(town.CHURCHYARD), 0.5)
    tufts = world.fbm(x / 3.0, z / 3.0, 3, 41) - 0.5
    grass = CHURCHYARD_GRASS[None, None, :] * (1.0 + 0.25 * tufts[..., None])
    return blend(colour, grass, amount * 0.9)


def allotments(colour, x, z):
    left, south = town.ALLOTMENTS[0]
    right, north = town.ALLOTMENTS[2]
    beds = new_mask()
    draw = ImageDraw.Draw(beds)
    crops = numpy.zeros((SIZE, SIZE), dtype=int)
    for column, bx in enumerate(numpy.arange(left + 1.0, right - 5.0, 7.0)):
        for row, bz in enumerate(numpy.arange(south + 1.0, north - 9.0, 11.0)):
            draw.polygon([to_pixel(*corner) for corner in ((bx, bz), (bx + 6.0, bz), (bx + 6.0, bz + 10.0), (bx, bz + 10.0))], fill=255)
            x0, z0 = to_pixel(bx, bz + 10.0)
            x1, z1 = to_pixel(bx + 6.0, bz)
            crops[int(z0):int(z1), int(x0):int(x1)] = (column * 3 + row * 5) % 4 + 1
    amount = as_array(beds, 0.15)
    colour = blend(colour, SOIL, amount * 0.92)
    for index, crop in enumerate(CROPS):
        direction = 0.0 if index % 2 == 0 else 90.0
        rows = (stripes(x, z, direction, 0.45) > 0).astype(float)
        colour = blend(colour, crop, amount * rows * (crops == index + 1) * 0.85)
    return colour


def pond(colour):
    mask = new_mask()
    points = []
    cx, cz = town.POND["centre"]
    rx, rz = town.POND["radii"]
    turn = math.radians(town.POND["angle"])
    for index in range(72):
        t = index / 72.0 * math.tau
        ex, ez = math.cos(t) * (rx + 1.6), math.sin(t) * (rz + 1.6)
        points.append(to_pixel(cx + ex * math.cos(turn) - ez * math.sin(turn), cz + ex * math.sin(turn) + ez * math.cos(turn)))
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return blend(colour, BANK, as_array(mask, 0.8) * 0.7)


def streets(colour):
    verge = new_mask()
    street_lines(ImageDraw.Draw(verge), town.KERB_WIDTH + town.PAVING_WIDTH + 0.9)
    paved = new_mask()
    street_lines(ImageDraw.Draw(paved), town.KERB_WIDTH + town.PAVING_WIDTH)
    paths = new_mask()
    for name, control, width in town.FOOTPATHS:
        polyline, _ = town.resample(town.catmull_rom(control), 0.5)
        stamp_line(ImageDraw.Draw(paths), polyline, width / 2 + 0.25)
    colour = blend(colour, VERGE, as_array(verge, 0.6) * 0.7)
    colour = blend(colour, PAVED, as_array(paved, 0.15))
    return blend(colour, GRAVEL, as_array(paths, 0.3) * 0.85)


def shadows(colour, plots, trees):
    shade = new_mask()
    draw = ImageDraw.Draw(shade)
    for plot in plots:
        left, right, deep = town.FOOTPRINTS[plot["prefab"].replace("Alt", "")]
        draw.polygon(local_polygon(plot, [(left * plot["scale"], 0.5), (right * plot["scale"], 0.5), (right * plot["scale"], deep * plot["scale"] * 0.95), (left * plot["scale"], deep * plot["scale"] * 0.95)]), fill=255)
    church = {"x": town.CHURCH["position"][0], "z": town.CHURCH["position"][1], "yaw": town.CHURCH["yaw"]}
    draw.polygon(local_polygon(church, [(-17.0, -2.4), (15.0, -2.4), (15.0, 10.0), (-17.0, 10.0)]), fill=255)
    for prefab, x, z, scale, yaw in trees:
        radius = metres((2.2 if "Poplar" in prefab or "Fir" in prefab else 3.4) * scale)
        px, pz = to_pixel(x, z)
        draw.ellipse((px - radius, pz - radius, px + radius, pz + radius), fill=170)
    amount = as_array(shade, 1.6)
    return colour * (1.0 - 0.32 * amount[..., None])


def lamp_pool(size=128):
    columns = (numpy.arange(size) + 0.5) / size * 2.0 - 1.0
    radius = numpy.hypot(columns[None, :], columns[:, None])
    falloff = numpy.clip(1.0 - radius, 0.0, 1.0) ** 2.2
    grey = (falloff * 255).astype(numpy.uint8)
    return Image.fromarray(numpy.stack([grey, grey, grey, numpy.zeros_like(grey)], axis=2), "RGBA")


def main():
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    rng = numpy.random.default_rng(5151)
    x, z = landscape.grid(SIZE, METRES)
    base = landscape.macro_colour(x, z)
    fine = (world.fbm(x / 2.5, z / 2.5, 3, 17) - 0.5) * 0.12 + (world.value_noise(x / 0.7, z / 0.7, 19) - 0.5) * 0.06
    colour = base * (1.0 + fine[..., None])
    plots = town.placed_plots()
    colour = streets(colour)
    colour = green(colour, x, z)
    colour = churchyard(colour, x, z)
    colour = allotments(colour, x, z)
    colour = gardens(colour, x, z, plots, rng)
    colour = pond(colour)
    colour = shadows(colour, plots, town.town_trees(plots))
    fade = 1.0 - world.smoothstep(FADE[0], FADE[1], numpy.hypot(x, z))
    colour = blend(base, colour, fade)
    Image.fromarray((numpy.clip(colour, 0.0, 1.0) * 255).astype(numpy.uint8)).save(output / "TownGround.jpg", quality=92, subsampling=0)
    lamp_pool().save(output / "LampPool.png")


if __name__ == "__main__":
    main()
