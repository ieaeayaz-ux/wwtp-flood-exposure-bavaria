"""Flooded share of Bavarian wastewater treatment plants from the official LfU shapefiles.

Independent check of the WMS method (flood_share.py): instead of counting pixels in
map images, intersect each plant shape directly with the LfU flood hazard polygons
(HQhaeufig, HQ100, HQextrem) and the protected areas behind HQ100 defences.

Flood data: Bayerisches Landesamt fuer Umwelt, www.lfu.bayern.de
(shapefiles from 02.12.2026, provided on request, CC0 1.0).

Input:
    data/processed/plant_shapes.gpkg      plant outlines / 50 m buffers (EPSG:25832)
    data/raw/lfu_shapes/*.shp             the four LfU shapefiles (not in the repo)
    results/flood_shares_final_filled.csv WMS results, for the comparison
    results/protected_hq100.csv           WMS protected-area flag, for the comparison
Output:
    results/flood_shares_vector.csv       share of each plant per layer
    results/vector_vs_wms.csv             agreement between the two methods
    results/summary_table_vector.csv      exposed plants and PE (>=1% rule)
Usage:
    python scripts/vector_overlay.py
"""
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely import union_all

RAW = Path("data/raw/lfu_shapes")
LAYERS = {
    "share_hqhaeufig": "hwgfHQhaeufig_02_12_2026.shp",
    "share_hq100": "hwgfHQ100_02_12_2026.shp",
    "share_hqextrem": "hwgfHQextrem_02_12_2026.shp",
    "share_protected_hq100": "hwgg_hq100_02_12_2026.shp",
}
LABELS = {
    "share_hqhaeufig": "HQhäufig",
    "share_hq100": "HQ100",
    "share_hqextrem": "HQextrem",
    "share_protected_hq100": "Protected HQ100",
}
EXPOSED = 0.01  # same rule as the WMS analysis: at least 1% of the plant area


def load_plants():
    plants = gpd.read_file("data/processed/plant_shapes.gpkg")
    assert plants.crs.to_epsg() == 25832, "plant_shapes must be in EPSG:25832"
    plants["betr_nr"] = plants["betr_nr"].astype("int64")
    plants = plants[["betr_nr", "betr_name", "ausbaugr", "geometry"]].reset_index(drop=True)
    plants["area_m2"] = plants.geometry.area
    return plants


def load_layer(path, plants):
    """Read only the flood polygons near a plant, so the statewide file fits in memory."""
    layer = gpd.read_file(path, mask=plants)
    if layer.crs is None or layer.crs.to_epsg() != 25832:
        layer = layer.to_crs(25832)
    layer = layer[layer.geometry.notna() & ~layer.geometry.is_empty]
    layer["geometry"] = layer.geometry.make_valid()
    # keep only polygons that touch a plant
    near = gpd.sjoin(layer, plants[["geometry"]], predicate="intersects", how="inner")
    return layer.loc[near.index.unique(), ["geometry"]]


def shares_for_layer(plants, layer):
    """Flooded share of each plant: area of (plant ∩ union of flood polygons) / plant area.

    The flood polygons are merged per plant first, so overlapping polygons are not
    counted twice.
    """
    pairs = gpd.sjoin(plants[["geometry"]], layer, predicate="intersects", how="inner")
    shares = pd.Series(0.0, index=plants.index)
    for plant_idx, group in pairs.groupby(level=0):
        plant_geom = plants.geometry.iloc[plant_idx]
        flood = union_all(layer.geometry.loc[group["index_right"]].values)
        flooded_area = plant_geom.intersection(flood).area
        shares.iloc[plant_idx] = flooded_area / plant_geom.area
    return shares.clip(upper=1.0).round(3)


def compare_with_wms(vec):
    """Agreement between vector and WMS results at the >=1% rule."""
    wms = pd.read_csv("results/flood_shares_final_filled.csv")
    prot = pd.read_csv("results/protected_hq100.csv")[["betr_nr", "protected_hq100"]]
    both = vec.merge(wms, on="betr_nr", suffixes=("_vec", "_wms")).merge(prot, on="betr_nr")
    rows = []
    for col in ["share_hqhaeufig", "share_hq100", "share_hqextrem"]:
        v = both[f"{col}_vec"] >= EXPOSED
        w = both[f"{col}_wms"] >= EXPOSED
        diff = (both[f"{col}_vec"] - both[f"{col}_wms"]).abs()
        rows.append({
            "layer": LABELS[col],
            "exposed_both": int((v & w).sum()),
            "exposed_vector_only": int((v & ~w).sum()),
            "exposed_wms_only": int((~v & w).sum()),
            "agreement_pct": round(100 * (v == w).mean(), 1),
            "mean_abs_diff_share": round(diff.mean(), 4),
            "max_abs_diff_share": round(diff.max(), 3),
        })
    v = both["share_protected_hq100"] > 0
    w = both["protected_hq100"].astype(bool)
    rows.append({
        "layer": "Protected HQ100 (flag, >0%)",
        "exposed_both": int((v & w).sum()),
        "exposed_vector_only": int((v & ~w).sum()),
        "exposed_wms_only": int((~v & w).sum()),
        "agreement_pct": round(100 * (v == w).mean(), 1),
        "mean_abs_diff_share": None,
        "max_abs_diff_share": None,
    })
    return pd.DataFrame(rows)


def summary(vec):
    total_pe = vec["ausbaugr"].sum()
    rows = []
    for col, label in LABELS.items():
        exp = vec[vec[col] >= EXPOSED]
        rows.append({
            "layer": label,
            "plants_exposed": len(exp),
            "pct_plants": round(100 * len(exp) / len(vec), 1),
            "pe_exposed": int(exp["ausbaugr"].sum()),
            "pct_pe": round(100 * exp["ausbaugr"].sum() / total_pe, 1),
        })
    return pd.DataFrame(rows)


def main():
    plants = load_plants()
    print(f"{len(plants)} plants, {plants['ausbaugr'].sum():,.0f} PE")
    out = plants[["betr_nr", "betr_name", "ausbaugr", "area_m2"]].copy()
    for col, fname in LAYERS.items():
        path = RAW / fname
        print(f"Reading {fname} ...")
        layer = load_layer(path, plants)
        print(f"  {len(layer)} polygons touch a plant")
        out[col] = shares_for_layer(plants, layer)
        print(f"  {(out[col] >= EXPOSED).sum()} plants with >= 1% of their area in {LABELS[col]}")

    Path("results").mkdir(exist_ok=True)
    out.to_csv("results/flood_shares_vector.csv", index=False)

    table = summary(out)
    table.to_csv("results/summary_table_vector.csv", index=False)
    print("\nExposure from the official shapefiles (>= 1% of plant area):")
    print(table.to_string(index=False))

    comparison = compare_with_wms(out)
    comparison.to_csv("results/vector_vs_wms.csv", index=False)
    print("\nVector shapefiles vs. WMS pixel method:")
    print(comparison.to_string(index=False))


if __name__ == "__main__":
    main()
