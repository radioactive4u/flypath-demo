# AGENTS.md — Flight Planning Apps (BC LiDAR + Gaussian Splats)

## Purpose
Bespoke flight-planning applications that incorporate free BC government LiDAR data (LidarBC) and support high-quality Gaussian Splatting (3DGS) imagery acquisition.

## Preferred Stack & Libraries
- Point clouds / LiDAR: laspy, PDAL, Open3D
- Terrain / DEMs: PDAL pipelines, GDAL
- Path planning: custom A*/RRT* with terrain costs, clearance checks
- Gaussian Splats: open-source 3DGS pipelines, capture optimization
- Language: Python (primary)

## Rules
- Prefer Plan Mode for non-trivial changes. Always show diffs.
- Small, focused diffs. Match existing patterns.
- Capture successful LiDAR or 3DGS pipelines as reusable skills or notes in docs/.
- Never invent data sources or citations. Prefer open BC LidarBC data.
- Implementation notes from weekly Research Digests should be treated as high-priority feature candidates.
- Check docs/research/ or recent GitHub issues for the latest digests before large new features.

## Research Digests
Weekly high-signal digests (LiDAR path planning + Gaussian Splatting acquisition) are produced by the LiDAR Aviation Research Digest Grok Bot.
- Digests live in docs/research/.
- Key implementation notes should be copied into docs/research/ or turned into GitHub issues.
- Bias toward papers/tools with code, clear parameters, or pipelines that can be automated into flight plans.

## Gaussian Splatting Acquisition Defaults (starting point)
- Overlap: 80%+ front / 70%+ side (higher for quality)
- Patterns: multi-altitude + oblique (45°/70° tilts or 5-direction)
- Camera: locked manual exposure, fast shutter (≥1/1000), low ISO (100–400), fixed WB, mechanical shutter preferred
- Speed: slow enough to avoid motion blur
