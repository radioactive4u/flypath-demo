"""Plan one survey folder. The field book starts this as its own process.

Importing the planner from the field-book server would load rasters into that
process. This script is the entry the server uses.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description="Plan flights for one survey folder.")
    parser.add_argument(
        "--root",
        required=True,
        help="Folder with dem_clip.tif, dsm_clip.tif, survey_area.geojson, and takeoff_zones.geojson",
    )
    parser.add_argument("--title", required=True)
    parser.add_argument("--prefix", required=True)
    args = parser.parse_args()
    import plan_kaslo
    plan_kaslo.plan_survey(Path(args.root), args.title, args.prefix)


if __name__ == "__main__":
    main()
