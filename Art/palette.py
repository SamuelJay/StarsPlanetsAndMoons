"""Swatch layout of StorybookPalette.png, the single texture used by every far (LOD1) model.

Far models are exported with one material, FarPalette, and each face's UVs point at the swatch of the material it
would otherwise use, so a distant house or tree is one draw call. make_palette_texture.py fills the swatches with
the average colour of the matching Storybook_* material. Append new names at the end so existing UVs stay valid.
"""

GRID = 8
SWATCH_PIXELS = 8
SIZE = GRID * SWATCH_PIXELS
MATERIAL = "FarPalette"

NAMES = [
    "Plaster", "PlasterRose", "PlasterBlue", "PlasterSage", "Stone", "Brick", "Roof", "RoofSlate",
    "Trim", "Wood", "WoodDark", "Door", "DoorBlue", "DoorMustard", "ShutterGreen", "Glass",
    "Metal", "Paving", "Soil", "Grass", "Hedge", "Bark", "Leaves", "LeavesLight",
    "LeavesDark", "LeavesBlossom", "BlossomPink", "BlossomYellow", "BlossomWhite", "Apple", "MailboxRed", "Kerb",
    "Lane", "Asphalt", "Awning", "AwningGreen", "AwningBlue", "Flint", "Lawn", "Water",
    "Thatch", "CarPaint", "CarPaintBlue", "CarGlass", "Tyre", "Chrome", "Headlight", "TailLight",
]

TINTS = {
    "HouseA": {"Roof": "RoofSlate", "PlasterRose": "Plaster"},
    "HouseB": {"RoofSlate": "Roof"},
    "HouseC": {"RoofSlate": "Roof", "PlasterBlue": "Plaster"},
    "HouseD": {"RoofSlate": "Roof", "PlasterSage": "PlasterRose"},
    "Oak": {"LeavesLight": "LeavesBlossom", "Leaves": "LeavesBlossom", "LeavesDark": "Leaves"},
}


def uv(name):
    index = NAMES.index(name)
    column = index % GRID
    row = index // GRID
    return ((column + 0.5) / GRID, 1.0 - (row + 0.5) / GRID)
