"""Flag plants that lie at least partly in an LfU protected area (Geschützte Gebiete HQ100).

Protected areas are areas behind flood defences designed for HQ100: dry in a design
flood, but at residual risk if a defence fails or is overtopped. The WMS draws this
layer as hatching, so a pixel share is meaningless; only whether any hatch pixel falls
inside the plant shape is used. Each plant is requested twice and the larger count kept,
because the WMS occasionally returns an empty image without an error (see README).

Flood data: Bayerisches Landesamt für Umwelt, www.lfu.bayern.de (CC BY 4.0).
Usage: python scripts/protected_flag.py                  (all plants, resumes)
       python scripts/protected_flag.py <betr_nr> [...]  (test run)
"""
import sys
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd

from flood_share import MAX_PX, PIXEL_M, flood_mask, plant_mask, snapped_bbox

LAYER = "hwgg_hq100"
REPEATS = 2


def hatch_pixels(geom):
    """Largest number of hatch pixels inside the plant shape over REPEATS requests."""
    bbox = snapped_bbox(geom)
    width = int(round((bbox[2] - bbox[0]) / PIXEL_M))
    height = int(round((bbox[3] - bbox[1]) / PIXEL_M))
    if width > MAX_PX or height > MAX_PX:
        raise ValueError(f"Plant too large for one request: {width} x {height} px")
    inside = plant_mask(geom, bbox, width, height)
    counts = []
    for _ in range(REPEATS):
        counts.append(int((flood_mask(LAYER, bbox, width, height) & inside).sum()))
        time.sleep(0.5)  # be polite to the LfU server
    return max(counts)


def main(betr_nrs):
    plants = gpd.read_file("data/processed/plant_shapes.gpkg")
    assert plants.crs.to_epsg() == 25832, "plant_shapes must be in EPSG:25832"
    plants["betr_nr"] = plants["betr_nr"].astype("int64")
    Path("results").mkdir(exist_ok=True)
    if betr_nrs:  # test run on chosen plants, always from scratch
        plants = plants[plants["betr_nr"].isin(betr_nrs)]
        out = Path("results/protected_hq100_test.csv")
        out.unlink(missing_ok=True)
    else:         # full run, resumes where it stopped
        out = Path("results/protected_hq100.csv")
    errors = out.with_name(out.stem + "_errors.csv")
    errors.unlink(missing_ok=True)  # failed plants are retried on every run

    done = set(pd.read_csv(out)["betr_nr"]) if out.exists() else set()
    todo = plants[~plants["betr_nr"].isin(done)]
    print(f"{len(done)} plants already done, {len(todo)} to go")

    for i, (_, p) in enumerate(todo.iterrows(), start=1):
        row = {"betr_nr": int(p["betr_nr"]), "betr_name": p["betr_name"],
               "ausbaugr": p["ausbaugr"]}
        try:
            n = hatch_pixels(p.geometry)
            row.update({"hatch_px": n, "protected_hq100": n > 0})
            target = out
        except Exception as e:
            row["error"] = str(e)[:200]
            target = errors
        # write this plant immediately, so a crash loses at most one plant
        pd.DataFrame([row]).to_csv(target, mode="a", header=not target.exists(), index=False)
        if betr_nrs or i % 50 == 0 or target == errors:
            print(f"{i}/{len(todo)} {row['betr_name']}: {row.get('error', row.get('hatch_px'))}")
    print(f"Done. Results in {out}; failures (if any) in {errors}")


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]])
