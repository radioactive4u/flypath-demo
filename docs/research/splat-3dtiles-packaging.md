# Optional 3D Tiles path beside RAD

[splat-rad-packaging.md](splat-rad-packaging.md) is still the default. A trained splat becomes one `.rad`, and `splat/viewer.html?url=` streams it. This note is the other packaging, for the case where CesiumJS has to open the same asset.

Use RAD when one Gaussian-Splat-Lite page is enough. Use 3D Tiles when that page and CesiumJS must share one folder. On the measuring-tape sample the two packages are about the same size, and 3D Tiles adds `3d-tiles-renderer` plus a splat plugin. It is not the smaller or the simpler path. It is the shared one.

| | RAD | 3D Tiles |
|---|---|---|
| When | Default. One model, GSL only. | Same model must also open in CesiumJS. |
| File | One `.rad` (or a `.rad` plus `.radc` pages). | `tileset.json`, `build_summary.json`, and `tiles/{level}/{x}.glb`. |
| Viewer | `viewer.html?url=` | `viewer.html?tileset=` and `cesium-check.html?tileset=` |
| What reads it | Gaussian-Splat-Lite. Cesium cannot. | GSL via the plugin below, and CesiumJS 1.135 or newer. |
| HTTP | Range (206) for a single `.rad`. | Whole-file GET. Range is not required. CORS still is. |
| Georeference | `placeInLocalEnu()` on the mesh. Keep coordinates small. | Root transform on the tileset (`--coordinate` or `--transform`). |

## Where the 3D Tiles support actually lives

`gaussian-splat-lite@1.6.2` does not implement 3D Tiles. A search of that npm package (the published tarball, not the git repo) finds no `tileset`, `3D Tiles`, or `KHR_gaussian_splatting`. The README's streaming formats are RAD, SOG, and LCC2. The 3 Nov 2026 box test recorded the same absence in `1.6.2` and at Gaussian-Splat-Lite git HEAD `9f8d156`.

The X post that says GSL supports 3D Tiles ([3 Nov 2026, 14:00 UTC](https://x.com/lyzzz97/status/2117618008629858586)) is about the companion packages, not code inside GSL:

- Reader: [`3d-tiles-rendererjs-3dgs-plugin@0.3.1`](https://www.npmjs.com/package/3d-tiles-rendererjs-3dgs-plugin) (Apache-2.0), a plugin for NASA-AMMOS [`3d-tiles-renderer@0.5.4`](https://github.com/NASA-AMMOS/3DTilesRendererJS). Peers are `gaussian-splat-lite@^1.6.0` and `three@>=0.187.0`. It reads glTF/GLB tiles with `KHR_gaussian_splatting`, SPZ-compressed (`KHR_gaussian_splatting_compression_spz_2`) and, since 0.3.1, uncompressed (sRGB only). It also reads optional `EXT_splat_opacity`.
- Writer: [`3dgs-ply-3dtiles-converter@0.6.5`](https://www.npmjs.com/package/3dgs-ply-3dtiles-converter) (Apache-2.0, Node `>= 18`). Default output is an explicit 3D Tiles 1.1 tileset of SPZ-compressed GLB tiles, with simplified LOD parents. `--coordinate "[lat,lon,h]"` writes an east-north-up root transform.

CesiumJS treats a GLB as splats only when the tileset requires both `KHR_gaussian_splatting` and `KHR_gaussian_splatting_compression_spz_2` through `3DTILES_content_gltf.extensionsRequired`. That check is `GaussianSplat3DTileContent.tilesetRequiresGaussianSplattingExt` in Cesium 1.147. Uncompressed `KHR_gaussian_splatting` tiles are not routed to Cesium's splat renderer, even though the GSL plugin can read them. Cesium marks the support experimental. The old draft extension `KHR_spz_gaussian_splats_compression` was removed in Cesium 1.135 (1 Nov 2025). Use Cesium 1.135 or newer. This repo's check page pins 1.147.0.

The converter's default is the shared format. `splat/build_3dtiles.sh` does not pass a flag that would drop the SPZ compression.

## Versions pinned here

| Item | Pin |
|---|---|
| `splat/build_3dtiles.sh` | `3dgs-ply-3dtiles-converter@0.6.5` |
| `splat/viewer.html` import map | `gaussian-splat-lite@1.6.2`, `three@0.187.0`, `3d-tiles-renderer@0.5.4`, `3d-tiles-rendererjs-3dgs-plugin@0.3.1` |
| `splat/cesium-check.html` | CesiumJS `1.147.0` from jsDelivr |
| `splat/build_rad.sh` | unchanged, `gaussian-splat-lite@1.6.1` |

The viewer moved from 1.6.1 to 1.6.2 because that is the current release and the plugin asks for `^1.6.0`. 1.6.1 would also satisfy the peer range. Three.js stays 0.187.0. RAD conversion stays on 1.6.1, the version [the RAD note](splat-rad-packaging.md) measured.

## Commands

```bash
splat/build_3dtiles.sh scene.ply out/scene
splat/build_3dtiles.sh scene.ply out/scene --coordinate "[50.0000,-117.0000,500]"
splat/build_3dtiles.sh scene.ply out/scene \
  --coordinate "[50.0000,-117.0000,500]" --max-leaf-limit 5000
```

The script checks Node `>= 18`, then runs:

```bash
npx --yes 3dgs-ply-3dtiles-converter@0.6.5 \
  <input.ply> <output_dir> [flags...] --no-open-inspector
```

`--no-open-inspector` is always last, so a batch run does not launch `3dtiles-inspector`. The converter deletes `output_dir` before writing. Other flags, including `--max-leaf-limit` and `--transform`, are forwarded. `--coordinate` and `--transform` are mutually exclusive in the converter.

The script prints the GLB count, the summed GLB bytes, `tileset.json` bytes, and the directory total. It exits if `tileset.json` does not require both Cesium splat extensions.

Preview with the same local server as RAD. It already answers Range for `.rad`. For tiles it sends `application/json` for `.json`, `model/gltf-binary` for `.glb`, and `Access-Control-Allow-Origin: *`.

```bash
python3 splat/serve_rad.py --port 8767 --directory splat
# http://127.0.0.1:8767/viewer.html?tileset=out/scene/tileset.json&backend=webgl
# http://127.0.0.1:8767/cesium-check.html?tileset=out/scene/tileset.json
# http://127.0.0.1:8767/viewer.html?url=scene.rad
```

`?tileset=` wins if `?url=` is also set. A typed URL whose path ends in `tileset.json` is opened as a tileset. `?url=` is otherwise unchanged: `.rad` streams, `.ply` and `.spz` load whole. `?backend=webgl` forces WebGL2. The page still requests WebGPU first.

`cesium-check.html` calls `Cesium3DTileset.fromUrl` and `viewer.flyTo` (duration 0, so a headless check lands immediately). No Ion token is set. The viewer is constructed with `baseLayer: false`, `baseLayerPicker: false`, `geocoder: false`, and `terrainProvider: new Cesium.EllipsoidTerrainProvider()`, so it does not request Ion imagery or world terrain. The globe is a flat base colour on the WGS84 ellipsoid.

For an ECEF tileset the GSL page reads the root bounding sphere (the renderer applies the root transform) and moves the camera onto that centre, in the local east-north-up frame. A tileset with no root transform stays near the scene origin and is framed the same way. In Cesium, a tileset with no root transform is at the Earth's centre. A tileset Cesium can place on a map needs the root transform.

## Georeferencing

`--coordinate "[lat,lon,h]"` is WGS84. `h` is ellipsoidal. BC LiDAR heights are CGVD2013 orthometric, so add the geoid separation (CGG2013a) before placing. This repo does not compute that offset.

The converter reads PLY header comments for the source axes. A header with `Vertical Axis: z` becomes `z_up`. A gsplat / COLMAP PLY with no such comment is treated as the GraphDECO default (`+Y` down, `+Z` forward). That frame is not level or north-up. Align it to east-north-up first (a similarity from GCPs or LiDAR), then use `--coordinate`. Or pass the alignment as `--transform`, 16 column-major numbers in tile coordinates. `npx 3dtiles-inspector` can nudge a transform after the fact; the wrapper does not open it.

EPSG:2955 is NAD83(CSRS) UTM zone 11N. Cesium and the converter assume WGS84. The two datums differ by roughly a metre or two in BC. That is an estimate and was not measured here. Convert with pyproj to the frame you want before putting splats on LiDAR.

The large translation lives in the tileset root transform (float64 in the JSON and in Cesium). Splat positions stay small. That is the same rule as `placeInLocalEnu()` in the RAD path. Do not bake an absolute UTM easting into the PLY.

## Recheck while adding this path

4 Nov 2026, 00:10–00:15 UTC. Same machine class as the RAD note: Linux 6.12, no GPU, Google Chrome 156.0.8078.47 headless via puppeteer-core 24.15.0, `--use-angle=swiftshader --enable-unsafe-swiftshader`. Node v22.23.4. The sample was downloaded at runtime and is gitignored.

| | |
|---|---|
| Sample | [https://dx.gl/splat/measuring_tape.ply](https://dx.gl/splat/measuring_tape.ply) |
| Licence | CC0-1.0. Same object as the RAD note (DX.GL dataset, source mesh Poly Haven). |
| sha256 | `4c8816024227b5c8295dbfa1c5b4522b5f22f557ebbe0c38a32b069e42eead03` |
| Input | 4,829,904 bytes, 19,469 splats, SH3, `Vertical Axis: z` |
| Command | `build_3dtiles.sh …/measuring_tape.ply …/tape-placed --coordinate "[lat,lon,h]" --max-leaf-limit 5000` (a southern BC example coordinate; the site pin is not in this snapshot) |
| Source axes | `z_up`, from the PLY comment |
| Splats kept | 19,451. Opacity filter 0.05 dropped 18. |
| Tiles | 13 GLBs. Depth 2 in the logical tree (1 + 4 + 8), 5 physical levels. |
| GLB bytes | 1,410,200 |
| tileset.json | 4,032 bytes. `asset.version` `1.1`. `extensionsRequired`: both Cesium splat extensions. |
| Directory total | 1,421,677 bytes on the warm run, including `build_summary.json` |
| Converter "total" | 599 ms on the first run, 748 ms on the warm run (the tool's own `total done`) |
| Wrapper wall | 2.522 s first (`npx` still starting), 1.098 s warm |
| Root translation | ECEF from the coordinate passed to `--coordinate`. The pin used for this check is not in this snapshot. |

`serve_rad.py` on 127.0.0.1:8767:

| Request | Status | Content-Type |
|---|---|---|
| `GET tileset.json` | 200 | `application/json` |
| `GET` a `.glb` with `Range: bytes=0-15` | 206 | `model/gltf-binary` |
| `GET` the `.rad` with `Range: bytes=0-15` | 206 | `application/octet-stream` |

Every response included `Access-Control-Allow-Origin: *`. The tile loads in the viewers were whole-file GETs (200, then 304). The Range check above only confirms the type is right if a client does send Range.

Headless Chrome, WebGL2 forced on the GSL page (`?backend=webgl`):

| Page | Result |
|---|---|
| `viewer.html?tileset=…/tape-placed/tileset.json&backend=webgl` | `WebGL2 · 3D Tiles · tiles loaded 13 · activeSplats 19,451 · ecef`. The camera sat on the tileset's ECEF centre. The tape measure is on screen. Console: `TilesRenderer: tiles versions at 1.1 or higher have limited support`. Loading still finished. |
| `cesium-check.html?tileset=…/tape-placed/tileset.json` | Anchor and bounds matched the coordinate passed to `--coordinate`. `content ready 13`, `tilesLoaded true`, no Ion token. Sum of `pointsLength` over those 13 ready tiles is 34,040, because parent LOD tiles are ready as well as the leaves. The GSL viewer counts the selected leaves, 19,451. The tape, including the yellow button and the "3m" label, is on the ellipsoid. |
| `viewer.html?url=…/measuring_tape.rad&backend=webgl` | `WebGL2 · RAD · 16,382 splats visible · … gaussian-splat-lite@1.6.2`. The `.rad` is the 1.6.1 builder output, 1,400,944 bytes, the same size as the 2 Nov RAD note. 16,382 is the detail this camera selected (the 2 Nov note, on 1.6.1, reported 16,308 from a different framing). |

WebGPU was not run again. The 3 Nov box test, on this class of VM, found Chrome's SwiftShader WebGPU adapter and then a GSL failure (`createBuffer failed, size (4) is too large for the implementation when mappedAtCreation == true`). A plain-PLY `SplatMesh` control failed the same way, so the failure is the environment, not 3D Tiles. With no adapter, `WebGPURenderer` falls back to WebGL2 and the tileset loads. This recheck forced WebGL2 and did not repeat the SwiftShader WebGPU failure.

Size, this object only: PLY 4,829,904 bytes; one-level SPZ GLB was 740,968 bytes in the 3 Nov test (no `--max-leaf-limit`); this 13-tile LOD tileset is 1,410,200 bytes of GLBs; the RAD file is 1,400,944 bytes. RAD and this LOD tileset match closely here. That is one 20k-splat object, not a general result.

## Earlier box test, 3 Nov 2026

A read-only run the same day, before this path existed, also converted the tape and a 1,000,000-splat synthetic cloud. Those commands and numbers are the source for the "GSL has no 3D Tiles code" conclusion and for the WebGPU failure above. They were not all repeated while landing this change. The tape-placed row was repeated; the bytes match.

| Run | Converter "total" | Wall | Splats out | Tiles | GLB bytes | tileset.json |
|---|---|---|---|---|---|---|
| tape, local, defaults | 180 ms | 0.244 s | 19,451 | 1 | 740,968 | 668 B |
| tape, placed example, `--max-leaf-limit 5000` | 553 ms | 0.620 s | 19,451 | 13 | 1,410,200 | 4,032 B |
| `--self-test` 1M, local | 9,561 ms | 10.484 s | 1,000,000 | 87 | ≈31.8 MB | — |
| same 1M PLY, placed example | 8,625 ms | 8.764 s | 1,000,000 | 87 | 31,786,996 | 22,824 B |

That run's viewers, served by `serve_rad.py`, on WebGL2: the tape and the 1M tileset both loaded locally and at the example ECEF placement (GSL active splats 19,451 for the tape; LOD-selected counts for the 1M set). Cesium 1.147.0 put the placed tilesets on the example coordinate (the 1M set reported a nearby bounds centre). The unplaced tape rendered at the Earth's centre in Cesium (about 6,363 km below the surface). The GSL page rendered an unplaced tileset at the scene origin. The only GSL warning was the 3D Tiles 1.1 limited-support line.

The same run checked that ECEF translation against an independent WGS84 geodetic-to-ECEF calculation. It matched to 0.1 mm.

## Caveats

- RAD stays the default. Do not switch a single-model preview to 3D Tiles for size. On this sample it was not smaller once the LOD tree was forced, and it pulls in two extra libraries.
- Cesium needs the SPZ extension declared on the tileset. The GSL plugin will also read uncompressed KHR tiles. Those are not the shared asset.
- `EXT_splat_opacity` v2 is on by default. The plugin can use it. Cesium ignores it and uses the SPZ coverage boost, so coarse LODs can differ slightly in softness.
- `--coordinate` height is ellipsoidal. CGVD2013 needs the geoid offset. NAD83(CSRS) versus WGS84 is about a metre or two in BC, unmeasured here.
- A raw gsplat / COLMAP PLY is not east-north-up. Align it, or pass `--transform`, before trusting a map placement.
- Node `>= 18` for the converter. The GSL viewer still wants a browser with WebGL2 or a working WebGPU device. This VM's SwiftShader WebGPU path is not that device.
- Generated tilesets, `.glb` files, and `build_summary.json` are gitignored. Fetch the sample at runtime. Do not commit a tileset.
