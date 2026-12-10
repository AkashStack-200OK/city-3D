# Third-party notices

The GLB models, texture maps and Draco decoder in this folder are from [lo-th/3d.city](https://github.com/lo-th/3d.city), upstream revision `60fc6de2451ac6cf4df211a7cdae6c55c97e73c7` (branch `gh-pages`). The upstream repository identifies itself as MIT licensed; its MIT license is retained in [`LICENSE`](LICENSE).

The grouped `elements.glb` files under `Buildings/`, `Nature/`, `Transport/City-Vehicles/` and `Effects/` are filtered subsets of `Source/models/world.glb`. They keep the selected source mesh names and Draco-compressed geometry; the catalog tool removes unused nodes and the source-wide display scale. The original `world.glb`, `cars.glb`, and required Draco decoder files remain under `Source/`.

The repository also contains a separate `COPYING` notice for its Micropolis simulation code (GPLv3 and additional terms). That simulation code is not included in this asset library. UI images, LUT presets, audio and game source code were left out because they are not reusable city geometry/material assets for this request.
