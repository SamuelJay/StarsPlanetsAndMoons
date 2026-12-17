"""Builds the neighbourhood and landscape models and exports them as FBX.

Usage: blender --background --python build_environment_models.py -- <output_dir> [model ...]
Models: houseA houseB houseC houseD church parade inn trees groves shrubs boundaries terrain roads bridge townprops carfar.
With no model names every model is built.
Inside a live Blender session call build_all(output_dir, names).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import environment_houses  # noqa: E402
import environment_landmarks  # noqa: E402
import environment_landscape  # noqa: E402
import environment_town  # noqa: E402
import environment_vegetation  # noqa: E402
import kit  # noqa: E402

BUILDERS = {}
for letter in environment_houses.HOUSES:
    BUILDERS["house" + letter] = (lambda output_dir, letter=letter: environment_houses.build_houses(output_dir, [letter]))
for landmark in environment_landmarks.LANDMARKS:
    BUILDERS[landmark.lower()] = (lambda output_dir, landmark=landmark: environment_landmarks.build_landmarks(output_dir, [landmark]))
BUILDERS["trees"] = environment_vegetation.build_trees
BUILDERS["groves"] = environment_vegetation.build_groves
BUILDERS["shrubs"] = environment_vegetation.build_shrubs
BUILDERS["boundaries"] = environment_vegetation.build_boundaries
BUILDERS["terrain"] = environment_landscape.build_terrain
BUILDERS["roads"] = environment_town.build_roads
BUILDERS["townprops"] = environment_town.build_props
BUILDERS["carfar"] = environment_town.build_far_cars
BUILDERS["bridge"] = environment_landscape.build_bridge


def build_all(output_dir, names=None):
    kit.clear_scene()
    built = []
    for name in names or list(BUILDERS.keys()):
        built.extend(BUILDERS[name](output_dir))
    return built


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if arguments:
        build_all(arguments[0], arguments[1:] or None)
