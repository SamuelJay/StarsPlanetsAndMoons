"""Writes TownLayout.json, the placement file the Unity town builder reads.

Usage: python make_town_layout.py <output_file>
Every building, tree and parked car of the town comes from town_layout, the same source the Blender road and prop
builders and the town ground texture use. Positions are Unity world metres; yaw is degrees about +Y.
"""
import json
import sys
from pathlib import Path

import town_layout as town


def placement(group, prefab, x, z, yaw, scale=1.0, lit=False):
    return {"group": group, "prefab": prefab, "x": round(x, 3), "z": round(z, 3), "yaw": round(yaw % 360.0, 2), "scale": round(scale, 3), "lit": lit}


def layout():
    plots = town.placed_plots()
    placements = []
    for plot in plots:
        placements.append(placement("Buildings", plot["prefab"], plot["x"], plot["z"], plot["yaw"], plot["scale"], plot["lit"]))
    church_x, church_z = town.CHURCH["position"]
    placements.append(placement("Buildings", town.CHURCH["prefab"], church_x, church_z, town.CHURCH["yaw"], 1.0, True))
    for prefab, x, z, scale, yaw in town.town_trees(plots):
        placements.append(placement("Trees", prefab, x, z, yaw, scale))
    for prefab, x, z, heading in town.town_cars():
        placements.append(placement("Vehicles", prefab, x, z, heading))
    return {"placements": placements}


def main():
    output = Path(sys.argv[1])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(layout(), indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
