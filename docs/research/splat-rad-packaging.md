# Package a trained splat as RAD and stream it

The capture plan in [splat-capture-research.md](splat-capture-research.md) ends at photographs. This note is the step after training: a gsplat `.ply` (or `.spz`) becomes a `.rad` file, and a static page streams that file. Nothing here talks to a cloud account.

Pipeline this sits in:

1. DJI Mini 5 Pro stills (see the capture plan).
2. Alignment with COLMAP / GLOMAP.
3. Training with gsplat, which writes a `.ply`.
4. **This step.** `splat/build_rad.sh` runs Gaussian-Splat-Lite's `gsl-build-lod`.
5. Upload the `.rad` to DigitalOcean Spaces and open it with `splat/viewer.html`.
6. Later, place that splat on BC LiDAR in EPSG:2955 (UTM zone 11N). The viewer only has a placement stub. It does not load terrain.

Library: [Gaussian-Splat-Lite](https://github.com/WilliamLiu-1997/Gaussian-Splat-Lite) `1.6.1`, Apache-2.0, npm package `gaussian-splat-lite`. Docs used: the README, [docs/BuildRad.md](https://github.com/WilliamLiu-1997/Gaussian-Splat-Lite/blob/main/docs/BuildRad.md), [docs/RadStreamScheduler.md](https://github.com/WilliamLiu-1997/Gaussian-Splat-Lite/blob/main/docs/RadStreamScheduler.md), and the GIS paragraph in [docs/SplatMesh.md](https://github.com/WilliamLiu-1997/Gaussian-Splat-Lite/blob/main/docs/SplatMesh.md). The conversion pin is `GSL_VERSION` in `splat/build_rad.sh` (`1.6.1`). The viewer import map is `gaussian-splat-lite@1.6.2` (bumped with the optional 3D Tiles path; see [splat-3dtiles-packaging.md](splat-3dtiles-packaging.md)). Three.js stays `0.187.0`, the version the package declares as its peer.

## What the conversion does

`gsl-build-lod` reads a `.ply` or `.spz` and writes one `.rad` with levels of detail. A single `.rad` streams if the server honours HTTP Range. `--rad-chunked` instead writes a small header plus sibling `.radc` pages, which must be hosted in the same directory.

Defaults, left as the tool ships them unless you pass a flag:

| Flag | Default | What it changes |
|---|---|---|
| SH codebook | on, 10 iterations | Each splat stores an index into a shared codebook (up to 262144 entries per SH band). `--no-cluster-sh` stores coefficients directly. `--cluster-sh=N` changes the iteration count. |
| `--max-sh` | `3` | Highest spherical-harmonic degree kept. `--max-sh 0` keeps base colour only and writes no codebook. SH4 inputs are truncated to this cap. |
| `--memory-budget` | `4` GiB | RAM target for the whole conversion, workers included. Minimum `1`. Quality does not change. A lower target can use more temporary disk. |
| `--temp-dir` | system temp | Working files live in a `gsl-build-rad-*` folder and are removed when the run finishes. |
| `--lod-base` | `1.75` | Spacing between detail levels (`1.1`–`16`). This does not drop input splats. |
| `--rad-chunked` | off | Header plus `.radc` pages instead of one file. |

Splats with NaN or infinite values, or a zero rotation, are skipped. The output directory must already exist. An existing `.rad` (and matching `.radc` files) is never overwritten.

Conversion is lossy. Positions, scales, base colour, and the LOD tree are quantized, and each splat's view-dependent colour is the nearest codebook entry, so highlights and reflections can soften. The codebook is the default here on purpose; turn it off when a scene's specular colour matters more than file size.

## How to run

Node.js `>= 22.12` is required (`engines` on `gaussian-splat-lite@1.6.1`). No Rust build.

```bash
splat/build_rad.sh scene.ply -o scene.rad
splat/build_rad.sh scene.ply -o scene.rad --memory-budget 8 --temp-dir /fast/rad
splat/build_rad.sh scene.ply -o scene.rad --no-cluster-sh
splat/build_rad.sh scene.ply -o scene.rad --max-sh 0 --rad-chunked
```

The script checks the Node version, then runs:

```bash
npx --yes --package gaussian-splat-lite@1.6.1 gsl-build-lod <input> -o <output> [flags...]
```

Preview the result with a server that answers Range. Python 3.12's `python3 -m http.server` ignores Range and returns 200 for the whole file; the loader then stops with "server ignored Range". `splat/serve_rad.py` returns 206.

```bash
python3 splat/serve_rad.py --port 8767 --directory /path/with/viewer/and/rad
# http://127.0.0.1:8767/viewer.html?url=scene.rad
```

`viewer.html` is a single file. It loads Three.js `0.187.0` and `gaussian-splat-lite@1.6.2` from jsDelivr (no Vite build). `?url=` may be a `.rad`, `.ply`, or `.spz`. A `.rad` goes through `RadStreamScheduler` (splat budget 3,000,000 unless `?budget=` is set). A `.ply` or `.spz` is a `SplatMesh`. The page asks for WebGPU and uses the renderer's WebGL2 backend when WebGPU is missing; `?backend=webgl` forces that backend. There is also an "Open file" control. An optional `?tileset=` mode for 3D Tiles is documented in [splat-3dtiles-packaging.md](splat-3dtiles-packaging.md). RAD remains the default.

Query `east`, `north`, `up`, and `yaw_deg` call `placeInLocalEnu()` in the page. Those values are metres in a local east-north-up frame, not absolute UTM. See below.

## Test on 2 Nov 2026

The sample was downloaded at runtime and was not committed.

| | |
|---|---|
| Sample | [https://dx.gl/splat/measuring_tape.ply](https://dx.gl/splat/measuring_tape.ply) |
| Licence | CC0-1.0. DX.GL multi-view dataset ([manifest](https://huggingface.co/datasets/dxgl/multiview-datasets/resolve/main/manifest.json), object "Measuring Tape", `license: CC0-1.0`). Source mesh [Poly Haven `measuring_tape`](https://polyhaven.com/a/measuring_tape), also CC0. The dataset README says the renders inherit that dedication. |
| PLY header | `Generated by Nerstudio 1.1.5` (spelled that way in the file). `Vertical Axis: z`. `element vertex 19469`. SH degree 3 (`f_rest_0` … `f_rest_44`). |
| Input size | 4,829,904 bytes |
| Input splats | 19,469. The converter reported 19,469 usable and skipped none. |
| Package | `gaussian-splat-lite@1.6.1` (npm), Apache-2.0 |
| Node | v22.23.4 |
| Flags | Library defaults: codebook on, `--max-sh 3`, memory target 4.000 GiB. `--temp-dir /tmp/splat-test/tmp`. |
| Output | `/tmp/splat-test/measuring_tape.rad`, 1,400,944 bytes. The tool printed "Wrote 1.34 MiB". File starts with `RAD0`. One chunk. |
| LOD | 29,460 LOD splats built from 19,469 leaves. |
| Codebook | 29,460 codes, one per LOD splat. On this small file the codebook did not merge colours; [BuildRad.md](https://github.com/WilliamLiu-1997/Gaussian-Splat-Lite/blob/main/docs/BuildRad.md) warns that a model which fits in the codebook still stores an entry per splat plus an index. The file is smaller than the PLY because the RAD encoding is quantized, not because duplicate SH values were shared. |
| Converter time | 1.78 s, the tool's own "total". Read 0.09 s, LOD build 0.71 s, SH clustering 0.84 s. |
| Wrapper wall clock | 2.180 s around the `npx` invocation, package already in the npx cache from a `--help` run. This is not a cold install. |
| Machine | Linux 6.12.94+, KVM, Intel Xeon, 4 vCPU, 16,387,280 kB RAM (~15.6 GiB). |

19,469 → a 1,400,944-byte `.rad` is about 71% smaller than this PLY (1,400,944 / 4,829,904). That comparison is PLY versus RAD on one 20k-splat object. It is not a Spark comparison.

William Liu's own Spark comparison — 55.6% smaller and about 58× faster — is the claim in [this post](https://x.com/lyzzz97/status/2117246558962057515). Spark was not run here, so those two figures stay his claim.

Viewer, same machine, Google Chrome 156.0.8078.47 headless with SwiftShader (`--use-angle=swiftshader --enable-unsafe-swiftshader`). This VM has no WebGPU device. `WebGPURenderer.init()` succeeded and the page reported backend **WebGL2**, which is the fallback the library documents.

`splat/serve_rad.py` answered `Range: bytes=0-15` with `206`, `Content-Range: bytes 0-15/1400944`, and `Content-Type: application/octet-stream`. The page reached `data-state=loaded` with status:

`WebGL2 · RAD · 16,308 splats visible · …/measuring_tape.rad · source 0 · gaussian-splat-lite@1.6.1`

16,308 is the detail the camera selected, not the size of the file (29,460 LOD splats). The same page loading the original PLY (`?url=measuring_tape.ply`) reported all 19,469 splats on WebGL2. Both frames showed the tape measure. The PLY header's vertical axis is Z; the viewer does not rotate the model, and the tape was still recognisable in the Y-up camera.

## DigitalOcean Spaces

Documented only. No bucket was created or changed.

Spaces is S3-compatible. [GetObject supports Range](https://docs.digitalocean.com/reference/api/spaces/) (`Range` is a supported header). A single `.rad` needs that: the loader sends `Range: bytes=start-end` and, on a 206, checks `Content-Range` against the request. A 200 body for the whole file is rejected unless the file is tiny enough for the full-download fallback ("server ignored Range").

Upload with an explicit type so the object is not served as a sniffed text type. `.rad` and `.radc` have no registered MIME type; use `application/octet-stream`.

```bash
aws s3 cp scene.rad s3://BUCKET/splats/scene.rad \
  --endpoint-url https://REGION.digitaloceanspaces.com \
  --content-type application/octet-stream \
  --cache-control "public, max-age=3600" \
  --acl public-read
```

Replace `BUCKET` and `REGION` (for example `nyc3`). Use your own Spaces key via the usual AWS environment variables or a profile. Do not put the key in this repo. For a private object, skip `--acl public-read` and pass a presigned URL as `?url=`.

With `--rad-chunked`, upload the `.rad` and every `.radc` under the same prefix, same Content-Type. The page loads the `.rad`; the loader requests the pages next to it.

CORS, from [How to Configure CORS](https://docs.digitalocean.com/products/spaces/how-to/configure-cors/) (verified 13 Jul 2026 on that page). The control panel can allow an origin, GET, and HEAD. `ExposeHeader` is not in that panel; the same page says to upload XML for it. The loader reads `Content-Range`, `ETag`, and `Last-Modified` from the response. Browsers hide those from JavaScript on a cross-origin response unless they are exposed. `Range` is sent as a request header; allow it.

This XML follows DigitalOcean's documented `s3cmd setcors` example, with GET and HEAD added and the range headers exposed. It was not applied to a bucket.

```xml
<CORSConfiguration xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <CORSRule>
    <AllowedOrigin>https://viewer.example.com</AllowedOrigin>
    <AllowedMethod>GET</AllowedMethod>
    <AllowedMethod>HEAD</AllowedMethod>
    <AllowedHeader>Range</AllowedHeader>
    <ExposeHeader>Accept-Ranges</ExposeHeader>
    <ExposeHeader>Content-Range</ExposeHeader>
    <ExposeHeader>Content-Length</ExposeHeader>
    <ExposeHeader>Content-Type</ExposeHeader>
    <ExposeHeader>ETag</ExposeHeader>
    <ExposeHeader>Last-Modified</ExposeHeader>
    <MaxAgeSeconds>3000</MaxAgeSeconds>
  </CORSRule>
</CORSConfiguration>
```

```bash
s3cmd setcors cors.xml s3://BUCKET
```

If the Spaces CDN is enabled, purge it after a CORS change. The DigitalOcean article says edge caches can keep responses that were stored before the CORS headers existed.

A filename you overwrite should not be cached for a year. Prefer a content-hashed key, or purge the CDN after a replace. The loader treats a changed `ETag` mid-stream as a failure.

## Placing a splat on BC LiDAR (stub)

Gaussian-Splat-Lite does not reproject. [SplatMesh.md](https://github.com/WilliamLiu-1997/Gaussian-Splat-Lite/blob/main/docs/SplatMesh.md) says to keep the model's own coordinates small and put the large offset on the mesh transform; precision already lost in the file cannot be restored. RAD level-of-detail stores the object-to-camera matrix in float64 ("doubles preserve large scene translations" in the type comments), but a Three.js `Matrix4` is float32. Absolute EPSG:2955 coordinates must be reduced by a local origin before they touch the scene.

Southern BC LiDAR in this planner is UTM zone 11N (EPSG:2955). Northings in that zone near 50°N are on the order of 5×10^6 m. At that magnitude a float32 step is about half a metre, which is coarser than a splat. Subtract a local origin (a surveyed point, or the corner of the LiDAR tile) and pass the residual.

`placeInLocalEnu()` in `splat/viewer.html` builds that residual as a Three.js matrix on `streaming.group` (one `.rad`) or on the `SplatMesh` (a `.ply` / `.spz`): X east, Y up, Z south, yaw about Y. `RadStreamScheduler.setSourceSettings(id, { transform })` is the same hook when several `.rad` files share one group. The matrix has to be finite and invertible.

gsplat exports that are +Y down and +Z forward can take the flip `SplatMesh.md` documents, `quaternion.set(1, 0, 0, 0)`, inside that rotation. Check the trained frame against the BC LiDAR alignment before applying it. Do not bake the UTM offset or the flip into the `.rad`.

A DEM drape, Cesium, or an ECEF globe is not in this page.

## Caveats

- Lossy. Colour and shape can differ from the `.ply`, and the SH codebook can soften highlights. Use `--no-cluster-sh` or `--max-sh 0` when that matters. `--max-sh 0` also drops view-dependent colour entirely.
- On a small splat the codebook may contain one entry per splat and not shrink the SH block. The 55.6% / ~58× Spark figures are the author's claim, linked above, and were not reproduced.
- Node `>= 22.12`. The script exits if `node -v` is older.
- Temporary files can be larger than the input. Point `--temp-dir` at a disk with room. The default memory target is 4 GiB; lower it only to fit the machine, not to change quality.
- Existing outputs are not overwritten. Remove the old `.rad` (and `.radc` files) or pick a new name.
- `python3 -m http.server` on 3.12 does not implement Range. Use `splat/serve_rad.py` locally, or Spaces / any host that returns 206.
- The headless check used WebGL2. WebGPU is the page's first choice when the browser has it.
- The sample's vertical axis is Z (nerfstudio). A gsplat / COLMAP frame may differ. The viewer does not guess.
