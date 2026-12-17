# Art Direction (M1.5 look development)

Status: M1.5a set the style on the home, one street and the Earth from space. M1.5b completed the look of the whole journey: a connected town, a sky and cloud passage between town and orbit, and an animated Sun (see the M1.5b sections below). It is still look development, not final art.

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
- A star-field dome (`StarField.shader`) under the planet root. The Sun has its own surface and corona shaders (see *Sun (M1.5b)*); bloom makes it glow.
- M1.5a changed nothing scientific. M1.5b added one derived query (`EarthModel.LocalToSimulation`) for the sky and changed no behaviour; see [Architecture notes](ArchitectureNotes.md).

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
| Town layout, town ground, palette, lamp pool, cloud noise and wisps | Generated in this repo (`Art/town_layout.py`, `Art/make_town_layout.py`, `Art/make_town_ground.py`, `Art/make_palette_texture.py`, `Art/make_sky_textures.py`) | Project-owned | n/a |
| Sky, cloud-deck, solar surface and corona shaders, Sun sphere | Written in this repo (`Assets/Art/Shaders`, `StorybookSunBuilder`) | Project-owned | n/a |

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

## Local environment (M1.5b.1)

- Neighbourhood: four house designs (`StorybookHouseA-D`: cross-gable cottage, brick townhouse, turret house, dormer cottage) plus four tint variants. Each prefab has a LOD0 (3.5-5k tris) and a LOD1 (about 200 tris) in one `LODGroup` (0.14 / 0.003) and a separate night-glow child driven by `LocalView.nightObjects`. Neighbours stay simpler than the home cottage. 30 are placed with irregular spacing on both sides of the main road and along the cross lane; the south side keeps the camera path clear.
- Vegetation: oak, poplar and fir (each with a LOD1), a blossom oak variant, merged-clump groves (broadleaf, conifer, hedgerow) for woods and field edges, shrubs, hedge and fence. Groves, hedges, fences and shrubs use a cull-only `LODGroup`.
- Landscape: one polar terrain mesh (5 km radius, about 28k tris) shaped by `Art/world_layout.py`, with a 2048 macro map (fields, hedgerows, woods, forests, river, hills tint) and a small tiled detail albedo and normal. Roads, a lane and a humpback bridge follow the same height function. The existing 40 km ground plane is kept as horizon fill, 2 m below the terrain so the two never fight. Fog and haze are unchanged `LocalView` behaviour.
- Layout is a data table in the scene, not a generator. `world_layout.py` is the single source for terrain heights, the road and lane curves and the wood and river positions, so the macro texture and the mesh cannot drift apart.
- Regenerate: `blender --background --python Art/Blender/build_environment_models.py -- <Assets/Art/Local/Models> [houseA..houseD trees groves shrubs boundaries terrain roads bridge]`, then `python Art/make_local_textures.py <out> [names]` and `python Art/make_landscape_textures.py`. Force-reimport the FBX in Unity. Materials are `Storybook_*` in `Assets/Art/Local/Materials`; the landscape assets are in `Assets/Art/Landscape`.
- Clouds: the puff mesh dropped from 2880 to 720 tris (about 259k to 65k across 90 clouds).

### Cost census (edit-time CPU census of frustum-visible renderers after LOD selection, 10:00; not GPU timing)

| View | Draws before | Draws after | Tris before | Tris after |
|---|---|---|---|---|
| Home | 240 | 277 | 192k | 197k |
| Zoom 0.34 | 309 | 447 | 163k | 192k |

The home cottage (about 110k tris) dominates both. The draw rise is the multi-material houses and the vegetation; the SRP Batcher and a shared material set (44 unique) keep state changes low, but this is unmeasured on a device. Android is not verified.

## Town (M1.5b)

- One connected market town of about 70 houses (the four house designs and their tints), a church with churchyard and lychgate, a shop parade, an inn, a village green with pond, bandstand, playground, memorial and telephone box, and allotments. The streets (High Street, Church Lane, Church Street, Back Lane, Green Loop, Orchard Close, Mill Lane) curve gently but stay readable from above; footpaths and back gardens join them. Countryside, woods and lanes continue past the 300 m town edge.
- The home cottage keeps its plot, orientation and the camera's focus. A corridor south of the home (`town_layout.CAMERA_CORRIDOR`) is kept clear, so the camera path never meets a building or tree.
- `Art/town_layout.py` is the single source: the Blender road builder, the town ground texture (`TownGround.jpg`, with kerbs, paving, gardens and green) and the Unity placement file (`Assets/Art/Town/TownLayout.json`) all read it. Plots are checked for overlap and garden clearance before they are written.
- Cost control: houses have a palette-textured middle LOD and a far LOD; parked cars have a palette far LOD; small props and boundaries are culled by screen height. Far versions share one 64 px palette texture (`StorybookPalette.png`, material `Storybook_FarPalette`), so distant buildings batch well. Street lamps light the pavement with a small premultiplied light-pool decal rather than extra real-time lights.
- Night uses the existing `LocalView.nightObjects` mechanism (window, porch and lamp glow children); no new lighting code.

## Sky and atmospheric journey (M1.5b)

- `StorybookSky.shader` replaces the procedural skybox. It is driven by global values that `LocalView` sets every frame from the simulation: Sun direction, daylight and twilight weights, camera altitude and the home's local-to-space rotation. Day is a blue gradient with a soft Sun disc and halo; sunset adds a warm glow towards the Sun; night shows the same star map as the planetary view, rotated by `EarthModel.LocalToSimulation`, so the stars turn with the Earth.
- Fog gains a high-altitude haze term, so the town fades into a blue-grey atmosphere as the camera rises.
- Ascent: a cloud deck of three thin layers (950, 1250 and 1550 m, `CloudDeck.shader`) is lit by the main light and ambient, warms at twilight and fades out once the camera is above it. At the handoff a screen-space veil of drifting cloud wisps covers the swap between the local and planetary representations. On the planetary side a haze overlay and an upper-sky tint on the star field clear with altitude, so the camera emerges from blue atmosphere into black space as the curvature appears.
- All of it is a function of simulation state and `Zoom` only (`AtmosphereView`), so descent, reverse time, pausing and changing time mid-journey all look consistent. No volumetrics or extra cameras: two small textures, three quads and two UI images.

## Sun (M1.5b)

- `SolarSurface.shader` on a 96x48 sphere: slowly rotating granulation and supergranule cells, sunspots with penumbrae in two latitude bands, bright faculae towards the limb, limb darkening from a white-gold centre to an orange edge, and a gentle brightness variation.
- `SolarCorona.shader` on one camera-facing additive quad: a streamered corona, a thin chromosphere rim, prominences and an occasional short flare. Each feature has its own strength (zero disables it); the flare period and chance are tunable. Everything is illustrative and much less intense than the real thing.
- The yellow Sun beam lines are hidden by default. Tick *Show Sun Beams* on `EarthView` (`PlanetRoot`) to show them; they still follow the simulated Sun direction.
- The Sun's look affects no lighting, shadows or simulation state; the planetary Sun light and the local Sun are unchanged.

## Reproducing the M1.5b assets

- Town: edit `Art/town_layout.py`, then `python Art/make_town_layout.py`, `python Art/make_town_ground.py` and, if palette colours change, `python Art/make_palette_texture.py`. Models: `blender --background --factory-startup --python Art/Blender/build_environment_models.py -- <Assets/Art/Local/Models> [houseA..houseD church parade inn trees groves shrubs boundaries terrain roads bridge townprops carfar]`, then force-reimport the FBX. In Unity run *Stars, Planets and Moons > Town > Configure Town Assets* (LODs, far-palette and parked-car prefabs), then *Town > Apply Town Layout* (replaces only the town placements).
- Sky: `python Art/make_sky_textures.py <Assets/Art/Sky>`, then *Atmosphere > Apply Atmosphere Rig* (materials, skybox, cloud deck, veil, haze and `AtmosphereView` wiring).
- Sun: *Sun > Apply Sun Look* (Sun sphere, surface and corona materials, beam wiring). Material values are kept if the materials exist.
- These menus edit the open scene in place; save the scene afterwards. Do not run *Rebuild Home-Earth-Night Scene*.

## M1.5b measurements

Editor play mode, PC quality, 564x317 game view, 10:00, time paused. Unity Profiler Render counters for the whole rendered frame (shadows and depth included). These are editor counts, not GPU timings, and not measured on Android.

| View | Before: draws / SetPass / tris / shadow casters | After |
|---|---|---|
| Home (zoom 0) | 1335 / 74 / 950k / 593 | 1166 / 64 / 1.32M / 478 |
| Zoom 0.22 | 1612 / 54 / 648k / 4 | 804 / 58 / 943k / 4 |
| Zoom 0.36 | 1190 / 46 / 424k / 4 | 818 / 46 / 679k / 4 |
| Zoom 0.46 (cloud handoff) | not measured | 699 / 43 / 753k |
| Space (zoom 1) | 42 / 35 / 266k / 0 | 37 / 35 / 273k / 0 |

- The town is much larger, but draw calls fell, mostly from far and middle LODs, the shared palette and cars that were 7 materials each without a LOD. Triangles rose with the extra buildings; at home the cottage (about 110k) is still the largest single cost.
- New texture memory is about 3.5 MB on PC (town ground 2048 DXT1, two 512 DXT5 cloud textures, lamp pool, palette). The sky reuses the existing star map. Android compression formats are not set up or checked.
- Shader cost: the sky does a few ALU-only gradients and samples the stars only where they are visible; the cloud deck does four texture taps per pixel on three layers (the main overdraw cost during ascent); the Sun shaders are procedural noise on a small area of the screen.
- Screenshots: `Docs/Art/m15b_before_*` and `m15b_after_*`. Pairs share the time of day and zoom, except the orbit pair (zoom 0.58 before, 0.60 after).

## M1.5b verification

- Compiles with no new warnings; 21 EditMode tests pass (new: `LocalSkyFrameAgreesWithThePlanetaryView`). The scene loads with no missing scripts, prefabs, materials, meshes or unassigned references.
- Inspected in the real render: the town from the ground and during the ascent by day and night; the sky at day, sunset and night; the cloud passage by day, at twilight and at night in both directions; the planetary side up to space; the Sun at 10:00 and 22:00 with the beams off and on, plus a forced flare.
- Live round trip with time running forward (1.5 h/s) out to space and in reverse (-2 h/s) back home: the home marker stayed exactly on `HomeDirection`, the Sun body on `SunDirection`, and the home arrived in pre-dawn darkness matching the simulated time. No errors were logged.

## Remaining gaps

- Terrain rolling is not faded at the 5 km rim; distant fields are texture-only and flat colour at altitude. No farm buildings are placed along the lanes yet.
- Zoom 0.30-0.40 can show repeated tree blobs; the house LOD1 and tree LOD1 transitions have no fade.
- Earth imagery is 8K and visibly soft at close range; cloud map is a static real snapshot, not animated. No terrain relief.
- The home marker is a simple glowing dot; a more distinctive location pin would read better at night.
- The cloud deck is flat layers: a camera that leaves the guided path would see their edges. Cloud cover does not move with weather or the planetary cloud map.
- The Sun's corona is a billboard; very close or grazing views would show that.
- Not profiled on mobile. The house is about 30k triangles and the sphere about 65k, plus 27 MB of textures; LODs and texture compression passes are untested.
- No AI image or model generation was available (no provider keys), so all art is procedural or authored in Blender.
