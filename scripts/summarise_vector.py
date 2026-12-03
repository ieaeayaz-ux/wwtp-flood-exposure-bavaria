"""Final exposure table from the official LfU shapefiles, with the nesting rule applied.

The shapefiles lack HQextrem (and in a few places HQ100) polygons for some river
stretches, where LfU has not published that scenario. As in the WMS analysis, gaps
are filled with the nesting rule: an area flooded in a more frequent flood is also
flooded in a rarer one, so HQ100 >= HQhaeufig and HQextrem >= HQ100. Changed plants
are flagged (nesting_filled = True).

Input:  results/flood_shares_vector.csv
Output: results/flood_shares_vector_filled.csv, results/summary_table_vector_filled.csv
Usage:  python scripts/summarise_vector.py
"""
import pandas as pd

SCENARIOS = ["share_hqhaeufig", "share_hq100", "share_hqextrem"]
LABELS = {"share_hqhaeufig": "HQhäufig", "share_hq100": "HQ100",
          "share_hqextrem": "HQextrem", "share_protected_hq100": "Protected HQ100"}
EXPOSED = 0.01

df = pd.read_csv("results/flood_shares_vector.csv")
before = df[SCENARIOS].copy()
df["share_hq100"] = df[["share_hq100", "share_hqhaeufig"]].max(axis=1)
df["share_hqextrem"] = df[["share_hqextrem", "share_hq100"]].max(axis=1)
df["nesting_filled"] = (df[SCENARIOS] != before).any(axis=1)
df.to_csv("results/flood_shares_vector_filled.csv", index=False)

total_pe = df["ausbaugr"].sum()
rows = []
for col, label in LABELS.items():
    exp = df[df[col] >= EXPOSED]
    rows.append({
        "scenario": label,
        "plants_exposed": len(exp),
        "pct_plants": round(100 * len(exp) / len(df), 1),
        "pe_exposed": int(exp["ausbaugr"].sum()),
        "pct_pe": round(100 * exp["ausbaugr"].sum() / total_pe, 1),
    })
table = pd.DataFrame(rows)
table.to_csv("results/summary_table_vector_filled.csv", index=False)

print(f"Plants changed by the nesting rule: {int(df['nesting_filled'].sum())}")
print(table.to_string(index=False))
