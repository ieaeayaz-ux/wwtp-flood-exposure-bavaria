"""Flooded share of Bavarian wastewater treatment plants in LfU flood hazard areas.

For each plant: request a transparent PNG of each flood scenario from the LfU WMS
for the plant's bounding box at 1 m per pixel, draw the plant shape on the same
pixel grid, and divide flooded plant pixels by all plant pixels.

Flood data: Bayerisches Landesamt für Umwelt, www.lfu.bayern.de (CC BY 4.0).
Usage: python scripts/flood_share.py <betr_nr> [<betr_nr> ...]
"""
import io
import math
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
from PIL import Image
from rasterio.features import geometry_mask
from rasterio.transform import from_origin

WMS_URL = "https://www.lfu.bayern.de/gdi/wms/wasser/ueberschwemmungsgebiete"
SCENARIOS = {
    "share_hqhaeufig": "hwgf_hqhaeufig",
    "share_hq100": "hwgf_hq100",
    "share_hqextrem": "hwgf_hqextrem",
}
PIXEL_M = 1.0   # ground size of one pixel in metres
MAX_PX = 4096   # largest image the LfU WMS returns


def snapped_bbox(geom, pixel=PIXEL_M):
    """Bounding box rounded outward to whole pixels on a fixed grid."""
    xmin, ymin, xmax, ymax = geom.bounds
    return (math.floor(xmin / pixel) * pixel,
            math.floor(ymin / pixel) * pixel,
            math.ceil(xmax / pixel) * pixel,
            math.ceil(ymax / pixel) * pixel)


def get_png(params, tries=4):
    """GET a WMS image; on a failed connection wait 5, 10, 15 s and try again."""
    for attempt in range(1, tries + 1):
        try:
            r = requests.get(WMS_URL, params=params, timeout=30)
            r.raise_for_status()
            if "image/png" not in r.headers.get("Content-Type", ""):
                raise RuntimeError(f"No PNG returned: {r.text[:200]}")
            return r.content
        except (requests.RequestException, RuntimeError):
            if attempt == tries:
                raise
            time.sleep(5 * attempt)


def flood_mask(layer, bbox, width, height):
    """True where the WMS image is not transparent, i.e. flooded."""
    params = {
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap",
        "LAYERS": layer, "STYLES": "", "CRS": "EPSG:25832",
        "BBOX": ",".join(f"{v:.2f}" for v in bbox),
        "WIDTH": width, "HEIGHT": height,
        "FORMAT": "image/png", "TRANSPARENT": "TRUE",
    }
    rgba = np.array(Image.open(io.BytesIO(get_png(params))).convert("RGBA"))
    return rgba[:, :, 3] > 0


def plant_mask(geom, bbox, width, height, pixel=PIXEL_M):
    """True for pixels whose centre lies inside the plant shape.

    Image row 0 is the north edge (y_max), so the grid starts at the top left.
    """
    transform = from_origin(bbox[0], bbox[3], pixel, pixel)
    outside = geometry_mask([geom], out_shape=(height, width), transform=transform)
    return ~outside


def flood_shares(geom):
    """Flooded share of one plant shape for each scenario, plus its area in m²."""
    bbox = snapped_bbox(geom)
    width = int(round((bbox[2] - bbox[0]) / PIXEL_M))
    height = int(round((bbox[3] - bbox[1]) / PIXEL_M))
    if width > MAX_PX or height > MAX_PX:
        raise ValueError(f"Plant too large for one request: {width} x {height} px")
    inside = plant_mask(geom, bbox, width, height)
    n_plant = int(inside.sum())
    if n_plant == 0:
        raise ValueError("Plant shape covers no pixel centre")
    result = {"area_m2": n_plant * PIXEL_M ** 2}
    for column, layer in SCENARIOS.items():
        flooded = flood_mask(layer, bbox, width, height)
        result[column] = round(float((flooded & inside).sum()) / n_plant, 3)
        time.sleep(0.5)  # be polite to the LfU server
    return result


def get_png(params, tries=4):
    """GET a WMS image; on a failed connection wait 5, 10, 15 s and try again."""
    for attempt in range(1, tries + 1):
        try:
            r = requests.get(WMS_URL, params=params, timeout=30)
            r.raise_for_status()
            if "image/png" not in r.headers.get("Content-Type", ""):
                raise RuntimeError(f"No PNG returned: {r.text[:200]}")
            return r.content
        except (requests.RequestException, RuntimeError):
            if attempt == tries:
                raise
            time.sleep(5 * attempt)


def flood_mask(layer, bbox, width, height):
    """True where the WMS image is not transparent, i.e. flooded."""
    params = {
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap",
        "LAYERS": layer, "STYLES": "", "CRS": "EPSG:25832",
        "BBOX": ",".join(f"{v:.2f}" for v in bbox),
        "WIDTH": width, "HEIGHT": height,
        "FORMAT": "image/png", "TRANSPARENT": "TRUE",
    }
    rgba = np.array(Image.open(io.BytesIO(get_png(params))).convert("RGBA"))
    return rgba[:, :, 3] > 0

def main(betr_nrs):
    plants = gpd.read_file("data/processed/plant_shapes.gpkg")
    assert plants.crs.to_epsg() == 25832, "plant_shapes must be in EPSG:25832"
    plants["betr_nr"] = plants["betr_nr"].astype("int64")
    Path("results").mkdir(exist_ok=True)
    if betr_nrs:  # test run on chosen plants, always from scratch
        plants = plants[plants["betr_nr"].isin(betr_nrs)]
        out = Path("results/flood_shares_test.csv")
        out.unlink(missing_ok=True)
    else:         # full run, resumes where it stopped
        out = Path("results/flood_shares_all.csv")
    errors = out.with_name(out.stem + "_errors.csv")
    errors.unlink(missing_ok=True)  # failed plants are retried on every run

    done = set(pd.read_csv(out)["betr_nr"]) if out.exists() else set()
    todo = plants[~plants["betr_nr"].isin(done)]
    print(f"{len(done)} plants already done, {len(todo)} to go")

    for i, (_, p) in enumerate(todo.iterrows(), start=1):
        row = {"betr_nr": int(p["betr_nr"]), "betr_name": p["betr_name"],
               "ausbaugr": p["ausbaugr"]}
        try:
            row.update(flood_shares(p.geometry))
            target = out
        except Exception as e:
            row["error"] = str(e)[:200]
            target = errors
        # write this plant immediately, so a crash loses at most one plant
        pd.DataFrame([row]).to_csv(target, mode="a", header=not target.exists(), index=False)
        if i % 50 == 0 or target == errors:
            print(f"{i}/{len(todo)} {row['betr_name']}: {row.get('error', 'ok')}")
    print(f"Done. Results in {out}; failures (if any) in {errors}")


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]])
