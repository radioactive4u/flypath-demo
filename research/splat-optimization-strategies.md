# Splat Flight Optimization Strategies

*Research notes compiled 2026-11-03. Companion to splat-capture-research.md. Updated same day with additional strategies.*

## 1. CHM Pre-Compute Masking (masked_grid.py)

**What:** Pre-compute a canopy height model (DSM minus DEM) offline as its own raster, then threshold it before waypoint generation instead of sampling DSM/DEM live per point.

**Why it helps:** The subtraction itself is trivial (~10 seconds on a laptop). The real win is upstream — you can zero out water and steep-slope cells at the raster level, shrinking the candidate photo set before the planner's clearance logic ever runs. Array lookups replace shapely contains calls in the hot loop.

**Kaslo test results (2026-11-03, real rasters via Grok Bot):**
- Rasters: 1 m resolution, EPSG:2955, 1926 x 2156 px, ~3.24M cells total
- CHM threshold 4.0 m, slope cutoff 20 deg, water dilation 5 m
- **frac_keep: 0.2542** (824,486 of 3,244,075 cells)
- n_water_excl: 0 — bay likely outside survey polygon or flat-bare detection didn't trigger; check before relying on water masking
- No Overture footprint GeoJSON found on laptop under FlyPath; that layer still needs to be added locally

**Savings estimate:** ~25% keep means roughly 3,400 fewer ortho photos vs a full-parcel grid — about 6 hours of flight time at 6.6 s/stop. Splat oblique grids scale similarly if masked, adding another 3-5 hours. Combined potential: 9-11 hours off a full Kaslo campaign. Wall-clock savings will be less than proportional because shoulder-link and tower-shift logic still traverse remaining cells.

**Code notes:** `water_dilate_m` parameter (default 5 m) grows the water exclusion zone to cover transition strips. Synthetic testing exposed an edge case where rising terrain around a flat bay reads as CHM > threshold at the waterline — real Kaslo LiDAR should be unambiguous, but dilation is the safeguard. `n_water_excl` is reported in the info dict for diagnostics.

**Not yet in repo:** Overture footprint masking. Generate waypoint clusters only around building footprints — practical pre-computation of what uncertainty-based NBV planners select online. Could cut splat flight time by close to half on scattered-structure municipalities.

## 2. Next-Best-View Two-Pass Workflow

**Core idea:** The ortho pass doubles as the coarse grid. Don't fly a separate scout flight.

**Pipeline:**
1. Fly ortho pass (nadir, 80/70 overlap, 60 m) as normal.
2. Run COLMAP sparse reconstruction only — stop before dense matching. Feature extraction 1-2 h, sequential matching 2-4 h, bundle adjustment 20-40 min on GPU droplet. ~4-7 h end to end for ~3,400 Mini 5 Pro frames.
3. Read tie-point density and reprojection error per surface from the sparse cloud. This is your uncertainty map.
4. Score remaining candidate splat poses (from Overture clusters / orbital rings) by how much new information each adds.
5. Fly only the poses that fill actual holes.

**Caveat:** Nadir tie points on vertical faces are sparse and noisy, so the initial uncertainty map overestimates facade holes. Budget 20-35% splat photo reduction as realistic, not the 48% headline from NTHU (their initial model was better). Still 2-3 hours of flight saved on Kaslo scale.

**Double win:** You also avoid re-flying after discovering gaps post-splat. Fly the splat pass once with confidence.

**References:**
- NTHU 2025 thesis: uncertainty-driven on-the-fly planner, up to 48% fewer views, +5.9 dB PSNR.
- MACARONS (Twente): 37-65% fewer images on bridge scenes using monocular next-best-view, no LiDAR.

## 3. Energy-Aware Routing

**Finding:** In up to 95% of waypoint missions, the minimum-energy tour is NOT the shortest-distance tour. Average gap 1.6-3.3%, but hits 15% on some routes. The mechanism is coordinating climbs and descents so the drone rides momentum instead of braking into every hover.

**Extension for flypath:** Layer an energy cost onto the existing shoulder-link search (which already does terrain-follow via DEM/DSM). Penalize profiles that spike then dive; reward gentle grade transitions. This is a scoring change inside the existing link logic, not a new planner.

**Reference:** 2024 study on energy-optimal UAV waypoint tours (cite via research folder).

## 4. Overlap Tuning — Past the Knee

Oblique photogrammetry study: 80 heading / 75 lateral overlap gives ~40% better accuracy for 30% more data than 70/60. Pushing to 90/80 costs 300% more data for marginal gains.

**Conclusion:** 80/70 is already past the knee. The only place to push higher is water edges and bare rock where texture is thin — and those are exactly the cells the CHM mask kills. The two strategies reinforce each other; no separate overlap change needed.

## 5. Orbital Clusters for Facades and Marina

**Shape for Kaslo:** Not one orbit around town. Pick dense clusters — downtown core, marina, heritage blocks — each gets its own low oblique ring at 30-40 m altitude, gimbal -30 to -45 deg, slow (3-5 m/s). Between clusters: high and fast transit, no triggers.

**Why:** Korean comparative study found orbit-plus-connector paths beat grids specifically on facades. Helical/ISARC 2026 result: 3D A-star helical route cut mission time 46% at 91% coverage (Edmonton bridge test — directly relevant, similar terrain).

**Marina-specific:** One or two low oblique rings over the bay at -30 to -45 deg covers boats from multiple angles with a fraction of grid photos. Open water beyond gets zero passes — no parallax, splats can't reconstruct it, pure battery burn. Water-edge cells are the one texture-thin zone worth slightly higher overlap.

**Waypoint ceiling alignment:** Each orbital cluster is its own mission file under the 200-waypoint DJI Fly limit. Dozen short orbitals linked by hops, not one long crawl.

## 6. COLMAP-Constrained 3DGS Filtering

Doesn't reduce flight time but cuts GPU time — likely the real bottleneck after flight time on 700 acres. Geometry-guided reliability cues from the sparse cloud filter initial Gaussians, trimming redundant splats and model storage without losing structural detail. Run this between COLMAP and gsplat training.

## 7. LiDAR-First Pose Planning

Flip the existing DEM fusion around: use the one-meter bare-earth DEM (already fused into splats for terrain) as a geometry prior for camera placement, not just clearance checking.

**How:** Extract roof planes and wall normals from the LiDAR point cloud or DEM derivatives. Seed candidate splat poses directly from those surfaces — a photo aimed at a known roof plane from a computed offset — then refine with the ortho sparse cloud's uncertainty map. This attacks the facade blind-spot problem at the source instead of reacting to it: nadir-only sparse clouds overestimate facade holes, but LiDAR-derived geometry doesn't have that weakness.

**Bonus:** The same roof-plane extraction doubles as a quality check on Overture footprints — if LiDAR shows a roof where Overture has nothing, that's a building the mask would miss.

## 8. Adaptive Altitude by Building Class

Overture footprint layers include height attributes in some releases. Use them to set structure-relative altitude: ~35 m over single-story commercial, ~50 m over taller downtown blocks, scaled to keep consistent GSD on facades.

**Why it matters:** COLMAP and gsplat care about consistent resolution across surfaces. Flying one altitude over mixed-height stock either undersamples tall facades or wastes battery on short ones. The planner already does terrain-relative clearance via DEM/DSM; this layers structure-relative altitude on top as a second axis.

**Implementation:** Join Overture height field to footprint clusters, compute per-cluster nominal altitude, pass into the orbital ring generator (section 5) as the ring radius baseline.

## 9. RTK / PPK Geotagging

Tighter initial pose estimates mean COLMAP converges faster with fewer drift errors across a 700-acre block, which feeds directly back into better NBV scoring. Hardware question more than software — compounds everything else.

**Status for Mini 5 Pro: NOT supported.** No RTK module option on this platform. Scratch as an active lever; revisit only if hardware changes. PPK post-processing from a local base station is theoretically possible but adds workflow complexity without a clear win over the sparse-cloud refinement already planned.

## 10. Planet SkySat Pre-Flight Validation

Pull a recent 50 cm SkySat scene over Kaslo from the existing Planet student account before flying. Free coarse roof-and-footprint map that:
- Validates Overture coverage — spots buildings, sheds, or additions the municipal data misses
- Cross-checks the CHM mask against actual structure presence
- Gives a pre-flight sanity check on which clusters deserve orbital priority

**Cost:** One API pull, minutes of processing. **When:** Before the next flight window.

## 11. Priority Order for Implementation

1. **Wire masked_grid.py into plan_kaslo.py** — highest immediate ROI, code exists, just needs integration. Fix water detection (n_water_excl=0) and add Overture footprint layer.
2. **Ortho-sparse NBV scoring** — needs COLMAP pipeline hook; biggest flight-time lever past masking.
3. **Orbital cluster generator** — new mission-file output mode; maps to 200-waypoint constraint naturally.
4. **LiDAR-first pose seeding** — uses existing DEM fusion; closes facade blind spots the NBV map can't.
5. **Adaptive altitude by building class** — Overture height join + orbital radius scaling.
6. **Energy cost on shoulder links** — scoring tweak inside existing logic.
7. **COLMAP-constrained Gaussian filter** — post-flight, GPU-side; separate from flight planning.
8. **Planet SkySat validation pull** — this week, no code changes needed.

## Open Questions

- Does the survey polygon include open water? If not, water masking is moot for that outline but matters for a shoreline town.
- Can Overture footprints be pulled at 1 m raster resolution and burned into the mask, or do they need to stay as polygon clusters for waypoint generation? Do height attributes come through in the BC Overture release?
- What is the current splat photo count, so the 20-35% reduction has a baseline?
- Mixed lighting: east-facade morning sun vs west-facade shadow vs bay glare. Fixed WB + Pro mode handles consistency, but sequencing (marina early, hillside later) may matter for COLMAP feature matching quality.
- LiDAR roof-plane extraction: DEM-only or do we need the classified point cloud for reliable wall normals?
