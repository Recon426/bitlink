# The Last New Year's Party

A small first-person environment for **Godot 4.7** (Forward+). A suburban house on the night of 31 December 1999, found a quarter of a century later: the table is still laid, the banner still hangs, and nobody left. There are no enemies, objectives or on-screen markers. You walk, look and listen.

## Run it

1. Install [Godot 4.7.x](https://godotengine.org/download) (standard build). A Vulkan or Direct3D 12 graphics card is required.
2. In the project manager choose **Import**, and pick `last-new-years-party/project.godot`. The first import compresses all textures and takes a few minutes.
3. Press **F5**. The first launch also compiles shaders, so give it a moment.

| Control | |
|---|---|
| Mouse, WASD | look, walk |
| Shift / Ctrl / Space | run / crouch / jump |
| F | flashlight |
| Right mouse button | look closely (zoom with shallow depth of field) |
| Esc | menu: graphics, volume, mouse sensitivity, leave |
| F1 to F4 | graphics: Low, Medium, High (default), Ultra |
| F10 | frame-time readout |

## What to look for

Nothing is explained in words. The clock over the fireplace, the calendar in the kitchen, the note by the telephone, the camera on the coffee table, where each person was and what they were reaching for. Water still runs in the garden because the fountain is fed by a spring on the slope behind it; follow the stone channel uphill.

## How it is put together

| Folder | |
|---|---|
| `scenes/main.tscn` | the finished world, open and edit it normally |
| `scripts/` | player, quality presets and menu, mirrored reflection camera, wind and sound mixing |
| `shaders/` | all surface, foliage, water and cloth shaders |
| `assets/`, `audio/` | see [ASSETS.md](ASSETS.md) for sources and licences |
| `tools/` | Python and Blender generators for every original asset |
| `pipeline/` | import hook, world builder, screenshot tool, walk-through test |

`scenes/main.tscn` is written by `pipeline/build_world.gd`. Editing the scene by hand is fine, but running the builder again replaces it.

### Where each technique lives

| Technique | Where |
|---|---|
| Recursive trees | `tools/blender/trees.py` (`Tree.grow`), leaf cards near and thinned cards beyond 24 m |
| Alpha-masked foliage, backlighting, wind | `shaders/foliage.gdshader`, `leaf_geo.gdshader`, `grass.gdshader`, `wind.gdshaderinc` |
| Procedural PBR, triplanar, height blending, vertex painting, edge wear, moss, dirt | `shaders/surface_body.gdshaderinc`, `surface_tri.gdshader`, `wall.gdshader`, `terrain.gdshader` |
| PCSS soft shadows | sun with an angular size (0.7 degrees), so penumbrae widen with distance |
| Ambient occlusion | Godot's SSAO, plus baked AO in textures and vertex colours |
| Planar reflections | `scripts/planar_reflection.gd`: a mirrored camera, sampled in `water_basin.gdshader` |
| Flow maps, Fresnel, refraction, foam, ripples from each stream | `shaders/water_basin.gdshader`, `basin_flow.webp` |
| Caustics | `shaders/stone_wet.gdshader` |
| GPU particles | `Particles` in the scene: mist, droplets, splashes, dust, pollen, falling leaves, insects, falling grit |
| Volumetric fog and light shafts | environment fog plus a fog volume in every room |
| Global illumination, reflections | SDFGI, sky HDRI, screen-space reflections, one box-projected probe per room |
| Glow, AgX tone mapping, grading, TAA | `Lighting/Environment`; no lamp or screen in the house emits light |
| Scattering | `tools/scatter.py`: density fields for sun, shade, walls, water, footpaths and cracks, saved as MultiMeshes |

### Rebuild from source (optional)

Needs Python 3.13 with `bpy numpy pillow scipy scikit-image fast-simplification`. Run the generators in `tools/` and `tools/blender/`, then `tools/layout.py`, `tools/scatter.py`, and finally, with a graphics driver available:

```
godot --path . --import
godot --path . -s res://pipeline/build_world.gd
godot --headless --path . --fixed-fps 60 -s res://pipeline/walk_test.gd
godot --headless --path . --fixed-fps 60 -s res://pipeline/system_test.gd
```

## Performance

Budgeted for 1080p on an RTX 3060 at High, but **not yet measured on a real graphics card**: development used a software renderer. At High, typical views draw 5 to 7 million triangles plus about 6 million for shadows. Press F10 for frame times, and F1 or F2 for a lighter preset.

## Screenshots

Rendered with the software renderer, in `docs/screenshots/`.
