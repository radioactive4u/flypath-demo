#!/usr/bin/env bash
# Package a gsplat / 3DGS .ply or .spz as a streamable .rad file.
#
# Uses Gaussian-Splat-Lite (Apache-2.0):
#   https://github.com/WilliamLiu-1997/Gaussian-Splat-Lite
# Pinned to the version this repo was tested with. See
# docs/research/splat-rad-packaging.md.
#
# The SH codebook stays on (the gsl-build-lod default) unless you pass
# --no-cluster-sh. Other flags are forwarded unchanged.

set -euo pipefail

GSL_VERSION="1.6.1"
MIN_NODE="22.12.0"

usage() {
  cat <<EOF
Usage: build_rad.sh <input.ply|input.spz> [-o output.rad] [gsl-build-lod flags...]

Runs, with the SH codebook left on:

  npx --yes --package gaussian-splat-lite@${GSL_VERSION} \\
    gsl-build-lod <input> -o <output.rad> [flags...]

Requires Node.js >= ${MIN_NODE}. No Rust compile step. Conversion is lossy.

If -o / --output is omitted, the file is written next to the input as
<stem>.rad. The output directory must already exist. gsl-build-lod will
not overwrite an existing .rad (or the matching .radc pages).

Flags worth knowing (library defaults shown):

  --no-cluster-sh          Store SH coefficients without the codebook.
                           Default is the codebook ON, 10 refinement
                           iterations. Highlights can soften with it on.
  --cluster-sh[=N]         Codebook on, refined for N iterations (default 10).
  --max-sh <0..3>          Highest SH degree to keep (default 3).
                           --max-sh 0 keeps base colour only and writes
                           no codebook. SH4 inputs are truncated.
  --memory-budget <GiB>    Target RAM for the whole conversion, workers
                           included (default 4, minimum 1). Quality does
                           not change. Lower it if the machine is tight;
                           temporary disk use can go up.
  --temp-dir <path>        Working files (default: the system temp dir).
                           Each run uses its own gsl-build-rad-* folder
                           and removes it when it finishes.
  --rad-chunked            Write a .rad header plus sibling .radc pages.
                           Host them in one directory and open the .rad.
                           A single .rad also streams, if the server
                           honours HTTP Range.
  --lod-base <1.1..16>     LOD spacing (default 1.75). Smaller keeps more
                           intermediate levels and usually a larger file.

Examples:

  splat/build_rad.sh scene.ply -o scene.rad
  splat/build_rad.sh scene.ply -o scene.rad --memory-budget 8 --temp-dir /fast/rad
  splat/build_rad.sh scene.ply -o scene.rad --no-cluster-sh
  splat/build_rad.sh scene.ply -o scene.rad --max-sh 0 --rad-chunked
EOF
}

if [[ $# -lt 1 || "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

if ! command -v node >/dev/null 2>&1; then
  echo "build_rad.sh: node is not on PATH (need >= ${MIN_NODE})" >&2
  exit 1
fi
if ! command -v npx >/dev/null 2>&1; then
  echo "build_rad.sh: npx is not on PATH" >&2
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
  console.error("build_rad.sh: Node >= " + process.argv[1] + " required, have " + process.versions.node);
  process.exit(1);
}
' "$MIN_NODE"

input=$1
shift

if [[ ! -f "$input" ]]; then
  echo "build_rad.sh: input not found: $input" >&2
  exit 1
fi

case "${input,,}" in
  *.ply|*.spz) ;;
  *)
    echo "build_rad.sh: input must be a .ply or .spz file: $input" >&2
    exit 1
    ;;
esac

extra=("$@")
has_output=0
for ((i = 0; i < ${#extra[@]}; i++)); do
  arg=${extra[$i]}
  if [[ "$arg" == "-o" || "$arg" == "--output" ]]; then
    has_output=1
    if ((i + 1 >= ${#extra[@]})); then
      echo "build_rad.sh: $arg needs a path" >&2
      exit 1
    fi
    output=${extra[$((i + 1))]}
  elif [[ "$arg" == --output=* ]]; then
    has_output=1
    output=${arg#--output=}
  fi
done

if ((has_output == 0)); then
  stem=${input%.*}
  output="${stem}.rad"
  extra+=(-o "$output")
fi

out_dir=$(dirname -- "$output")
if [[ ! -d "$out_dir" ]]; then
  echo "build_rad.sh: output directory does not exist: $out_dir" >&2
  exit 1
fi

echo "gaussian-splat-lite@${GSL_VERSION}  (node $(node -v))"
echo "input:  $input"
echo "output: $output"
echo "SH codebook: on, unless --no-cluster-sh or --max-sh 0 is in the flags"

start=$(date +%s.%N)
npx --yes --package "gaussian-splat-lite@${GSL_VERSION}" \
  gsl-build-lod "$input" "${extra[@]}"
end=$(date +%s.%N)

awk -v s="$start" -v e="$end" 'BEGIN { printf "conversion_s %.3f\n", e - s }'
if [[ -f "$output" ]]; then
  bytes=$(wc -c < "$output" | tr -d " ")
  echo "output_bytes ${bytes}  ${output}"
fi
