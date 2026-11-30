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
