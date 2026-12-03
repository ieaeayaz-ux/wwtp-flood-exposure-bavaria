"""Explain plants where the WMS and the shapefile results disagree (>=1% rule).

Groups each disagreement into one of three causes:
  nesting_filled    the WMS value was filled with the nesting rule (HQextrem >= HQ100),
                    so it was not measured in the map for that scenario
  extrem_missing    in the shapefile, the plant is in HQ100 but not in HQextrem,
                    i.e. the HQextrem polygon is missing for that river stretch
  other             neither of the above; check these plants on the map

Usage: python scripts/diagnose_differences.py
Output: results/vector_vs_wms_differences.csv
"""
import pandas as pd

EXPOSED = 0.01
SCENARIOS = ["share_hqhaeufig", "share_hq100", "share_hqextrem"]

vec = pd.read_csv("results/flood_shares_vector.csv")
wms = pd.read_csv("results/flood_shares_final_filled.csv")
both = vec.merge(wms[["betr_nr", "nesting_filled"] + SCENARIOS], on="betr_nr",
                 suffixes=("_vec", "_wms"))

rows = []
for col in SCENARIOS:
    v = both[f"{col}_vec"] >= EXPOSED
    w = both[f"{col}_wms"] >= EXPOSED
    diff = both[v != w].copy()
    if diff.empty:
        continue
    diff["scenario"] = col.replace("share_", "")
    diff["exposed_in"] = ["vector only" if x else "WMS only" for x in v[v != w]]
    rows.append(diff)

d = pd.concat(rows, ignore_index=True)


def cause(r):
    if r["nesting_filled"]:
        return "nesting_filled"
    if (r["scenario"] == "hqextrem" and r["share_hq100_vec"] >= EXPOSED
            and r["share_hqextrem_vec"] < EXPOSED):
        return "extrem_missing"
    return "other"


d["cause"] = d.apply(cause, axis=1)
cols = ["scenario", "exposed_in", "cause", "betr_nr", "betr_name", "ausbaugr",
        "share_hq100_vec", "share_hq100_wms", "share_hqextrem_vec", "share_hqextrem_wms"]
d = d[cols].sort_values(["scenario", "cause", "ausbaugr"], ascending=[True, True, False])
d.to_csv("results/vector_vs_wms_differences.csv", index=False)

print(d.groupby(["scenario", "exposed_in", "cause"]).agg(
    plants=("betr_nr", "size"), pe=("ausbaugr", "sum")).to_string())
print("\nLargest plants among the disagreements:")
print(d.head(10)[["scenario", "cause", "betr_name", "ausbaugr",
                  "share_hqextrem_vec", "share_hqextrem_wms"]].to_string(index=False))

# Plants that break the nesting rule in the shapefiles themselves
nest = vec[(vec["share_hq100"] >= EXPOSED) & (vec["share_hqextrem"] < vec["share_hq100"])]
print(f"\nPlants where the shapefile HQextrem share is smaller than HQ100: {len(nest)}")
