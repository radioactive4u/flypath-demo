#!/usr/bin/env bash
# Package a Gaussian splat .ply as an explicit 3D Tiles 1.1 tileset.
#
# Uses 3dgs-ply-3dtiles-converter (Apache-2.0):
#   https://www.npmjs.com/package/3dgs-ply-3dtiles-converter
# Pinned to the version this repo was tested with. See
# docs/research/splat-3dtiles-packaging.md.
#
# The default tile output is SPZ-compressed GLB. CesiumJS routes a GLB to
# its splat renderer only when the tileset requires both
# KHR_gaussian_splatting and KHR_gaussian_splatting_compression_spz_2
# (via 3DTILES_content_gltf.extensionsRequired). That is the converter's
# default. This wrapper does not add a flag that would drop the compression.
#
# --coordinate "[lat,lon,h]" writes an east-north-up root transform.
# h is ellipsoidal (WGS84). BC LiDAR heights are CGVD2013 orthometric, so
# add the geoid separation (CGG2013a) before placing. This script does not
# compute that offset.
#
# A gsplat / COLMAP PLY is camera-oriented (typically +Y down, +Z forward)
# unless the header already says otherwise. Align it to east-north-up
# first, then pass --coordinate. Or pass that alignment as --transform,
# a 16-number column-major matrix in tile coordinates. The converter will
# not level a raw COLMAP frame on its own.
#
# NAD83(CSRS) (EPSG:2955, the frame this planner uses for southern BC LiDAR) and WGS84
# differ by roughly a metre or two in BC. That figure is an estimate and
# was not measured here. Convert with pyproj to the frame you want before
# putting splats on LiDAR.
#
# The converter deletes output_dir before rebuilding. --no-open-inspector
# is always passed so a batch run does not launch 3dtiles-inspector.

set -euo pipefail

CONVERTER_VERSION="0.6.5"
MIN_NODE="18.0.0"

usage() {
  cat <<EOF
Usage: build_3dtiles.sh <input.ply> <output_dir> [converter flags...]

Runs:

  npx --yes 3dgs-ply-3dtiles-converter@${CONVERTER_VERSION} \\
    <input.ply> <output_dir> [flags...] --no-open-inspector

Requires Node.js >= ${MIN_NODE}. The output directory is replaced.
Default tiles are SPZ-compressed GLB (KHR_gaussian_splatting +
KHR_gaussian_splatting_compression_spz_2). Do not expect uncompressed
KHR tiles to render as splats in Cesium.

Placement (optional, one of):

  --coordinate "[lat,lon,h_ellipsoidal]"
      WGS84 degrees and ellipsoidal height in metres. BC LiDAR CGVD2013
      heights need the geoid offset added first. A gsplat/COLMAP PLY must
      already be aligned to east-north-up; this flag does not do that.
  --transform "<16 column-major numbers>"
      Root transform in tile coordinates, instead of --coordinate.

Other converter flags are forwarded. For example --max-leaf-limit 5000
forces a deeper LOD tree on a small PLY.

NAD83(CSRS) and WGS84 differ by roughly a metre or two in BC. That is an
estimate, not a measurement made here.

Examples:

  splat/build_3dtiles.sh scene.ply out/scene
  splat/build_3dtiles.sh scene.ply out/scene --coordinate "[50.0000,-117.0000,500]"
  splat/build_3dtiles.sh scene.ply out/scene --coordinate "[50.0000,-117.0000,500]" --max-leaf-limit 5000
EOF
}

if [[ $# -lt 1 || "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  if [[ $# -lt 1 ]]; then
    exit 1
  fi
  exit 0
fi

if ! command -v node >/dev/null 2>&1; then
  echo "build_3dtiles.sh: node is not on PATH (need >= ${MIN_NODE})" >&2
  exit 1
fi
if ! command -v npx >/dev/null 2>&1; then
  echo "build_3dtiles.sh: npx is not on PATH" >&2
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "build_3dtiles.sh: python3 is not on PATH (needed to sum tile sizes)" >&2
  exit 1
fi

node --input-type=module -e '
const min = process.argv[1].split(".").map(Number);
const got = process.versions.node.split(".").map(Number);
const cmp = (a, b) => {
  for (let i = 0; i < 3; i++) {
    const d = (a[i] || 0) - (b[i] || 0);
    if (d) return d;
  }
  return 0;
};
if (cmp(got, min) < 0) {
  console.error("build_3dtiles.sh: Node >= " + process.argv[1] + " required, have " + process.versions.node);
  process.exit(1);
}
' "$MIN_NODE"

if [[ $# -lt 2 ]]; then
  usage >&2
  exit 1
fi

input=$1
outdir=$2
shift 2

if [[ ! -f "$input" ]]; then
  echo "build_3dtiles.sh: input not found: $input" >&2
  exit 1
fi

case "${input,,}" in
  *.ply) ;;
  *)
    echo "build_3dtiles.sh: input must be a .ply file: $input" >&2
    exit 1
    ;;
esac

if [[ "$outdir" == "." || "$outdir" == "/" || "$outdir" == "" ]]; then
  echo "build_3dtiles.sh: refusing output directory '$outdir' (the converter deletes it first)" >&2
  exit 1
fi

extra=("$@")

echo "3dgs-ply-3dtiles-converter@${CONVERTER_VERSION}  (node $(node -v))"
echo "input:  $input"
echo "output: $outdir"
echo "tiles:  SPZ-compressed GLB (KHR_gaussian_splatting + KHR_gaussian_splatting_compression_spz_2)"
echo "note:   --coordinate height is ellipsoidal; a gsplat/COLMAP PLY must already be east-north-up"

start=$(date +%s.%N)
npx --yes "3dgs-ply-3dtiles-converter@${CONVERTER_VERSION}" \
  "$input" "$outdir" "${extra[@]}" --no-open-inspector
end=$(date +%s.%N)

awk -v s="$start" -v e="$end" 'BEGIN { printf "conversion_s %.3f\n", e - s }'

if [[ ! -f "$outdir/tileset.json" ]]; then
  echo "build_3dtiles.sh: converter finished without $outdir/tileset.json" >&2
  exit 1
fi

python3 - "$outdir" <<'PY'
import json
import os
import sys

outdir = sys.argv[1]
glb_bytes = 0
glb_count = 0
total = 0
for root, _dirs, files in os.walk(outdir):
    for name in files:
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        size = os.path.getsize(path)
        total += size
        if name.lower().endswith(".glb"):
            glb_count += 1
            glb_bytes += size

tileset_path = os.path.join(outdir, "tileset.json")
tileset_bytes = os.path.getsize(tileset_path)
print(f"tiles {glb_count}")
print(f"glb_bytes {glb_bytes}")
print(f"tileset_bytes {tileset_bytes}")
print(f"total_bytes {total}  {outdir}")

with open(tileset_path, encoding="utf-8") as handle:
    tileset = json.load(handle)
content = (tileset.get("extensions") or {}).get("3DTILES_content_gltf") or {}
required = content.get("extensionsRequired") or []
print("extensions_required " + ",".join(required))
needed = [
    "KHR_gaussian_splatting",
    "KHR_gaussian_splatting_compression_spz_2",
]
missing = [name for name in needed if name not in required]
if missing:
    print(
        "build_3dtiles.sh: tileset is missing Cesium splat extensions: "
        + ", ".join(missing),
        file=sys.stderr,
    )
    sys.exit(1)
PY
