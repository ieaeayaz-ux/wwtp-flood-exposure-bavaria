# Flood exposure of wastewater treatment plants in Bavaria

**Question:** Which wastewater treatment plants in Bavaria lie in flood hazard areas, how much treatment capacity (population equivalents, PE) is exposed in a frequent, a 100-year and an extreme flood, and do European (JRC) flood maps agree with the official LfU maps?

**Status:** in progress.

## Data
| Data | Source |
|---|---|
| Municipal wastewater treatment plants: location, capacity, treatment type, receiving water | Bayerisches Landesamt für Umwelt (LfU), download service "Abwasserbehandlungsanlagen", EPSG:25832 |
| Plant outlines | OpenStreetMap contributors, tag `man_made=wastewater_plant`, downloaded with QuickOSM (ODbL) |
| Aerial photos for checks | Bayerische Vermessungsverwaltung, DOP20 WMS (CC BY 4.0) |


## Method

For each plant, the script requests a transparent PNG of the LfU flood hazard map for three scenarios (HQhäufig, HQ100, HQextrem), covering the plant's bounding box at exactly 1 m per pixel. Flooded pixels are the non-transparent ones; the script counts only those whose centre lies inside the plant outline (or the 50 m buffer where no OSM outline exists), and divides them by all plant pixels. A plant counts as exposed when at least 1% of its area lies in a flood hazard area, so that small overlaps caused by imprecise OSM outlines and buffers are ignored; counts at >0% and ≥10% are reported for comparison. The flooded share is not multiplied by the plant capacity: a small flooded area can contain critical equipment such as the blowers, and if those fail, aeration and biological treatment stop for the whole plant. The full design capacity (PE) of each exposed plant is therefore reported instead.

## Findings so far
- **2,137 plants with 27.7 million PE of capacity.** Capacity is highly concentrated: the 37 plants above 100,000 PE (1.7% of plants) hold 48% of capacity, while the 843 plants below 1,000 PE (39%) hold 1%. Exposure is therefore reported both as number of plants and as capacity.
- **Data consistency:** size class and capacity agree for all plants except one (Vilsheim, 8,000 PE recorded in size class 2). The analysis uses capacity.
- **Plant locations:** for 63 plants (3%), the point is identical to the discharge point; these are flagged. Checks against aerial photos showed that points can lie outside small plants (Vilsheim: 17 m) and that one point cannot represent large plants (Nürnberg 1 spans several hundred metres along the Pegnitz).
- **Plant outlines:** 2,173 unique outlines from OpenStreetMap after merging polygons and closed rings and removing 433 duplicates. 1,378 plants (64%) lie within 50 m of an outline; they hold 91% of capacity. Plants without an outline get a 50 m buffer.
- Plant shapes: 1,377 OSM outlines (parts combined per plant) and 760 buffers of 50 m; checked: 2,137 unique plants, total capacity unchanged (27,728,653 PE).
- First visual check at Nürnberg 1, the largest plant: the HQ100 area ends at the northern plant boundary along the Pegnitz, while the HQextrem area covers most of the site. The plant is outside the 100-year flood but largely inside the extreme flood.
- 

Flood hazard areas: Datenquelle: Bayerisches Landesamt für Umwelt, www.lfu.bayern.de (WMS Überschwemmungsgebiete, CC BY 4.0).

## Results

![Flood exposure of Bavarian wastewater treatment plants](figures/exposure_map_bavaria.png)

A plant counts as exposed when at least 1% of its area lies in the LfU flood hazard area. Full table with thresholds >0%, >=1% and >=10%: `results/summary_table.csv`.

| Scenario | Plants exposed | % of plants | Capacity exposed (PE) | % of capacity |
|---|---|---|---|---|
| HQhäufig | 192 | 9.0% | 2,317,732 | 8.4% |
| HQ100 | 475 | 22.2% | 7,013,716 | 25.3% |
| HQextrem | 612 | 28.6% | 15,002,381 | 54.1% |

About one in five Bavarian wastewater treatment plants (22%) has at least 1% of its area in the LfU 100-year flood hazard area; together these plants hold 7.0 million PE, 25% of the state's treatment capacity. In an extreme flood, plants with 15 million PE, 54% of Bavaria's capacity, are at least partly in the flood hazard area. The largest plants exposed in HQ100 are Würzburg (360,000 PE, 48% of the site), Aschaffenburg (200,000 PE, 87%) and Elsenfeld (185,000 PE, 42%); see `results/top10_exposed_hq100.csv`.

- ## Validation

To check whether the method reflects reality, I compared five wastewater treatment plants documented as flooded in the June 2013 and June 2024 Danube floods (sources: Federal Institute of Hydrology BfG, City of Passau, Passauer Neue Presse; see `results/validation_cases.csv`) with the results. All five are in the HQextrem hazard area, three of them also in HQ100, and Passau and Deggendorf are additionally flagged as lying behind HQ100 flood defences. HQextrem is the right scenario to compare with 2013 because the flood produced record water levels in Passau and Regensburg, so it was larger than an HQ100 event. The protected-area flag also matters because Passau's dam was designed for HQ100, meaning the plant had residual risk behind a defence that could be overtopped or fail. The validation uses only five cases from one river, so it cannot show how well the method works across Bavaria; for two of them the source does not distinguish between the plant and a pumping station. And because I only selected plants known to have flooded, the check shows that the method catches real cases, but it cannot measure false alarms.



## Limitations

- The share measures flooded area, not function: whether a plant stops depends on which units flood (blowers, electrical rooms), which this analysis cannot see.
- 760 plants have no OSM outline and are represented by a 50 m buffer around the LfU point. They make up 110 of the 475 exposed plants and 0.7 of the 7.0 million exposed PE.
- LfU publishes flood hazard maps only for water bodies with a significant flood risk. Plants on unmapped streams appear as not exposed, so the results are a lower bound.
- For 61 plants a scenario was missing in the LfU data at the plant (e.g. HQextrem not published for that stretch). Gaps were filled with the nesting rule (HQ100 >= HQhäufig, HQextrem >= HQ100) and flagged in `nesting_filled`.
- The WMS occasionally returned empty images without an error. All plants were therefore run twice and the maximum kept: 8 of 6,411 values differed between runs, all with 0 in one run, so the expected number of values where both runs failed is about 0.01.
**Flood defences.** 38 plants (0.69 million PE, 2.5% of capacity) lie at least partly in LfU protected areas: behind defences designed for HQ100, dry in a design flood but at residual risk if a defence fails or is overtopped, as at Deggendorf in June 2013. 35 of the 38 lie in the HQextrem hazard area, consistent with defences being overtopped in an extreme flood. The protected-area layer is drawn as hatching, so it is used as a yes/no flag (any hatch pixel inside the plant), not as a share; see `results/protected_hq100.csv`.







