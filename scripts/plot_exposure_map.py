"""Map of Bavarian wastewater treatment plants by flood exposure category.

Each plant is one dot at the centre of its shape (OSM outline or 50 m buffer),
coloured by its most frequent flood scenario with >= 1% of its area flooded,
and sized by design capacity (PE). Plants behind HQ100 flood defences that are
not exposed in HQ100 or HQhaeufig form their own category (residual risk).

Inputs:  data/processed/plant_shapes.gpkg, results/flood_shares_with_protection.csv
Output:  figures/exposure_map_bavaria.png
Flood data: Bayerisches Landesamt für Umwelt, www.lfu.bayern.de (CC BY 4.0).
"""
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

EXPOSED = 0.01  # same rule as summarise.py

# Draw order bottom to top; colours: grey, blue ordinal ramp light->dark, orange
CATEGORIES = [
    ("Not exposed", "#c9c9c9"),
    ("HQextrem only", "#84b9f3"),
    ("Protected by HQ100 defences", "#f47230"),
    ("HQ100", "#257de0"),
    ("HQhäufig (frequent flood)", "#0f4a96"),
]
TEXT = "#191919"
TEXT_SECONDARY = "#666666"


def category(row):
    if row["share_hqhaeufig"] >= EXPOSED:
        return "HQhäufig (frequent flood)"
    if row["share_hq100"] >= EXPOSED:
        return "HQ100"
    if row["protected_hq100"]:
        return "Protected by HQ100 defences"
    if row["share_hqextrem"] >= EXPOSED:
        return "HQextrem only"
    return "Not exposed"


def marker_size(pe):
    """Marker area in pt^2, proportional to capacity above a minimum size."""
    return 6 + pe / 2500


def main():
    shapes = gpd.read_file("data/processed/plant_shapes.gpkg")[["betr_nr", "geometry"]]
    shapes["betr_nr"] = shapes["betr_nr"].astype("int64")
    shares = pd.read_csv("results/flood_shares_with_protection.csv")
    plants = shapes.merge(shares, on="betr_nr")
    plants["category"] = plants.apply(category, axis=1)
    pts = plants.geometry.centroid

    fig = plt.figure(figsize=(12, 9), dpi=200)
    ax = fig.add_axes([0.02, 0.06, 0.62, 0.82])
    handles = []
    for name, colour in CATEGORIES:
        sel = plants["category"] == name
        sub = plants[sel].sort_values("ausbaugr", ascending=False)  # small dots on top
        p = pts[sub.index]
        ax.scatter(p.x, p.y, s=marker_size(sub["ausbaugr"]), c=colour,
                   edgecolors="white", linewidths=0.5, zorder=2)
        pe_mio = sub["ausbaugr"].sum() / 1e6
        handles.append(Line2D([], [], ls="", marker="o", markersize=8,
                              markerfacecolor=colour, markeredgecolor="white",
                              label=f"{name}: {int(sel.sum())} plants, {pe_mio:.1f} M PE"))

    fig.legend(handles=handles[::-1], title="Exposure (>= 1% of plant area)",
               loc="upper left", bbox_to_anchor=(0.66, 0.84), frameon=False, fontsize=9,
               title_fontsize=10, labelcolor=TEXT, alignment="left")
    size_handles = [ax.scatter([], [], s=marker_size(v), c="#c9c9c9", edgecolors="white",
                               label=f"{v:,} PE") for v in (10_000, 100_000, 1_000_000)]
    fig.legend(handles=size_handles, title="Design capacity", loc="upper left",
               bbox_to_anchor=(0.66, 0.52), frameon=False, fontsize=9, title_fontsize=10,
               labelspacing=2.2, borderpad=1.0, handletextpad=2.0, labelcolor=TEXT,
               alignment="left")

    ax.set_aspect("equal")
    ax.set_axis_off()
    n = len(plants)
    exp100 = plants["category"].isin(["HQ100", "HQhäufig (frequent flood)"])
    fig.suptitle("Flood exposure of Bavarian wastewater treatment plants",
                 x=0.04, y=0.965, ha="left", fontsize=14, color=TEXT, weight="bold")
    fig.text(0.04, 0.915,
             f"{int(exp100.sum())} of {n:,} plants ({100 * exp100.mean():.0f}%) have at least 1% "
             f"of their area in the 100-year flood hazard area; dot size shows capacity.",
             ha="left", fontsize=9.5, color=TEXT_SECONDARY)
    fig.text(0.04, 0.02,
             "Flood hazard and protected areas: Bayerisches Landesamt für Umwelt, www.lfu.bayern.de "
             "(CC BY 4.0). Plant register: LfU. Outlines: OpenStreetMap contributors (ODbL).",
             ha="left", fontsize=7, color=TEXT_SECONDARY)

    out = Path("figures/exposure_map_bavaria.png")
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, facecolor="white")
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
