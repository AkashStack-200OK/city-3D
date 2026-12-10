# 3d.city asset library

Reusable art assets collected from [lo-th/3d.city](https://github.com/lo-th/3d.city), sorted into model and texture folders for the Nagpur 3D project. The source project describes itself as MIT licensed; the upstream notice is included in [`LICENSE`](LICENSE), with asset-level notes in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Folder map

| Folder | Contents |
| --- | --- |
| `Buildings/Flats/` | 19 residential building variants (`r_00`–`r_18`) |
| `Buildings/Homes/` | 12 detached house variants (`rh_00`–`rh_11`) |
| `Buildings/Commercial/` | 21 commercial building variants (`c_00`–`c_20`) |
| `Buildings/Industrial/` | 9 industrial building variants (`i_00`–`i_08`) |
| `Buildings/Civic/` | Police, fire, coal, nuclear, stadium, airport and port meshes |
| `Nature/Trees/` | 6 named tree meshes; `Nature/Parks/` has 2 park meshes |
| `Transport/Cars/` | Original 14-part compressed car collection |
| `Transport/City-Vehicles/` | Train, aircraft, ship and helicopter geometry |
| `Roads/` | Notes on the upstream tile-based road system; the road and street tile atlases are in `Textures/Roads/` |
| `Water/` | Notes on the source water system; its normal map is in `Textures/Water/`. The upstream lake/water surface is generated in code, not shipped as a standalone mesh |
| `Textures/` | Building, town, road, terrain, water, vehicle, effects and environment maps, grouped by category |
| `Effects/` | Monster, tornado, explosion and fire meshes |
| `Source/` | Original GLB source packs and the Draco decoder needed to read them |
| `tools/` | `split-glb-catalog.py`, which extracts the named geometry groups from `world.glb` without decoding or changing the mesh data |

The source model includes atlas textures separately from the geometry. Pair building meshes with `Textures/Buildings/building.png`; civic buildings, trees and park pieces use `Textures/Town/town.png`. These atlases retain the UV layouts expected by the source assets. Road/terrain maps and their normal or roughness companions are under `Textures/Roads` and `Textures/Terrain`.

The upstream `world.glb` does **not** contain separate 3D school or hospital meshes. Its school and hospital build entries are tile/atlas based. See `Buildings/Schools/README.md` and `Buildings/Hospitals/README.md` for that source limitation; Nagpur 3D already has the AIIMS hospital scene under `AIIMS/`.

All extracted GLBs use the source mesh names so a caller can select individual variants after loading the group. The extracted architecture is kept in the source's tile units; rescale it for the target scene. GLBs use `KHR_draco_mesh_compression`; configure `DRACOLoader` to use `Source/draco/`. A simple visual catalog is available at [`asset-library-preview.html`](asset-library-preview.html).
