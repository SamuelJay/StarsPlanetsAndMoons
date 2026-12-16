# Art Direction (M1.5a look development)

Status: a two-sample proof, not a finished art pass. The home house, one tree type, the street and a few props, plus the Earth seen from space, are in the target style. Neighbour houses, far trees and the sky are still prototype primitives.

## Visual identity: "Storybook Earth"

Warm, hand-made, animated-film-inspired. Soft light, rounded forms, slightly exaggerated proportions, painterly surfaces. Not photoreal, not flat mobile-game plastic.

- Warm key light, cool shadows, gentle contrast. Night is deep blue with pools of warm light, never pure black.
- Shapes are chunky and imperfect: bevelled edges, uneven plaster, foliage in lumpy blobs rather than cards.
- Colour is restrained: cream, terracotta, sage green, brick and wood, with a few saturated accents (red door, flowers, car).

## Local-world principles

- Every surface carries a tileable painterly albedo and a soft normal map, with world-scale UVs (tile size in metres per material) so detail density stays consistent across objects.
- Silhouettes carry the charm: tiled roof courses, bargeboards, a chimney with pots, porch canopy, shutters, window boxes, climbing plants, a rope swing.
- Night is expressed by a separate emissive "night glow" mesh plus a point light, toggled by the existing `LocalView.nightObjects` mechanism. No new lighting code.
- The home keeps its location and orientation: front faces the street (-Z), same footprint and focus point.

## Earth and space principles

- Real imagery, honestly credited (see Sources). Day map, cloud map, night-lights map and an ocean mask, all rolled a quarter turn to match the simulation's longitude convention.
- Three small custom URP shaders in `Assets/Art/Shaders`:
  - `EarthSurface`: day map, terminator softness, warm twilight tint, ocean glint, city lights on the dark side.
  - `EarthClouds`: sun-lit transparent shell.
  - `EarthAtmosphere`: analytic limb glow, blue by day, orange near the terminator.
- `PlanetSphere.asset`: a 256x128 sphere mesh with Unity's UV convention so the imagery is not faceted.
- A star-field dome (`StarField.shader`) under the planet root. The Sun body is HDR so bloom makes it glow.
- Nothing scientific changed: `EarthModel`, `SolarSimulation`, `EarthView` and `JourneyCamera` are untouched.

## How the two styles stay coherent

- One global Volume (`Assets/Art/Grading/StorybookGrade.asset`, scene object `StorybookGrade`): neutral tonemapping, light bloom, mild warm highlights and cool shadows, slight saturation and contrast, a soft vignette. It applies to both the local and space views. The camera has post-processing and SMAA enabled.
- Matching palette: the warm sun and twilight colours in the Earth shaders echo the warm lamp and window glow at home.
- Both views share the same dark blue night.

## Sources and attribution

| Asset | Source | Licence | Credit |
| --- | --- | --- | --- |
| `EarthDay.jpg` | NASA Blue Marble Next Generation, July 2004, topography and bathymetry, 21600x10800 (`https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography-bathymetry/july/world.topo.bathy.200407.3x21600x10800.jpg`) | Public domain (NASA) | NASA Earth Observatory |
| `EarthClouds.jpg`, `EarthNightLights.jpg`, `EarthOceanMask.jpg` | Solar System Scope textures: `8k_earth_clouds.jpg`, `8k_earth_nightmap.jpg`, `8k_earth_specular_map.tif` (`https://www.solarsystemscope.com/textures/`), derived from NASA data | CC BY 4.0 | "Textures: Solar System Scope (CC BY 4.0)" |
| `StarField.jpg` | Solar System Scope `8k_stars_milky_way.jpg`, downsampled to 4096x2048 | CC BY 4.0 | as above |
| Local models and textures | Authored in this repo (`Art/Blender`, `Art/make_local_textures.py`) | Project-owned | n/a |

No purchases, paid dependencies or AI-generated assets. No AI generation provider is configured in this environment.

Credit text must appear in any shipped build's credits screen (not yet built).

## Workflow (replaces the scene builder)

Do not run `Rebuild Home-Earth-Night Scene`; it now asks for confirmation because it overwrites the scene with the old primitives.

- Models: edit `Art/Blender/build_local_models.py` and `kit.py`, then run `blender --background --python Art/Blender/build_local_models.py -- <Assets/Art/Local/Models> [house tree car street garden mailbox lamp cloud]`. After exporting, force-reimport the FBX in Unity (a plain refresh may not pick it up). The prefabs in `Assets/Art/Local/Prefabs` update automatically.
- FBX orientation: the exporter uses `axis_forward=-Z, axis_up=Y`, and `MeshBuilder.finish()` rotates the mesh 180 degrees about Z first so the Blender front (-Y) arrives as Unity -Z with identity root rotation. Keep prefab `Model` children at identity rotation.
- Local textures: `python Art/make_local_textures.py` writes into `Assets/Art/Local/Textures`.
- Earth textures: `python Art/process_earth_textures.py <source_dir> <Assets/Art/Earth>`.
- The scene is edited in place; it is no longer regenerated.

## Verification performed

- Compiles with no new warnings. 20 EditMode tests pass, including a new regression test that samples the ocean mask through the sphere's UVs at eight known land and ocean points (UK, Atlantic, Kansas, Pacific, Australia, Coral Sea, Congo, equatorial Atlantic), so the imagery cannot silently drift from `EarthModel`.
- In play mode the home marker direction and the imagery landmark at 52N, 0E both match `HomeDirection` exactly (0 degrees) with the space view active.
- Day and night at home, day and night in orbit, a partial journey, and a GoToSpace then GoHome round trip were inspected in the real render. Local night objects toggle with simulation time.
- Screenshots: `Docs/Art/`. `before_space_day_approximate.png` is a play-mode recreation of the old procedural Earth using the old PNG, not a stored original capture.

## Remaining gaps

- Neighbour houses, distant trees and the cloud-and-sky treatment are still primitives; the sky is the default procedural skybox with only the cloud puffs replaced.
- One house design and one tree type. A second house variant would sell a neighbourhood.
- Earth imagery is 8K and visibly soft at close range; cloud map is a static real snapshot, not animated. No terrain relief.
- The home marker is a simple glowing dot; a more distinctive location pin would read better at night.
- The Sun is still a flat disc with beam lines.
- Not profiled on mobile. The house is about 30k triangles and the sphere about 65k, plus 27 MB of textures; LODs and texture compression passes are untested.
- No AI image or model generation was available (no provider keys), so all art is procedural or authored in Blender.
