"""Summarise flood exposure of Bavarian wastewater treatment plants.

Input: results/flood_shares_final.csv (maximum of two WMS runs per value).
1. Fill map gaps with the nesting rule: an area flooded in a more frequent
   flood is also flooded in a rarer one, so HQ100 >= HQhaeufig and
   HQextrem >= HQ100. Changed plants are flagged (nesting_filled = True).
2. Count plants and design capacity (PE) at three thresholds per scenario.
3. List the largest plants with at least 1% of their area in HQ100.
"""
import pandas as pd

SCENARIOS = ["share_hqhaeufig", "share_hq100", "share_hqextrem"]
LABELS = {"share_hqhaeufig": "HQhäufig", "share_hq100": "HQ100", "share_hqextrem": "HQextrem"}
THRESHOLDS = {">0%": 0.0, ">=1%": 0.01, ">=10%": 0.10}
EXPOSED = 0.01  # main rule: at least 1% of the plant area in the flood area


def fill_nesting(df):
    """Apply the nesting rule and flag every plant where a value changed."""
    out = df.copy()
    before = out[SCENARIOS].copy()
    out["share_hq100"] = out[["share_hq100", "share_hqhaeufig"]].max(axis=1)
    out["share_hqextrem"] = out[["share_hqextrem", "share_hq100"]].max(axis=1)
    out["nesting_filled"] = (out[SCENARIOS] != before).any(axis=1)
    return out


def summary_table(df):
    """Plants and PE per scenario and threshold, absolute and in % of all plants."""
    n_total = len(df)
    pe_total = df["ausbaugr"].sum()
    rows = []
    for col in SCENARIOS:
        for label, t in THRESHOLDS.items():
            hit = df[col] > 0 if t == 0 else df[col] >= t
            pe = df.loc[hit, "ausbaugr"].sum()
            rows.append({
                "scenario": LABELS[col], "threshold": label,
                "plants": int(hit.sum()),
                "plants_pct": round(100 * hit.sum() / n_total, 1),
                "pe": int(pe),
                "pe_pct": round(100 * pe / pe_total, 1),
            })
    return pd.DataFrame(rows)


def main():
    df = fill_nesting(pd.read_csv("results/flood_shares_final.csv"))
    df.to_csv("results/flood_shares_final_filled.csv", index=False)
    print(f"{len(df)} plants, {int(df['ausbaugr'].sum()):,} PE in total; "
          f"{int(df['nesting_filled'].sum())} plants filled by the nesting rule\n")

    table = summary_table(df)
    table.to_csv("results/summary_table.csv", index=False)


    print(table.to_string(index=False))

    cols = ["betr_nr", "betr_name", "ausbaugr", "area_m2", "share_hqhaeufig",
            "share_hq100", "share_hqextrem", "nesting_filled"]
    top = (df[df["share_hq100"] >= EXPOSED]
           .sort_values("ausbaugr", ascending=False)
           .head(10)[cols])
    top.to_csv("results/top10_exposed_hq100.csv", index=False)
    print("\nLargest plants with >= 1% of their area in HQ100:")
    print(top.to_string(index=False))


    if __name__ == "__main__":
    main()











