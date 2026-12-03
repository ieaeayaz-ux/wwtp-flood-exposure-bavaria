# Flood exposure of wastewater treatment plants in Bavaria

**Question:** Which wastewater treatment plants in Bavaria lie in flood hazard areas, and how much treatment capacity (population equivalents, PE) is exposed in a frequent, a 100-year and an extreme flood?

## Key results

![Flood exposure of Bavarian wastewater treatment plants](figures/exposure_map_bavaria.png)

| Scenario | Plants exposed | % of plants | Capacity exposed (PE) | % of capacity |
|---|---|---|---|---|
| HQhäufig (frequent flood) | 191 | 8.9% | 2,308,732 | 8.3% |
| HQ100 (100-year flood) | 474 | 22.2% | 7,007,716 | 25.3% |
| HQextrem (extreme flood) | 613 | 28.7% | 15,012,381 | 54.1% |
| Behind HQ100 flood defences | 31 | 1.5% | 570,710 | 2.1% |

A plant counts as exposed when at least 1% of its area lies in the flood hazard area. Source: overlay of the plant shapes with the official LfU flood hazard shapefiles, gaps filled with the nesting rule (see Method). Full results: `results/flood_shares_vector_filled.csv`, `results/summary_table_vector_filled.csv`.

About one in five Bavarian wastewater treatment plants (22%) has at least 1% of its area in the LfU 100-year flood hazard area; together these plants hold 7.0 million PE, 25% of the state's treatment capacity. In an extreme flood, plants with 15.0 million PE, 54% of Bavaria's capacity, are at least partly in the flood hazard area. The largest plants exposed in HQ100 are Würzburg (360,000 PE), Aschaffenburg (200,000 PE) and Elsenfeld (185,000 PE); see `results/top10_exposed_hq100.csv`.

Two independent methods, a pixel analysis of the LfU web map service and a vector overlay of the official shapefiles, agree for 99.7% of plants in HQ100 (see Validation).

## Data
| Data | Source |
|---|---|
| Municipal wastewater treatment plants: location, capacity, treatment type, receiving water | Bayerisches Landesamt für Umwelt (LfU), download service "Abwasserbehandlungsanlagen", EPSG:25832 |
| Flood hazard areas HQhäufig, HQ100, HQextrem and protected areas HQ100 (shapefiles, as of 02.12.2026) | Bayerisches Landesamt für Umwelt, www.lfu.bayern.de, provided on request (CC0 1.0). Not included in this repository because of their size; available from the LfU data office |
| Flood hazard maps (web map service, used for the first method) | Bayerisches Landesamt für Umwelt, www.lfu.bayern.de, WMS Überschwemmungsgebiete (CC BY 4.0) |
| Plant outlines | OpenStreetMap contributors, tag `man_made=wastewater_plant`, downloaded with QuickOSM (ODbL) |
| Aerial photos for checks | Bayerische Vermessungsverwaltung, DOP20 WMS (CC BY 4.0) |

## Method

**Plant shapes.** 2,137 plants with 27.7 million PE. 1,377 plants are represented by their OpenStreetMap outline (parts combined per plant); the remaining 760 get a 50 m buffer around the LfU point. Checked: no plant lost or duplicated, total capacity unchanged (27,728,653 PE).

**Main method: vector overlay** (`scripts/vector_overlay.py`). Each plant shape is intersected with the LfU flood hazard polygons. Overlapping polygons are merged first, so no area is counted twice. The flooded share is the flooded plant area divided by the plant area.

**Nesting rule** (`scripts/summarise_vector.py`). LfU has not published every scenario for every river stretch: for 48 plants the shapefile HQextrem share is smaller than the HQ100 share, which is physically impossible. Gaps are filled with the nesting rule, because an area flooded in a more frequent flood is also flooded in a rarer one: HQ100 ≥ HQhäufig and HQextrem ≥ HQ100. 60 plants changed and are flagged in `nesting_filled`. Without the rule, HQextrem exposure would be underestimated by 47 plants and about 256,000 PE.

**Exposure rule.** A plant counts as exposed when at least 1% of its area lies in a flood hazard area, so that small overlaps caused by imprecise outlines and buffers are ignored. The flooded share is not multiplied by the plant capacity: a small flooded area can contain critical equipment such as the blowers, and if those fail, aeration and biological treatment stop for the whole plant. The full design capacity (PE) of each exposed plant is therefore reported.

**First method: WMS pixel analysis** (`scripts/flood_share.py`, `scripts/protected_flag.py`). Before the shapefiles were available, each plant was analysed from transparent images of the LfU web map service at 1 m per pixel: flooded pixels inside the plant shape divided by all plant pixels. The WMS occasionally returned empty images without an error, so all plants were run twice and the maximum kept. These results are kept as an independent check.

**Run order:** `vector_overlay.py` → `diagnose_differences.py` → `summarise_vector.py`. The shapefiles go into `data/raw/lfu_shapes/`.

## Validation

**Two independent methods.** The vector overlay and the WMS pixel analysis were compared plant by plant at the 1% rule (`results/vector_vs_wms.csv`, `results/vector_vs_wms_differences.csv`):

| Scenario | Agreement | Mean difference in flooded share |
|---|---|---|
| HQhäufig | 100.0% | < 0.1 percentage points |
| HQ100 | 99.7% | 0.1 percentage points |
| HQextrem | 97.8% | 0.7 percentage points |
| Protected HQ100 (any overlap) | 99.9% | |

All 47 HQextrem differences and 5 of the 6 HQ100 differences are plants where the WMS value had been filled with the nesting rule and the shapefile has no polygon for that scenario; they disappear once the same rule is applied to the shapefile results. Only three plants differ for other reasons; they lie at the 1% threshold, where pixel rounding and exact geometry can fall on different sides. The vector overlay found only one exposed plant that the WMS analysis missed, so the empty WMS images did not cause missed plants.

**Real flood events.** Five wastewater treatment plants documented as flooded in the June 2013 and June 2024 Danube floods (sources: Federal Institute of Hydrology BfG, City of Passau, Passauer Neue Presse; see `results/validation_cases.csv`) were compared with the results. All five are in the HQextrem hazard area, three of them also in HQ100, and Passau and Deggendorf are additionally flagged as lying behind HQ100 flood defences. HQextrem is the right scenario to compare with 2013 because the flood produced record water levels in Passau and Regensburg. The validation uses only five cases from one river; because only plants known to have flooded were selected, it shows that the method catches real cases but cannot measure false alarms.

## Flood defences

31 plants (0.57 million PE, 2.1% of capacity) have at least 1% of their area in LfU protected areas, and 35 plants overlap them at all. These areas lie behind defences designed for HQ100: dry in a design flood, but at residual risk if a defence fails or is overtopped, as at Deggendorf in June 2013. They are reported as a separate category rather than as safe or exposed. With the shapefiles, protection can be measured as an area share; the WMS drew this layer only as hatching, so it could only be used as a yes/no flag (38 plants).

## Findings on the input data
- Capacity is highly concentrated: the 37 plants above 100,000 PE (1.7% of plants) hold 48% of capacity, while the 843 plants below 1,000 PE (39%) hold 1%. Exposure is therefore reported both as number of plants and as capacity.
- Size class and capacity agree for all plants except one (Vilsheim, 8,000 PE recorded in size class 2). The analysis uses capacity.
- For 63 plants (3%), the plant point is identical to the discharge point; these are flagged. Checks against aerial photos showed that points can lie outside small plants (Vilsheim: 17 m) and that one point cannot represent large plants (Nürnberg 1 spans several hundred metres along the Pegnitz).

  ## Climate-risk disclosure context

Climate-related disclosure frameworks such as the TCFD recommendations, now continued in IFRS S2 and in the EU's ESRS E1 climate standard, split climate risk into transition risk and physical risk. For physical risk, a common metric is the share of an organisation's assets exposed to hazards such as floods. This repository measures that exposure for one asset type, municipal wastewater treatment plants, using official hazard maps: 475 of Bavaria's 2,137 plants (7.0 million PE, 25% of treatment capacity) have at least 1% of their area in the 100-year flood area, 192 of them already in the frequent-flood area, and plants with 15.0 million PE (54% of capacity) are at least partly exposed in an extreme flood. A further 38 plants lie behind defences designed for a 100-year flood, a residual risk that disclosures often leave out.

Two limits apply if the results are read as a disclosure. First, the LfU maps describe today's hazard, not future climate scenarios; HQ100 and HQextrem stand for a common and an extreme event, but not for a changed climate in 2050. Second, the analysis measures flooded area, not financial impact: a plant with a small flooded area can still lose its whole biological treatment if blowers or electrical rooms are flooded, and no damage costs or downtime are estimated here.

## Limitations
- The share measures flooded area, not function: whether a plant stops depends on which units flood (blowers, electrical rooms), which this analysis cannot see.
- 760 plants have no OSM outline and are represented by a 50 m buffer around the LfU point.
- LfU publishes flood hazard maps only for water bodies with a significant flood risk. Plants on unmapped streams appear as not exposed, so the results are a lower bound.
- The nesting rule assumes that unpublished scenarios cover at least the area of the next more frequent one; the true extreme-flood area may be larger.

Flood hazard data: Bayerisches Landesamt für Umwelt, www.lfu.bayern.de.
